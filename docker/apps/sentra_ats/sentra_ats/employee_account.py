"""Login account managed from the Employee form (E2E finding 2.2), so HR never needs the Users menu.

HR User only reads (email and access; a password is never readable). HR Manager gets a fixed list of access levels, never
raw roles, and can only touch accounts whose roles it could grant itself:
otherwise setting a password would be a way to take over an administrator's account.
"""

import frappe
from frappe import _
from frappe.utils import validate_email_address

ADMIN = "System Manager"
ACCESS = {
	"Employee": ("Employee",),
	"Approver": ("Employee", "Leave Approver"),
	"HR User": ("Employee", "Leave Approver", "HR User"),
	"HR Manager": ("Employee", "Leave Approver", "Expense Approver", "HR User", "HR Manager"),
}
MANAGED_ROLES = {role for roles in ACCESS.values() for role in roles}
HARMLESS_ROLES = {"All", "Guest", "Desk User", "Employee Self Service"}
# Accounts with these see other employees, so they get no "only my own record" User Permission.
BROAD_ROLES = {ADMIN, "HR Manager", "HR User", "Payroll Specialist"}


def allowed_access(caller_roles):
	return list(ACCESS) if {ADMIN, "HR Manager"} & set(caller_roles) else []


def can_manage(target_roles, caller_roles):
	if ADMIN in caller_roles:
		return True
	grantable = {role for level in allowed_access(caller_roles) for role in ACCESS[level]}
	return bool(grantable) and set(target_roles) <= grantable | HARMLESS_ROLES


def current_access(roles):
	"""The highest level whose roles the account already has."""
	return next((level for level in reversed(ACCESS) if set(ACCESS[level]) <= set(roles)), "Employee")


def default_user_permission(doc):
	"""Employees must only see their own records, so the permission is on by default and the checkbox is hidden."""
	if doc.get("user_id") and BROAD_ROLES & set(frappe.get_roles(doc.user_id)):
		return
	doc.create_user_permission = 1


def open_all_employees(user):
	"""An HR Manager sees every employee of the company, so an "only my own record" permission left from before goes."""
	for name in frappe.get_all("User Permission", filters={"user": user, "allow": "Employee"}, pluck="name"):
		frappe.delete_doc("User Permission", name, ignore_permissions=True)
	for name in frappe.get_all("Employee", filters={"user_id": user, "create_user_permission": 1}, pluck="name"):
		frappe.db.set_value("Employee", name, "create_user_permission", 0, update_modified=False)


def on_user_update(doc, method=None):
	if any(r.role == "HR Manager" for r in doc.get("roles") or []):
		open_all_employees(doc.name)


def open_all_for_hr_managers():
	for user in set(frappe.get_all("Has Role", filters={"parenttype": "User", "role": "HR Manager"}, pluck="parent")):
		open_all_employees(user)


def moved_company(before, doc):
	"""(old, new) company when an employee with an "only my own record" permission moved to another company."""
	if not (before and doc.get("user_id") and doc.get("create_user_permission")):
		return None
	if before.get("user_id") != doc.user_id or not before.get("company") or before.company == doc.company:
		return None
	return before.company, doc.company


def sync_company_permission(doc, method=None):
	"""ERPNext adds the Company User Permission only once, so after a company change the old company stayed and hid
	the employee's own record (the app then said the account is not linked to an employee)."""
	moved = moved_company(doc.get_doc_before_save(), doc)
	if not moved:
		return
	old, new = moved
	rows = frappe.get_all("User Permission", filters={"user": doc.user_id, "allow": "Company"}, fields=["name", "for_value"])
	has_new = any(r.for_value == new for r in rows)
	for r in rows:
		if r.for_value != old:
			continue
		if has_new:
			frappe.delete_doc("User Permission", r.name, ignore_permissions=True)
		else:
			perm = frappe.get_doc("User Permission", r.name)
			perm.for_value = new
			perm.save(ignore_permissions=True)  # save clears the user's permission cache


@frappe.whitelist()
def account_info(employee: str):
	frappe.has_permission("Employee", "read", employee, throw=True)
	if not {ADMIN, "HR Manager", "HR User"} & set(frappe.get_roles()):
		frappe.throw(_("You are not permitted to access this resource."), frappe.PermissionError)
	user = frappe.db.get_value("Employee", employee, "user_id")
	return {
		"email": user,
		"access": current_access(frappe.get_roles(user)) if user else "Employee",
		"options": allowed_access(frappe.get_roles()),
	}


@frappe.whitelist(methods=["POST"])
def save_account(employee: str, email: str, access: str, password: str | None = None):
	frappe.has_permission("Employee", "write", employee, throw=True)
	caller = frappe.get_roles()
	is_admin = ADMIN in caller
	if access not in allowed_access(caller):
		frappe.throw(_("You are not permitted to give this access."), frappe.PermissionError)
	email = (email or "").strip().lower()
	validate_email_address(email, True)
	doc = frappe.get_doc("Employee", employee)
	linked = (doc.user_id or "").lower()
	if linked and email != linked and not is_admin:
		frappe.throw(_("This employee already has an account. Ask the administrator to change the email."))
	exists = frappe.db.exists("User", email)
	if email in ("administrator", "guest") or (exists and email != linked and not is_admin):
		frappe.throw(_("This email already belongs to another account. Ask the administrator."))
	if exists and not is_admin:
		if email == frappe.session.user.lower() or not can_manage(frappe.get_roles(email), caller):
			frappe.throw(_("You are not permitted to change this account."), frappe.PermissionError)
	if not exists and not password:
		frappe.throw(_("Enter a password for the new account."))

	if exists:
		user = frappe.get_doc("User", email)
	else:
		user = frappe.new_doc("User")
		user.update({"email": email, "first_name": doc.first_name, "last_name": doc.last_name, "send_welcome_email": 0})
		user.flags.no_welcome_mail = True
	# A role profile would overwrite the roles on save.
	user.role_profile_name = None
	user.set("role_profiles", [])
	keep = [r.role for r in user.roles if r.role not in MANAGED_ROLES]
	user.set("roles", [{"role": r} for r in [*keep, *ACCESS[access]]])
	if password:
		user.new_password = password  # Frappe applies the site's password policy and stores only the hash
	user.save(ignore_permissions=True)

	doc.user_id = user.name
	doc.create_user_automatically = 0
	doc.create_user_permission = 0 if BROAD_ROLES & {*keep, *ACCESS[access]} else 1
	doc.flags.ignore_permissions = True
	doc.save()
	return user.name

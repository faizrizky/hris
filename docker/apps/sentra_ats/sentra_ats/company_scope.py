"""One site is one company: every account is held to it, so lists, link fields and reports never show another company.

A site that was once shared (several companies in one database) still holds the others' employees, assets and departments.
A "Company" User Permission that applies to every doctype hides them everywhere at once, and the company is then also
the default on new documents. Accounts that already have a company permission (an employee's own) are left alone.
"""

import frappe

SKIP = ("Administrator", "Guest")


def home_company():
	"""The site's own company, read from the site (its default company); the control plane has none, it oversees every client."""
	if frappe.conf.get("hris_control_plane"):
		return ""
	return frappe.conf.get("hris_company") or frappe.db.get_default("company") or ""


def should_scope(company_count, has_company_permission):
	return company_count > 1 and not has_company_permission


def scope_user(user, company=None):
	company = company or home_company()
	if user in SKIP or not company:
		return False
	if not should_scope(frappe.db.count("Company"), frappe.db.exists("User Permission", {"user": user, "allow": "Company"})):
		return False
	frappe.get_doc({"doctype": "User Permission", "user": user, "allow": "Company", "for_value": company,
		"apply_to_all_doctypes": 1, "is_default": 1}).insert(ignore_permissions=True)
	return True


def scope_all_users():
	company = home_company()
	users = frappe.get_all("User", filters={"enabled": 1, "user_type": "System User", "name": ("not in", SKIP)}, pluck="name")
	return sum(1 for user in users if scope_user(user, company))


def on_user_insert(doc, method=None):
	if doc.get("user_type") == "System User":
		scope_user(doc.name)


def admin_hr(roles, control_plane):
	"""On Sentra the HR Manager runs the whole platform, so they get System Manager too (full Desk, settings, users)."""
	return bool(control_plane) and "HR Manager" in roles and "System Manager" not in roles


def on_user_validate(doc, method=None):
	if admin_hr({r.role for r in doc.roles}, frappe.conf.get("hris_control_plane")):
		doc.append("roles", {"role": "System Manager"})


def control_plane_hr():
	"""The HR Managers already on Sentra get the same treatment."""
	if not frappe.conf.get("hris_control_plane"):
		return
	for user in frappe.get_all("Has Role", filters={"role": "HR Manager", "parenttype": "User"}, pluck="parent", distinct=True):
		if user not in ("Administrator", "Guest") and "System Manager" not in frappe.get_roles(user):
			frappe.get_doc("User", user).add_roles("System Manager")


# Masters ERPNext keeps without a company, although a client's own letter head, holiday list or shift belongs to one company.
# They get a company field, and the same Company permission then hides the other companies' records.
OWNED = ("Letter Head", "Holiday List", "Leave Policy", "Shift Type", "Shift Location", "Salary Component", "Branch",
	"Employee Group", "Employee Grade")
FIELD = "custom_company"


def owner_of(name, companies):
	"""The company a record belongs to when its name says so (the company's name, or its " - ABBR" suffix); None if shared."""
	hits = [c for c, abbr in companies.items() if c in name or (abbr and name.endswith(f" - {abbr}"))]
	return max(hits, key=len) if hits else None


def enforce():
	"""Everything that keeps a site inside its own company; safe to repeat. The control plane oversees all and is skipped."""
	company = home_company()
	if not company or frappe.db.count("Company") < 2:
		return
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	doctypes = [dt for dt in OWNED if frappe.db.exists("DocType", dt)]
	create_custom_fields({dt: [{"fieldname": FIELD, "label": "Company", "fieldtype": "Link", "options": "Company",
		"in_standard_filter": 1}] for dt in doctypes}, update=True)
	companies = dict(frappe.get_all("Company", fields=["name", "abbr"], as_list=True))
	for dt in doctypes:
		for name in frappe.get_all(dt, filters={FIELD: ("is", "not set")}, pluck="name"):
			if owner := owner_of(name, companies):
				frappe.db.set_value(dt, name, FIELD, owner, update_modified=False)
	# A print would otherwise take another company's default letter head.
	for name in frappe.get_all("Letter Head", filters={"is_default": 1, FIELD: ("not in", ("", company))}, pluck="name"):
		frappe.db.set_value("Letter Head", name, "is_default", 0, update_modified=False)
	scope_all_users()
	frappe.db.commit()

"""The hidden HR module (Expenses) and admin-only ATS/background check setup, enforced by permissions and not only by the menu.

Frappe docs (Users and Permissions): "To hide a doctype from a User, remove the read permission from a Role using the Role
Permissions Manager", and page/report access goes through "Role Permission for Page and Report" (the Custom Role doctype).
So the doctypes lose every right for every role except System Manager (REST, RPC and URL all go through the same checks),
and the reports are limited to System Manager with a Custom Role. Switch off with `hris_lock_modules` = 0 in site_config;
`revert()` removes the overrides again (frappe.permissions.reset_perms).
"""

import frappe
from frappe.core.doctype.custom_docperm.custom_docperm import update_custom_docperm
from frappe.permissions import add_permission, reset_perms, rights, setup_custom_perms

ADMIN = "System Manager"
# The HR Manager runs Sigi HR and Sigi ATS with the administrator's rights; the general (ERPNext) menus stay closed.
HR_ADMIN = "HR Manager"
FULL_ROLES = {ADMIN, HR_ADMIN}
# Where "full rights" reaches: these modules, plus the records their menus link to from other modules.
HR_MODULES = ("HR", "Payroll", "Sigi ATS")
HR_EXTRA = (
	"Employee", "Department", "Designation", "Branch", "Holiday List", "Activity Type", "Timesheet", "Asset", "Vehicle", "Driver",
)
PLATFORM_ONLY = ("HRIS Subscription",)  # belongs to the platform vendor, not to a client's HR

# Doctypes only the Expenses sidebar owns, plus the payroll settings screen. Shared ones (Payment Entry, Journal Entry,
# HR Settings, Company) stay open.
LOCKED_DOCTYPES = (
	"Expense Claim", "Employee Advance", "Expense Claim Type", "Purpose of Travel", "Travel Request", "Vehicle Log",
	"Payroll Settings",
)
LOCKED_REPORTS = ("Unpaid Expense Claim", "Vehicle Expenses")
# Locked until 2026-12-04; patches.v1_0.unlock_payroll_and_tax gives the standard permissions back.
RELEASED_DOCTYPES = (
	"Payroll Entry", "Salary Structure Assignment", "Salary Slip", "Additional Salary", "Salary Withholding",
	"Salary Component", "Salary Structure",
	"Employee Tax Exemption Declaration", "Employee Tax Exemption Proof Submission", "Employee Benefit Claim",
	"Employee Benefit Application", "Employee Benefit Ledger", "Gratuity Rule", "Gratuity", "Income Tax Slab",
	"Employee Tax Exemption Category",
)
RELEASED_REPORTS = (
	"Employee CTC Break-up", "Salary Register", "Income Tax Computation", "Income Tax Deductions", "Accrued Earnings Report",
)
# Doctypes ERPNext lets every desk user read although only the quality team works with them: that grant is removed,
# the job roles keep theirs. Core doctypes with the same generic grant (User, Contact, Letter Head, ...) stay readable
# because forms, printing and email need them; they are only left out of the menu (sentra_ats.menu).
NOT_FOR_EVERYONE = (
	"Quality Goal", "Quality Procedure", "Quality Review", "Non Conformance", "Quality Action", "Quality Meeting",
	"Quality Feedback",
)
EVERYONE = ("All", "Desk User")
# ATS and background check: other accounts keep Resume Screening, its Template, Background Check and its Platform.
# The server reads these on their behalf (screening, findings review inside the Background Check form, bulk upload).
ADMIN_ONLY = (
	"Resume Upload Batch", "Resume Screening Settings", "Background Check Finding", "Background Check Lexicon",
	"Background Check Settings", "Background Check Crawler Account",
	"Face Check Attempt",  # verification log written by the app; asked to be hidden in E2E finding 2.3
	"Shift Assignment Tool", "Employee Attendance Tool",  # bulk tools, hidden in E2E findings 3.1 to 3.4
	"Leave Control Panel",  # E2E 4.2
)
# Sidebars (rails) removed from the Desk menu.
HIDDEN_RAILS = ("Expenses",)


def enabled() -> bool:
	from sentra_ats.subscription import live_conf

	return bool(live_conf().get("hris_lock_modules", 1))


def strip(dt, full=(ADMIN,)):
	"""Take every right on a doctype away from every role outside `full`, whose roles keep a full row."""
	setup_custom_perms(dt)  # copies the standard rows into Custom DocPerm the first time, as the Role Permissions Manager does
	# System Manager needs a full row of its own: if no role may read the doctype, Frappe also refuses field access to
	# Administrator ("You do not have permission to access field: ..."), and HR forms query these doctypes.
	for role in full:
		give_all(dt, role)
	for row in frappe.get_all("Custom DocPerm", filters={"parent": dt, "role": ("not in", list(full))}, fields=["name", *rights]):
		if any(row[p] for p in rights):
			update_custom_docperm(row.name, {p: 0 for p in rights})


def give_all(dt, role):
	add_permission(dt, role, 0)
	row = frappe.db.get_value("Custom DocPerm", {"parent": dt, "role": role, "permlevel": 0, "if_owner": 0})
	if row:
		update_custom_docperm(row, {p: 1 for p in rights})


def lacks_rights(permissions, role, submittable) -> bool:
	need = ("read", "write", "create", "delete") + (("submit", "cancel", "amend") if submittable else ())
	return not any(
		p.get("role") == role and not p.get("permlevel") and not p.get("if_owner") and all(p.get(t) for t in need)
		for p in permissions
	)


def grant_hr_admin():
	"""Only doctypes where the HR Manager is still short of a right are touched, so upstream permissions keep applying
	everywhere else."""
	names = set(frappe.get_all("DocType", filters={"module": ("in", HR_MODULES), "istable": 0}, pluck="name"))
	for dt in (names | set(HR_EXTRA)) - set(PLATFORM_ONLY):
		if not frappe.db.exists("DocType", dt):
			continue
		meta = frappe.get_meta(dt)
		if lacks_rights(meta.permissions, HR_ADMIN, meta.is_submittable):
			setup_custom_perms(dt)
			give_all(dt, HR_ADMIN)


def revoke_generic(dt):
	"""Remove the rights every desk user gets; rows of job roles are untouched."""
	setup_custom_perms(dt)
	for row in frappe.get_all("Custom DocPerm", filters={"parent": dt, "role": ("in", EVERYONE)}, fields=["name", *rights]):
		if any(row[p] for p in rights):
			update_custom_docperm(row.name, {p: 0 for p in rights})


def apply():
	"""One save per permission row that still grants something, so a repeat run (every migrate) is nearly free."""
	for dt in LOCKED_DOCTYPES + ADMIN_ONLY:
		if frappe.db.exists("DocType", dt):
			strip(dt, FULL_ROLES)
	grant_hr_admin()
	for dt in NOT_FOR_EVERYONE:
		if frappe.db.exists("DocType", dt):
			revoke_generic(dt)
	for report in LOCKED_REPORTS:
		if not frappe.db.exists("Report", report):
			continue
		name = frappe.db.exists("Custom Role", {"report": report})
		doc = frappe.get_doc("Custom Role", name) if name else frappe.new_doc("Custom Role")
		doc.report = report
		doc.set("roles", [{"role": ADMIN}, {"role": HR_ADMIN}])
		doc.save(ignore_permissions=True)
	frappe.clear_cache()


def revert():
	for dt in LOCKED_DOCTYPES + ADMIN_ONLY + NOT_FOR_EVERYONE:
		if frappe.db.exists("DocType", dt):
			reset_perms(dt)
	for name in frappe.get_all("Custom Role", filters={"report": ("in", LOCKED_REPORTS)}, pluck="name"):
		frappe.delete_doc("Custom Role", name, ignore_permissions=True)
	frappe.clear_cache()


def after_migrate():
	if enabled():
		apply()

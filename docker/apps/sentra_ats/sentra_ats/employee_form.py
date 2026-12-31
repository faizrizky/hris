"""Employee form rules from E2E findings 2.1 and 2.2: user details changed only through the account dialog, salary expense,
confirmation date from the probation period, no Connections tab."""

import frappe
from frappe import _
from frappe.utils import add_months, cint, flt

from sentra_ats.employee_account import default_user_permission

ADMIN = "System Manager"
# Columns of the employee list, the same on every site.
LIST_COLUMNS = ("employee_name", "branch", "department", "designation", "employment_type")
# System Manager only (asked for in E2E finding 2.1).
ADMIN_FIELDS = ("ctc", "employee_advance_account", "new_workplace")
USER_FIELDS = ("user_id", "create_user_automatically", "create_user_permission")
DESCRIPTION = "Gross salary and reimbursements paid since joining (submitted salary slips and expense claims)."


def confirmation_date(joined, probation_months):
	months = cint(probation_months)
	return str(add_months(joined, months)) if joined and months > 0 else None


def validate(doc, method=None):
	guard_user_details(doc)
	default_user_permission(doc)
	if doc.get("user_id") and not doc.get("prefered_contact_email"):
		# Salary slips and leave notices are emailed to prefered_email, which stays empty unless this is chosen.
		doc.prefered_contact_email, doc.prefered_email = "User ID", doc.user_id
	if not doc.get("final_confirmation_date"):
		doc.final_confirmation_date = confirmation_date(doc.get("date_of_joining"), doc.get("custom_probation_months"))


def guard_user_details(doc):
	# Not a permlevel: the mobile app filters Employee by user_id over REST, which a field level would forbid.
	if doc.flags.ignore_permissions or not getattr(frappe.local, "request", None) or ADMIN in frappe.get_roles():
		return
	old = doc.get_doc_before_save()
	for field in USER_FIELDS:
		doc.set(field, old.get(field) if old else None)


@frappe.whitelist()
def salary_expense(employee: str):
	"""What the company has paid for this employee so far, in company currency."""
	frappe.has_permission("Employee", "read", employee, throw=True)
	if not frappe.has_permission("Salary Slip", "read"):
		frappe.throw(_("You are not permitted to access this resource."), frappe.PermissionError)
	slips = frappe.get_list("Salary Slip", filters={"employee": employee, "docstatus": 1}, fields=["base_gross_pay"], limit_page_length=0)
	claims = frappe.get_all("Expense Claim", filters={"employee": employee, "docstatus": 1}, fields=["total_sanctioned_amount"])
	return sum(flt(s.base_gross_pay) for s in slips) + sum(flt(c.total_sanctioned_amount) for c in claims)


def setup():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter
	from frappe.permissions import add_permission, update_permission_property

	from sentra_ats.lite.profile import LEVEL

	create_custom_fields({"Employee": [
		{"fieldname": "custom_login_account", "label": "Set Email, Password and Access", "fieldtype": "Button",
			"insert_after": "user_id", "depends_on": "eval:!doc.__islocal"},
		{"fieldname": "custom_salary_expense", "label": "Salary Expense", "fieldtype": "Currency", "read_only": 1,
			"no_copy": 1, "insert_after": "salary_mode", "description": DESCRIPTION},
	], "Company": [
		{"fieldname": "custom_payslip_signer", "label": "Payslip Signer", "fieldtype": "Link", "options": "Employee",
			"insert_after": "default_letter_head",
			"description": "Employee whose name and designation are signed on the payslip print format."},
	]}, update=True)
	make_property_setter("Employee", "connections_tab", "hidden", 1, "Check")
	make_property_setter("Employee", None, "show_title_field_in_link", 1, "Check", for_doctype=True)
	for field in LIST_COLUMNS:
		make_property_setter("Employee", field, "in_list_view", 1, "Check")
	make_property_setter("Employee", "create_user_permission", "hidden", 1, "Check")
	make_property_setter("Employee", "create_user_permission", "default", "1", "Text")
	make_property_setter("Employee", "user_id", "label", "Email", "Data")
	# Collapsed, the section hid the email and the account button from HR.
	make_property_setter("Employee", "erpnext_user", "collapsible", 0, "Check")
	for field in ADMIN_FIELDS:
		make_property_setter("Employee", field, "permlevel", LEVEL, "Int")
	add_permission("Employee", ADMIN, LEVEL)
	for ptype in ("read", "write"):
		update_permission_property("Employee", ADMIN, LEVEL, ptype, 1)


def fill_employee_number(doc, method=None):
	"""A site whose HR Settings makes the number mandatory refused to save employees created without one (a transfer
	failed on submit). HRMS itself fills old records with the ID."""
	if not doc.get("employee_number"):
		doc.employee_number = doc.name

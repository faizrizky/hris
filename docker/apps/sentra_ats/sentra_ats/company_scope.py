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

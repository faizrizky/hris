"""A transfer or promotion changes where someone sits in the company; any other change goes through the Employee form."""

import frappe
from frappe import _

ALLOWED = ("branch", "department", "employee_number", "designation", "company")


def outside(fieldnames):
	return [f for f in fieldnames if f not in ALLOWED]


def validate(doc, method=None):
	table = "promotion_details" if doc.doctype == "Employee Promotion" else "transfer_details"
	if frappe.session.user != "Administrator" and outside([d.fieldname for d in doc.get(table)]):
		frappe.throw(_("Only Branch, Department, Employee Number, Designation and Company can be changed here."))

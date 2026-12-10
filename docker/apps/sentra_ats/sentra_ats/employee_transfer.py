"""A transfer moves an employee between departments, designations and branches; any other change goes through the Employee form."""

import frappe
from frappe import _

ALLOWED = ("department", "designation", "branch")


def outside(fieldnames):
	return [f for f in fieldnames if f not in ALLOWED]


def validate(doc, method=None):
	if outside([d.fieldname for d in doc.transfer_details]):
		frappe.throw(_("A transfer can only change the Department, Designation or Branch."))

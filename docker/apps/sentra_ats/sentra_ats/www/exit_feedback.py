import frappe
from frappe import _
from frappe.utils import now_datetime

from sentra_ats.exit_questionnaire import find, problem

no_cache = 1


def get_context(context):
	context.no_breadcrumbs = True
	frappe.local.lang = "en" if frappe.form_dict.get("lang") == "en" else "id"
	token = frappe.form_dict.get("token")
	row = find(token)
	if problem(row, now_datetime()):
		context.error = _("This link is invalid, expired or already used. Please contact the HR team.")
		return
	context.token = token
	context.employee_name = row.employee_name
	context.company = row.company

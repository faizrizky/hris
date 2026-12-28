"""Sites that list their menu entries (hris_menu_only) get Branch and Shift Request back."""

import frappe
from frappe.installer import update_site_config

ADD = {"HR Setup": "Branch", "Shift & Attendance": "Shift Request"}


def execute():
	only = frappe.conf.get("hris_menu_only")
	if not only:
		return
	for sidebar, doctype in ADD.items():
		if sidebar in only and doctype not in only[sidebar]:
			only[sidebar].append(doctype)
	update_site_config("hris_menu_only", only)

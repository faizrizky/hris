"""Sites that list their menu entries (hris_menu_only) get Job Portal, so HR can see openings as a candidate does."""

import frappe
from frappe.installer import update_site_config


def execute():
	only = frappe.conf.get("hris_menu_only")
	if only and "/jobs" not in only.get("Recruitment", ["/jobs"]):
		only["Recruitment"].append("/jobs")
		update_site_config("hris_menu_only", only)

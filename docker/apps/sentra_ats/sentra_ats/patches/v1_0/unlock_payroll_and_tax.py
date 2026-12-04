"""Payroll and Tax & Benefits are open to HR again: drop the overrides sentra_ats.lock had put on them."""

import frappe
from frappe.permissions import reset_perms

from sentra_ats.lock import RELEASED_DOCTYPES, RELEASED_REPORTS


def execute():
	for dt in RELEASED_DOCTYPES:
		if frappe.db.exists("DocType", dt):
			reset_perms(dt)
	for name in frappe.get_all("Custom Role", filters={"report": ("in", RELEASED_REPORTS)}, pluck="name"):
		frappe.delete_doc("Custom Role", name, ignore_permissions=True)
	frappe.clear_cache()

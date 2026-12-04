"""Employee Document files uploaded from the app were only attached, so the web form showed an empty File field."""

import frappe


def link_file(doc, method=None):
	if doc.attached_to_doctype == "Employee Document" and doc.attached_to_name and doc.file_url:
		if not frappe.db.get_value("Employee Document", doc.attached_to_name, "file"):
			frappe.db.set_value("Employee Document", doc.attached_to_name, "file", doc.file_url, update_modified=False)


def backfill():
	if not frappe.db.exists("DocType", "Employee Document"):
		return
	for name in frappe.get_all("Employee Document", filters={"file": ("is", "not set")}, pluck="name"):
		url = frappe.db.get_value(
			"File", {"attached_to_doctype": "Employee Document", "attached_to_name": name}, "file_url", order_by="creation desc"
		)
		if url:
			frappe.db.set_value("Employee Document", name, "file", url, update_modified=False)

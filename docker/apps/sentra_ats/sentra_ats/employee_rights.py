"""Employees create and decide records only through the app's server scripts.

A DocPerm row that does not say create=0 and delete=0 gets both (Frappe defaults them to 1), so seeded "read only"
employee rows could create, change and delete. Write stays only where the app uploads a file into the employee's own
record, and every other field there is moved to permlevel 1 so REST cannot set it (e.g. approve one's own overtime).
"""

import frappe
from frappe.permissions import add_permission, update_permission_property

READ_ONLY = ("HR Announcement",)
# DocType: the fields an employee may still fill in on their own record
ATTACH_ONLY = {
	"Employee Document": ("file",),
	"Profile Change Request": ("photo",),
	"Face Enrollment": ("selfie",),
	"Overtime Request": (),
}
HR_ROLES = ("HR Manager", "HR User", "System Manager")
LAYOUT = ("Section Break", "Column Break", "Tab Break", "HTML")


def _has_row(doctype, role, permlevel):
	return any(p.role == role and (p.permlevel or 0) == permlevel for p in frappe.get_meta(doctype).permissions)


def _lock_fields(doctype, open_fields):
	for df in frappe.get_meta(doctype).fields:
		if df.fieldname in open_fields or df.fieldtype in LAYOUT or df.permlevel:
			continue
		if df.get("is_custom_field"):
			frappe.db.set_value("Custom Field", {"dt": doctype, "fieldname": df.fieldname}, "permlevel", 1)
		else:
			frappe.db.set_value("DocField", {"parent": doctype, "fieldname": df.fieldname}, "permlevel", 1)
	frappe.clear_cache(doctype=doctype)


def lock_self_approval():
	"""Nobody approves their own leave or expense. Set once, so a company that turns it off stays off."""
	if frappe.db.get_default("sigi_self_approval_locked"):
		return
	for field in ("prevent_self_leave_approval", "prevent_self_expense_approval"):
		if frappe.get_meta("HR Settings").has_field(field):
			frappe.db.set_single_value("HR Settings", field, 1)
	frappe.db.set_default("sigi_self_approval_locked", 1)


def setup_employee_rights():
	for doctype in (*READ_ONLY, *ATTACH_ONLY):
		if not frappe.db.exists("DocType", doctype):
			continue
		if doctype in ATTACH_ONLY:
			# HR gets level 1 first, so nothing is hidden from HR even for a moment.
			for role in HR_ROLES:
				if _has_row(doctype, role, 0) and not _has_row(doctype, role, 1):
					add_permission(doctype, role, 1)
				if _has_row(doctype, role, 1):
					update_permission_property(doctype, role, 1, "write", 1)
			_lock_fields(doctype, ATTACH_ONLY[doctype])
		if _has_row(doctype, "Employee", 0):
			# create and delete before write: Frappe refuses a row with create but no write.
			for ptype in ("create", "delete", *(("write",) if doctype in READ_ONLY else ())):
				update_permission_property(doctype, "Employee", 0, ptype, 0)
		frappe.clear_cache(doctype=doctype)

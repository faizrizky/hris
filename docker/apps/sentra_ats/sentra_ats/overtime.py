"""Overtime Request is a custom document that only the employee and HR could reach. The supervisor (the employee's
"reports to") and the leave approver also read and decide their team's requests, as they already can in the app."""

import frappe

HR_ROLES = {"System Manager", "HR Manager", "HR User"}


def _employees_of(user):
	"""Employees whose supervisor, or leave approver, is this user."""
	mine = frappe.get_all("Employee", filters={"user_id": user}, pluck="name")
	by_boss = frappe.get_all("Employee", filters={"reports_to": ("in", mine or [""])}, pluck="name")
	by_approver = frappe.get_all("Employee", filters={"leave_approver": user}, pluck="name")
	return set(by_boss) | set(by_approver)


def has_permission(doc, ptype=None, user=None, debug=False):
	"""A controller can only deny: Frappe treats anything but True as "no", so every allowed case answers True."""
	user = user or frappe.session.user
	if HR_ROLES & set(frappe.get_roles(user)) or doc.owner == user or not doc.get("employee"):
		return True
	own = frappe.db.get_value("Employee", {"user_id": user}, "name")
	if own and doc.employee == own:
		return True
	return doc.employee in _employees_of(user)


def query_conditions(user=None):
	user = user or frappe.session.user
	if HR_ROLES & set(frappe.get_roles(user)):
		return ""
	team = _employees_of(user) | set(frappe.get_all("Employee", filters={"user_id": user}, pluck="name"))
	quoted = ", ".join(frappe.db.escape(e) for e in team) or "''"
	return f"(`tabOvertime Request`.employee in ({quoted}) or `tabOvertime Request`.owner = {frappe.db.escape(user)})"

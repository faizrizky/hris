"""Attendance appears the moment someone checks in, and late entry / early exit are read from the shift's working hours.

HRMS only builds attendance from check-ins after the shift has ended, and only when its scheduler runs, so an employee
who just clocked in saw nothing and HR's list stayed empty. Leave, WFH and corrections already create their own
attendance in HRMS; this only covers check-ins and never touches a day those already own.
"""

import frappe
from frappe.utils import get_datetime, getdate

OWN_STATUSES = ("Present", "Half Day", "Absent")


def day_summary(logs, shift):
	"""(status, in_time, out_time, hours, late, early) for one day's check-ins; `shift` is a dict or None.

	shortcut: night shifts (end before start) skip the early-exit test, when a client runs them compare against the next day.
	"""
	ins = [get_datetime(x["time"]) for x in logs if x["log_type"] == "IN"]
	if not ins:
		return None
	first = min(ins)
	outs = [get_datetime(x["time"]) for x in logs if x["log_type"] == "OUT" and get_datetime(x["time"]) > first]
	last = max(outs) if outs else None
	hours = round((last - first).total_seconds() / 3600, 2) if last else 0
	late = early = 0
	if shift:
		start, end = shift["start_time"], shift["end_time"]
		grace_in, grace_out = (shift.get("late_entry_grace_period") or 0) * 60, (shift.get("early_exit_grace_period") or 0) * 60
		if shift.get("enable_late_entry_marking"):
			late = int(_seconds(first) > start.total_seconds() + grace_in)
		if last and shift.get("enable_early_exit_marking") and end > start:
			early = int(_seconds(last) < end.total_seconds() - grace_out)
	status = "Present"
	if last and shift:
		if shift.get("working_hours_threshold_for_absent") and hours < shift["working_hours_threshold_for_absent"]:
			status = "Absent"
		elif shift.get("working_hours_threshold_for_half_day") and hours < shift["working_hours_threshold_for_half_day"]:
			status = "Half Day"
	return status, first, last, hours, late, early


def _seconds(moment):
	return moment.hour * 3600 + moment.minute * 60 + moment.second


def get_shift(employee, name):
	name = name or frappe.db.get_value("Employee", employee, "default_shift")
	if not name:
		return None
	return frappe.db.get_value("Shift Type", name, [
		"name", "start_time", "end_time", "enable_late_entry_marking", "late_entry_grace_period",
		"enable_early_exit_marking", "early_exit_grace_period", "working_hours_threshold_for_half_day",
		"working_hours_threshold_for_absent"], as_dict=True)


def on_checkin(doc, method=None):
	"""Employee Checkin after_insert: create or refresh the day's attendance. A failure here must never block clocking in."""
	if (doc.get("custom_review_status") or "") == "Needs Review":
		return  # unverified offline check-in: HR decides first
	try:
		frappe.db.savepoint("live_attendance")
		sync_day(doc.employee, getdate(doc.time), doc.get("shift"))
	except Exception:
		frappe.db.rollback(save_point="live_attendance")
		frappe.log_error(title="Live attendance")


def sync_day(employee, day, shift_name=None):
	rows = frappe.get_all("Employee Checkin", filters={"employee": employee, "time": ("between", [f"{day} 00:00:00", f"{day} 23:59:59"])},
		fields=["name", "log_type", "time", "custom_review_status", "shift"], order_by="time asc")
	rows = [r for r in rows if (r.custom_review_status or "") != "Needs Review"]
	shift = get_shift(employee, shift_name or next((r.shift for r in rows if r.shift), None))
	summary = day_summary(rows, shift)
	if not summary:
		return
	status, first, last, hours, late, early = summary
	values = {"status": status, "in_time": first, "out_time": last, "working_hours": hours, "late_entry": late, "early_exit": early}
	existing = frappe.db.get_value("Attendance", {"employee": employee, "attendance_date": day, "docstatus": ("!=", 2)},
		["name", "status", "docstatus", "leave_application", "attendance_request"], as_dict=True)
	if existing:
		if existing.status not in OWN_STATUSES or existing.leave_application or existing.attendance_request:
			return
		frappe.db.set_value("Attendance", existing.name, values)
		name = existing.name
	else:
		attendance = frappe.get_doc({"doctype": "Attendance", "employee": employee, "attendance_date": day,
			"shift": shift.name if shift else None, **values})
		attendance.insert(ignore_permissions=True)
		attendance.submit()
		name = attendance.name
	frappe.db.set_value("Employee Checkin", {"name": ("in", [r.name for r in rows])}, "attendance", name, update_modified=False)

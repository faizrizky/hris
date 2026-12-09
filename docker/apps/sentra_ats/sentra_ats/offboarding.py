"""E2E findings 8.1, 8.4 and 8.5: borrowed assets, the reference letter (paklaring) and finishing a separation."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

LETTER = "Paklaring"
HTML = """
{{ letter_head }}
<div style="font-family: serif; font-size: 12pt; line-height: 1.7">
  <h3 style="text-align:center; margin-bottom:0">{{ _("CERTIFICATE OF EMPLOYMENT") }}</h3>
  <p style="text-align:center; margin-top:0">{{ _("Number") }}: {{ doc.name }}/SKK/{{ frappe.utils.nowdate()[:4] }}</p>
  <p>{{ _("{0} hereby states that:").format(doc.company) }}</p>
  <table style="margin-left:24px">
    <tr><td style="width:160px">{{ _("Name") }}</td><td>: {{ doc.employee_name }}</td></tr>
    <tr><td>{{ _("Employee Number") }}</td><td>: {{ doc.name }}</td></tr>
    <tr><td>{{ _("Designation") }}</td><td>: {{ doc.designation or "-" }}</td></tr>
    <tr><td>{{ _("Department") }}</td><td>: {{ doc.department or "-" }}</td></tr>
  </table>
  <p>{{ _("has worked at our company from {0} until {1}.").format(frappe.utils.formatdate(doc.date_of_joining, "dd-MM-yyyy"), frappe.utils.formatdate(doc.relieving_date, "dd-MM-yyyy") if doc.relieving_date else "-") }}</p>
  <p>{{ _("During employment, the person concerned carried out their duties. We thank them for their contribution and wish them success in the future.") }}</p>
  <p>{{ _("This certificate is made to be used as appropriate.") }}</p>
  <p style="margin-top:40px">{{ frappe.utils.formatdate(frappe.utils.nowdate(), "dd-MM-yyyy") }}<br>{{ doc.company }}</p>
  <p style="margin-top:70px">( ______________________ )<br>{{ _("Human Resources Department") }}</p>
</div>
"""


def should_leave(status, relieving_date, today):
	return status == "Active" and bool(relieving_date) and getdate(relieving_date) <= getdate(today)


def separation_open(employee):
	"""A submitted separation whose activities are not all done: the employee stays until they are."""
	return bool(frappe.db.exists("Employee Separation", {"employee": employee, "docstatus": 1, "boarding_status": ("!=", "Completed")}))


def validate_employee(doc, method=None):
	if should_leave(doc.status, doc.get("relieving_date"), nowdate()) and not separation_open(doc.name):
		if frappe.db.exists("Employee", {"reports_to": doc.name, "status": "Active"}):
			return  # ERPNext refuses Left while others still report to this employee
		doc.status = "Left"


def mark_left_daily():
	"""Relieving dates set in advance take effect on the day."""
	for name in frappe.get_all(
		"Employee", filters=[["status", "=", "Active"], ["relieving_date", "is", "set"], ["relieving_date", "<=", nowdate()]], pluck="name"
	):
		try:
			doc = frappe.get_doc("Employee", name)
			doc.save(ignore_permissions=True)
		except Exception:
			frappe.log_error(title="Mark employee as Left failed", message=frappe.get_traceback())


def leave_date(begins_on, today):
	"""The relieving date a finished separation gives: when it was planned to begin, but never in the past."""
	return max(getdate(begins_on or today), getdate(today))


def on_task_update(doc, method=None):
	"""Task on_update: the last open task of a submitted separation is done, so the employee leaves."""
	if doc.status != "Completed" or not doc.get("project"):
		return
	separation = frappe.db.get_value("Employee Separation", {"project": doc.project, "docstatus": 1})
	if not separation:
		return
	if frappe.db.count("Task", {"project": doc.project, "name": ("!=", doc.name), "status": ("not in", ("Completed", "Cancelled"))}):
		return
	finish(separation)


def on_separation_submit(doc, method=None):
	"""A submitted separation gets its Exit Interview; one without activities has nothing else to wait for."""
	plan_relieving_date(doc)
	create_exit_interview(doc)
	if not doc.get("activities"):
		finish(doc.name)


def plan_relieving_date(doc):
	"""The Exit Interview insists on a relieving date, so the planned last day is set when the separation is submitted.
	Written straight to the table: the employee only turns Left once the separation is complete (see validate_employee)."""
	if not frappe.db.get_value("Employee", doc.employee, "relieving_date"):
		frappe.db.set_value("Employee", doc.employee, "relieving_date", leave_date(doc.boarding_begins_on, nowdate()))


def create_exit_interview(doc):
	"""The interview is created for HR to schedule, once per separation. A failure must never block the submit."""
	ref = {"ref_doctype": "Employee Separation", "reference_document_name": doc.name}
	if frappe.db.exists("Exit Interview", {**ref, "docstatus": ("!=", 2)}):
		return
	try:
		frappe.db.savepoint("exit_interview")
		frappe.get_doc({"doctype": "Exit Interview", "employee": doc.employee, "company": doc.company, "status": "Pending",
			"date": doc.boarding_begins_on or nowdate(), **ref}).insert(ignore_permissions=True)
	except Exception:
		frappe.db.rollback(save_point="exit_interview")
		frappe.log_error(title="Exit Interview was not created")
		doc.add_comment("Comment", _("The Exit Interview could not be created automatically. Create it from the Exit Interview menu."))


def setup_exit_questionnaire():
	"""HR Settings is System Manager only, so the exit questionnaire settings (which Exit Interview insists on) are filled in
	here: a web form for the employee's answers and HRMS's own notification template."""
	if not frappe.db.exists("DocType", "Exit Interview"):
		return
	from sentra_ats.exit_questionnaire import setup as questionnaire_fields

	questionnaire_fields()
	try:
		form = frappe.db.get_value("Web Form", {"doc_type": "Exit Interview", "published": 1})
		if not form:
			form = frappe.get_doc({"doctype": "Web Form", "title": "Exit Questionnaire", "route": "exit-questionnaire",
				"doc_type": "Exit Interview", "module": "HR", "is_standard": 0, "published": 1, "login_required": 1, "allow_edit": 1,
				"web_form_fields": [
					{"fieldname": "employee_name", "fieldtype": "Data", "label": "Employee Name", "read_only": 1},
					{"fieldname": "interview_summary", "fieldtype": "Text Editor", "label": "Your Feedback", "reqd": 1},
				]}).insert(ignore_permissions=True).name
		template = "Exit Questionnaire Notification"
		for field, value in (("exit_questionnaire_web_form", form),
				("exit_questionnaire_notification_template", template if frappe.db.exists("Email Template", template) else "")):
			if value and not frappe.db.get_single_value("HR Settings", field):
				frappe.db.set_single_value("HR Settings", field, value)
	except Exception:
		frappe.log_error(title="Exit questionnaire setup")


def finish(separation):
	"""Completed separation: set the relieving date; the employee turns Left (on that day if it is later), see on_employee_left."""
	doc = frappe.get_doc("Employee Separation", separation)
	doc.db_set("boarding_status", "Completed")
	employee = frappe.get_doc("Employee", doc.employee)
	if employee.status != "Active":
		return
	if not employee.relieving_date:
		employee.relieving_date = leave_date(doc.boarding_begins_on, nowdate())
	employee.save(ignore_permissions=True)
	if employee.status == "Active" and getdate(employee.relieving_date) <= getdate(nowdate()):
		doc.add_comment("Comment", _("The employee stays Active: other active employees still report to them. Change their approver first."))


def on_employee_left(doc, method=None):
	"""Employee on_update: when the status turns Left, the login and the approved devices go with it."""
	before = doc.get_doc_before_save()
	if doc.status != "Left" or (before and before.status == "Left"):
		return
	frappe.db.set_value("Registered Device", {"employee": doc.name, "status": "Approved"}, "status", "Rejected")
	user = doc.get("user_id")
	if user and user not in ("Administrator", "Guest") and "System Manager" not in frappe.get_roles(user):
		from frappe.sessions import clear_sessions

		frappe.db.set_value("User", user, "enabled", 0)
		clear_sessions(user, force=True)


@frappe.whitelist()
def open_activities(separation: str):
	doc = frappe.get_doc("Employee Separation", separation)
	doc.check_permission("read")
	tasks = [a.task for a in doc.activities if a.task]
	return frappe.get_all("Task", filters={"name": ("in", tasks), "status": ("!=", "Completed")}, fields=["name", "subject"]) if tasks else []


@frappe.whitelist(methods=["POST"])
def complete_activities(separation: str, tasks: str):
	doc = frappe.get_doc("Employee Separation", separation)
	doc.check_permission("write")
	own = {a.task for a in doc.activities if a.task}
	for name in frappe.parse_json(tasks):
		if name not in own:
			frappe.throw(_("You are not permitted to access this resource."), frappe.PermissionError)
		task = frappe.get_doc("Task", name)
		task.status = "Completed"
		task.flags.ignore_permissions = True
		task.save()
	# The boarding status follows the project's progress.
	if doc.project:
		percent = frappe.db.get_value("Project", doc.project, "percent_complete") or 0
		status = "Completed" if percent >= 100 else ("In Process" if percent > 0 else "Pending")
		doc.db_set("boarding_status", status)
	return doc.boarding_status


def setup():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
	from frappe.permissions import add_permission, update_permission_property

	# Borrowed assets get their own tab, just before Exit, instead of the end of the Overview tab.
	own = {"custom_assets_tab", "custom_assets_section", "custom_borrowed_assets"}
	names = [f.fieldname for f in frappe.get_meta("Employee", cached=False).fields if f.fieldname not in own]
	create_custom_fields({"Employee": [
		{"fieldname": "custom_assets_tab", "label": "Asset", "fieldtype": "Tab Break", "insert_after": names[names.index("exit") - 1]},
		{"fieldname": "custom_assets_section", "label": "Borrowed Assets", "fieldtype": "Section Break", "insert_after": "custom_assets_tab"},
		{"fieldname": "custom_borrowed_assets", "label": "Borrowed Assets", "fieldtype": "Table",
			"options": "Employee Borrowed Asset", "insert_after": "custom_assets_section"},
	]}, update=True)
	setup_exit_questionnaire()
	# HRMS lets only System Manager submit a separation, so HR saw Save and never Submit.
	add_permission("Employee Separation", "HR Manager", 0)
	update_permission_property("Employee Separation", "HR Manager", 0, "submit", 1)
	if frappe.db.exists("DocType", "Asset"):
		for role in ("HR Manager", "HR User"):
			add_permission("Asset", role, 0)  # read only: buying and depreciation stay with the asset roles
	if frappe.db.exists("Sidebar", "HR Setup"):
		from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item

		add_site_sidebar_item("HR Setup", {"label": "Asset", "type": "Link", "link_type": "DocType", "link_to": "Asset",
			"icon": "package", "collapsible": 1})
	values = {"doc_type": "Employee", "module": "Sentra ATS", "custom_format": 1, "print_format_type": "Jinja", "standard": "No",
		"html": HTML, "disabled": 0}
	if frappe.db.exists("Print Format", LETTER):
		pf = frappe.get_doc("Print Format", LETTER)
		pf.update(values)
		pf.save(ignore_permissions=True)
	else:
		frappe.get_doc({"doctype": "Print Format", "name": LETTER, **values}).insert(ignore_permissions=True)

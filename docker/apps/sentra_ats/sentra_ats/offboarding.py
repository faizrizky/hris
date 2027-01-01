"""E2E findings 8.1, 8.4 and 8.5: borrowed assets, the reference letter (paklaring) and finishing a separation."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

LETTER = "Paklaring"
HTML = """
{{ letter_head }}
{% set head = hr_head(doc.company) %}
<div style="font-family: serif; font-size: 12pt; line-height: 1.6">
  <h3 style="text-align:center; margin-bottom:0; text-decoration:underline">{{ _("CERTIFICATE OF EMPLOYMENT") }}</h3>
  <p style="text-align:center; margin-top:0">{{ _("Number") }}: {{ doc.name }}/SKK/{{ frappe.utils.nowdate()[:4] }}</p>
  <p>{{ _("The undersigned:") }}</p>
  <table style="margin-left:24px">
    <tr><td style="width:180px">{{ _("Name") }}</td><td>: {{ head.name or "______________________" }}</td></tr>
    <tr><td>{{ _("Designation") }}</td><td>: {{ head.designation or _("Head of Human Resources") }}</td></tr>
    <tr><td>{{ _("Company") }}</td><td>: {{ doc.company }}</td></tr>
  </table>
  <p>{{ _("hereby certifies that:") }}</p>
  <table style="margin-left:24px">
    <tr><td style="width:180px">{{ _("Name") }}</td><td>: {{ doc.employee_name }}</td></tr>
    <tr><td>{{ _("Employee Number") }}</td><td>: {{ doc.name }}</td></tr>
    <tr><td>{{ _("Last Designation") }}</td><td>: {{ doc.designation or "-" }}</td></tr>
    <tr><td>{{ _("Department") }}</td><td>: {{ doc.department or "-" }}</td></tr>
  </table>
  <p>{{ _("has worked at {0} from {1} until {2}.").format(doc.company, frappe.utils.formatdate(doc.date_of_joining, "dd MMMM yyyy"), frappe.utils.formatdate(doc.relieving_date, "dd MMMM yyyy") if doc.relieving_date else "-") }}
  {% if doc.resignation_letter_date %}{{ _("The person concerned left the company at their own request.") }}{% endif %}</p>
  <p>{{ _("During their employment, the person concerned showed dedication and good conduct and never acted to the detriment of the company. We thank them for their contribution and wish them success in their future career.") }}</p>
  <p>{{ _("This certificate is issued to be used as appropriate.") }}</p>
  <p style="margin-top:24px">{{ frappe.utils.formatdate(frappe.utils.nowdate(), "dd MMMM yyyy") }}</p>
  <table style="width:100%; margin-top:8px; text-align:center">
    <tr><td style="width:50%">{{ _("On behalf of") }} {{ doc.company }}</td><td>{{ _("The person concerned") }}</td></tr>
    <tr><td style="height:90px"></td><td></td></tr>
    <tr><td><u>{{ head.name or "______________________" }}</u><br>{{ head.designation or _("Head of Human Resources") }}</td>
      <td><u>{{ doc.employee_name }}</u><br>{{ doc.designation or "" }}</td></tr>
  </table>
</div>
"""


HEAD_WORDS = ("head", "kepala", "manager", "manajer", "direktur", "director", "chief", "lead")


def pick_hr_head(rows):
	"""rows: (name, designation) of the company's HR Managers, longest serving first; a head-of title wins."""
	return next((r for r in rows if any(w in (r[1] or "").lower() for w in HEAD_WORDS)), rows[0] if rows else None)


def hr_head(company):
	"""Who signs the letter for the company (Jinja `hr_head`): an active employee holding HR Manager."""
	users = frappe.get_all("Has Role", filters={"role": "HR Manager", "parenttype": "User"}, pluck="parent")
	rows = frappe.get_all("Employee", filters={"company": company, "status": "Active", "user_id": ("in", users or [""])},
		fields=["employee_name", "designation"], order_by="date_of_joining asc", as_list=True)
	head = pick_hr_head(rows)
	return frappe._dict(name=head[0], designation=head[1]) if head else frappe._dict()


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
	if doc.status != "Completed":
		return
	frappe.db.set_value("Employee Boarding Activity", {"task": doc.name}, "custom_done", 1, update_modified=False)
	if not doc.get("project"):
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
	cancel_leave_after_last_day(doc)
	user = doc.get("user_id")
	if user and user not in ("Administrator", "Guest") and "System Manager" not in frappe.get_roles(user):
		from frappe.sessions import clear_sessions

		frappe.db.set_value("User", user, "enabled", 0)
		clear_sessions(user, force=True)


def cancel_leave_after_last_day(doc):
	"""Approved leave that starts after the last working day is void: the days go back to the balance."""
	if not doc.get("relieving_date"):
		return
	for name in frappe.get_all("Leave Application", filters={"employee": doc.name, "docstatus": 1, "from_date": (">", doc.relieving_date)}, pluck="name"):
		try:
			leave = frappe.get_doc("Leave Application", name)
			leave.flags.ignore_permissions = True
			leave.cancel()
			leave.add_comment("Comment", _("Cancelled because the employee left on {0}.").format(doc.relieving_date))
		except Exception:
			frappe.log_error(title="Cancel leave after last day failed", message=frappe.get_traceback())


def validate_leave_before_relieving(doc, method=None):
	"""No new leave beyond the last working day."""
	relieving = frappe.db.get_value("Employee", doc.employee, "relieving_date") if doc.get("employee") else None
	if relieving and doc.get("from_date") and getdate(doc.from_date) > getdate(relieving):
		frappe.throw(_("Leave cannot start after the employee's last working day ({0}).").format(relieving))


def on_onboarding_update(doc, method=None):
	"""Employee Onboarding on_update_after_submit: once completed, every activity shows as done."""
	if doc.get("boarding_status") == "Completed":
		for row in doc.get("activities") or []:
			if not row.get("custom_done"):
				frappe.db.set_value(row.doctype, row.name, "custom_done", 1, update_modified=False)


def on_separation_update(doc, method=None):
	"""Employee Separation on_update_after_submit: a ticked activity completes its task (and the last one, the separation)."""
	done = [a.task for a in doc.activities if a.get("custom_done") and a.task]
	open_tasks = frappe.get_all("Task", filters={"name": ("in", done), "status": ("!=", "Completed")}, pluck="name") if done else []
	for name in open_tasks:
		task = frappe.get_doc("Task", name)
		task.status = "Completed"
		task.flags.ignore_permissions = True
		task.save()
	# The boarding status follows the project's progress.
	if open_tasks and doc.project and frappe.db.get_value("Employee Separation", doc.name, "boarding_status") != "Completed":
		percent = frappe.db.get_value("Project", doc.project, "percent_complete") or 0
		frappe.db.set_value("Employee Separation", doc.name, "boarding_status", "In Process" if percent < 100 else "Completed")


def setup():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter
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
	# Activities are ticked off in the separation's own table, after it is submitted.
	create_custom_fields({"Employee Boarding Activity": [{"fieldname": "custom_done", "label": "Done", "fieldtype": "Check",
		"insert_after": "begin_on", "in_list_view": 1, "columns": 1, "allow_on_submit": 1}]}, update=True)
	make_property_setter("Employee Separation", "activities", "allow_on_submit", 1, "Check")
	done = frappe.get_all("Task", filters={"status": "Completed"}, pluck="name")
	if done:
		frappe.db.set_value("Employee Boarding Activity", {"task": ("in", done), "custom_done": 0}, "custom_done", 1, update_modified=False)
	setup_exit_questionnaire()
	# HRMS lets only System Manager submit a separation, so HR saw Save and never Submit.
	add_permission("Employee Separation", "HR Manager", 0)
	update_permission_property("Employee Separation", "HR Manager", 0, "submit", 1)
	if frappe.db.exists("DocType", "Asset"):
		for role in ("HR Manager", "HR User"):
			add_permission("Asset", role, 0)
		# HR Manager registers and manages the assets lent to employees; HR User only reads them.
		for ptype in ("write", "create", "delete", "submit", "cancel", "amend"):
			update_permission_property("Asset", "HR Manager", 0, ptype, 1)
		for master in ("Asset Category", "Location", "Item"):
			add_permission(master, "HR Manager", 0)  # read, for the asset form's links
	if frappe.db.exists("Sidebar", "HR Setup"):
		from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item

		add_site_sidebar_item("HR Setup", {"label": "Asset", "type": "Link", "link_type": "DocType", "link_to": "Asset",
			"icon": "package", "collapsible": 1})
	values = {"doc_type": "Employee", "module": "Sigi ATS", "custom_format": 1, "print_format_type": "Jinja", "standard": "No",
		"html": HTML, "disabled": 0}
	if frappe.db.exists("Print Format", LETTER):
		pf = frappe.get_doc("Print Format", LETTER)
		pf.update(values)
		pf.save(ignore_permissions=True)
	else:
		frappe.get_doc({"doctype": "Print Format", "name": LETTER, **values}).insert(ignore_permissions=True)


def link_separation(doc, method=None):
	"""The Employee Separation picked on an exit interview also fills HRMS's own reference fields."""
	name = doc.get("custom_separation")
	if name:
		if frappe.db.get_value("Employee Separation", name, "employee") != doc.employee:
			frappe.throw(_("The Employee Separation belongs to another employee."))
		doc.ref_doctype, doc.reference_document_name = "Employee Separation", name
	elif doc.ref_doctype == "Employee Separation":
		doc.ref_doctype = doc.reference_document_name = None

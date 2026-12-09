"""E2E findings 8.1, 8.4 and 8.5: borrowed assets, the reference letter (paklaring) and finishing a separation."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

LETTER = "Paklaring"
HTML = """
<div style="font-family: serif; font-size: 12pt; line-height: 1.7">
  <h3 style="text-align:center; margin-bottom:0">SURAT KETERANGAN KERJA</h3>
  <p style="text-align:center; margin-top:0">Nomor: {{ doc.name }}/SKK/{{ frappe.utils.nowdate()[:4] }}</p>
  <p>Dengan ini {{ doc.company }} menerangkan bahwa:</p>
  <table style="margin-left:24px">
    <tr><td style="width:160px">Nama</td><td>: {{ doc.employee_name }}</td></tr>
    <tr><td>Nomor Karyawan</td><td>: {{ doc.name }}</td></tr>
    <tr><td>Jabatan</td><td>: {{ doc.designation or "-" }}</td></tr>
    <tr><td>Departemen</td><td>: {{ doc.department or "-" }}</td></tr>
  </table>
  <p>telah bekerja pada perusahaan kami sejak {{ frappe.utils.formatdate(doc.date_of_joining, "dd-MM-yyyy") }}
  sampai dengan {{ frappe.utils.formatdate(doc.relieving_date, "dd-MM-yyyy") if doc.relieving_date else "-" }}.</p>
  <p>Selama bekerja, yang bersangkutan telah menjalankan tugasnya. Kami mengucapkan terima kasih atas
  kontribusinya dan mendoakan keberhasilan di masa mendatang.</p>
  <p>Surat keterangan ini dibuat untuk dipergunakan sebagaimana mestinya.</p>
  <p style="margin-top:40px">{{ frappe.utils.formatdate(frappe.utils.nowdate(), "dd-MM-yyyy") }}<br>{{ doc.company }}</p>
  <p style="margin-top:70px">( ______________________ )<br>Bagian Sumber Daya Manusia</p>
</div>
"""


def should_leave(status, relieving_date, today):
	return status == "Active" and bool(relieving_date) and getdate(relieving_date) <= getdate(today)


def validate_employee(doc, method=None):
	if should_leave(doc.status, doc.get("relieving_date"), nowdate()):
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
	from frappe.permissions import add_permission

	# Borrowed assets get their own tab, just before Exit, instead of the end of the Overview tab.
	own = {"custom_assets_tab", "custom_assets_section", "custom_borrowed_assets"}
	names = [f.fieldname for f in frappe.get_meta("Employee", cached=False).fields if f.fieldname not in own]
	create_custom_fields({"Employee": [
		{"fieldname": "custom_assets_tab", "label": "Asset", "fieldtype": "Tab Break", "insert_after": names[names.index("exit") - 1]},
		{"fieldname": "custom_assets_section", "label": "Borrowed Assets", "fieldtype": "Section Break", "insert_after": "custom_assets_tab"},
		{"fieldname": "custom_borrowed_assets", "label": "Borrowed Assets", "fieldtype": "Table",
			"options": "Employee Borrowed Asset", "insert_after": "custom_assets_section"},
	]}, update=True)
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

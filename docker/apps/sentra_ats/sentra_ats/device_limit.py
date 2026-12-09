"""Maximum approved devices per employee, set from the Registered Device list.

The app's Server Script registers devices (first one approved, the rest wait for HR); this limits what HR can approve.
"""

import frappe
from frappe import _
from frappe.utils import cint

KEY = "hris_max_devices"
DEFAULT, HIGHEST = 1, 10
EDITORS = {"System Manager", "HR Manager"}


def limit():
	return cint(frappe.db.get_default(KEY)) or DEFAULT


def exceeds(approved_others, maximum, replacing):
	"""Replacing revokes the employee's other approved devices, so it never goes over."""
	return not replacing and approved_others >= maximum


def validate(doc, method=None):
	old = doc.get_doc_before_save()
	if doc.status != "Approved" or (old and old.status == "Approved"):
		return
	others = frappe.db.count("Registered Device", {"employee": doc.employee, "status": "Approved", "name": ["!=", doc.name or ""]})
	if exceeds(others, limit(), cint(doc.get("replace_previous"))):
		frappe.throw(
			_("This employee already has {0} approved device(s), the maximum is {1}. Tick Replace Previous Devices or reject an old device first.")
			.format(others, limit())
		)


@frappe.whitelist()
def get_limit():
	frappe.has_permission("Registered Device", "read", throw=True)
	return {"maximum": limit(), "can_edit": bool(EDITORS & set(frappe.get_roles()))}


@frappe.whitelist(methods=["POST"])
def set_limit(maximum: int):
	if not EDITORS & set(frappe.get_roles()):
		frappe.throw(_("You are not permitted to access this resource."), frappe.PermissionError)
	maximum = cint(maximum)
	if not 1 <= maximum <= HIGHEST:
		frappe.throw(_("The maximum must be between 1 and {0}.").format(HIGHEST))
	frappe.db.set_default(KEY, maximum)
	return maximum


SCRIPT = "Registered Device List"


def install_list_script():
	"""Registered Device is a custom doctype, and Frappe ignores the doctype_list_js hook for those, so the list script
	(the "Maximum Devices" button) is kept as a Client Script that follows the file."""
	import os

	if not frappe.db.exists("DocType", "Registered Device"):
		return
	with open(os.path.join(os.path.dirname(__file__), "public", "js", "registered_device_list.js")) as f:
		values = {"dt": "Registered Device", "view": "List", "enabled": 1, "script": f.read()}
	if frappe.db.exists("Client Script", SCRIPT):
		frappe.db.set_value("Client Script", SCRIPT, values)
	else:
		frappe.get_doc({"doctype": "Client Script", "name": SCRIPT, **values}).insert(ignore_permissions=True)
	frappe.clear_cache(doctype="Registered Device")

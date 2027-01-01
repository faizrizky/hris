# Server Script (type: DocType Event, doctype: Shift Request, event: After Submit)
# Notifikasi keputusan shift untuk pemohon.
target = frappe.db.get_value("Employee", doc.employee, "user_id")
if target:
    frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": target,
                    "subject": _("Your shift request was approved" if doc.status == "Approved" else "Your shift request was rejected", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")), "email_content": _("{0}, from {1}", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.shift_type)).replace("{1}", str(doc.from_date)),
                    "document_type": "Shift Request", "document_name": doc.name}).insert(ignore_permissions=True)

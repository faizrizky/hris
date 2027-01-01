# Server Script (type: DocType Event, doctype: Leave Encashment, event: After Submit)
# Notifikasi pencairan cuti disetujui.
target = frappe.db.get_value("Employee", doc.employee, "user_id")
if target:
    frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": target,
                    "subject": _("Your leave encashment was approved", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")), "email_content": str(doc.leave_type),
                    "document_type": "Leave Encashment", "document_name": doc.name}).insert(ignore_permissions=True)

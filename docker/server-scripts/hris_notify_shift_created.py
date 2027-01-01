# Server Script (type: DocType Event, doctype: Shift Request, event: After Insert)
# Notifikasi untuk approver saat shift diajukan.
if doc.approver and doc.approver != frappe.session.user:
    frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": doc.approver,
                    "subject": _("Shift request from {0} is waiting for your approval", frappe.db.get_value("User", doc.approver, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.employee_name)),
                    "email_content": _("{0}, from {1}", frappe.db.get_value("User", doc.approver, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.shift_type)).replace("{1}", str(doc.from_date)),
                    "document_type": "Shift Request", "document_name": doc.name}).insert(ignore_permissions=True)

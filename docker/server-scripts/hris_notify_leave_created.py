# Server Script (type: DocType Event, doctype: Leave Application, event: After Insert)
# Notifikasi (Notification Log, type Alert: tidak mengirim email) untuk leave approver.
approver = doc.leave_approver
if approver:
    subject = _("Leave request from {0} is waiting for your approval", frappe.db.get_value("User", approver, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.employee_name))
    if not frappe.db.exists(
        "Notification Log",
        {"for_user": approver, "document_type": "Leave Application", "document_name": doc.name, "subject": subject},
    ):
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "type": "Alert",
                "for_user": approver,
                "subject": subject,
                "email_content": str(doc.leave_type) + ": " + str(doc.from_date) + " to " + str(doc.to_date)
                    + (_(". Delegated to {0}", frappe.db.get_value("User", approver, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.custom_delegate_name or doc.custom_delegate)) if doc.get("custom_delegate") else ""),
                "document_type": "Leave Application",
                "document_name": doc.name,
            }
        ).insert(ignore_permissions=True)

# Karyawan pengganti (delegasi) juga diberi tahu.
if doc.get("custom_delegate"):
    pengganti = frappe.db.get_value("Employee", doc.custom_delegate, "user_id")
    if pengganti:
        frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": pengganti,
                        "subject": _("{0} delegated their work to you during leave", frappe.db.get_value("User", pengganti, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.employee_name)),
                        "email_content": str(doc.leave_type) + ": " + str(doc.from_date) + " to " + str(doc.to_date),
                        "document_type": "Leave Application", "document_name": doc.name}).insert(ignore_permissions=True)

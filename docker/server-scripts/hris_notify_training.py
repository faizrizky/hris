# Server Script (type: DocType Event, doctype: Training Event, event: After Submit)
# Notifikasi peserta pelatihan.
for row in doc.employees:
    target = frappe.db.get_value("Employee", row.employee, "user_id")
    if target:
        frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": target,
                        "subject": _("You are enrolled in training: {0}", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.event_name)),
                        "email_content": _("Starts: {0}", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.start_time)[:16]),
                        "document_type": "Training Event", "document_name": doc.name}).insert(ignore_permissions=True)

# Server Script (type: DocType Event, doctype: Employee Promotion, event: After Submit)
# Notifikasi promosi.
target = frappe.db.get_value("Employee", doc.employee, "user_id")
if target:
    frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": target,
                    "subject": _("Your promotion has been recorded", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")), "email_content": _("Effective date: {0}", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.promotion_date)),
                    "document_type": "Employee Promotion", "document_name": doc.name}).insert(ignore_permissions=True)

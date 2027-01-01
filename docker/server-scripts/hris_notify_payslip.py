# Server Script (type: DocType Event, doctype: Salary Slip, event: After Submit)
# Notifikasi untuk karyawan ketika slip gaji di-submit.
target = frappe.db.get_value("Employee", doc.employee, "user_id")
if target:
    start = frappe.utils.getdate(doc.start_date)
    # Not formatdate: it names the month in the sender's language.
    month = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")[start.month - 1]
    subject = _("Your {0} payslip is available", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", _(month, frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")) + " " + str(start.year))
    if not frappe.db.exists(
        "Notification Log",
        {"for_user": target, "document_type": "Salary Slip", "document_name": doc.name},
    ):
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "type": "Alert",
                "for_user": target,
                "subject": subject,
                "email_content": "Net pay: " + str(doc.net_pay),
                "document_type": "Salary Slip",
                "document_name": doc.name,
            }
        ).insert(ignore_permissions=True)

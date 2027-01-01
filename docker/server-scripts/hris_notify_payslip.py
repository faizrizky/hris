# Server Script (type: DocType Event, doctype: Salary Slip, event: After Submit)
# Notifikasi untuk karyawan ketika slip gaji di-submit.
target = frappe.db.get_value("Employee", doc.employee, "user_id")
if target:
    period = frappe.utils.formatdate(doc.start_date, "MMMM yyyy").split(" ")
    subject = _("Your {0} payslip is available", frappe.db.get_value("User", target, "language")).replace("{0}", _(period[0], frappe.db.get_value("User", target, "language")) + " " + period[1])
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

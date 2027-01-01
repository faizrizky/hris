# Server Script (type: API, method: hris_get_notifications, allow_guest: 0)
# Kotak masuk notifikasi pemanggil (Notification Log, for_user = session user), terbaru dulu, maks 50.
# category diturunkan dari document_type: Leave Application -> Approval, Salary Slip -> Payroll,
# Attendance Request -> Presensi. tone: ok | warn | info | bad. time = waktu server (Asia/Jakarta, tanpa offset).
# @include: _lib/notif_lib.py
cat_map = {"Leave Application": "Approval", "Salary Slip": "Payroll", "Attendance Request": "Presensi", "Travel Request": "Approval", "Overtime Request": "Approval", "WFH Schedule": "Approval", "Employee Document": "Pengumuman", "Employee Checkin": "Presensi", "Employee Performance Feedback": "Appraisal", "Appraisal": "Appraisal", "Shift Request": "Approval", "Leave Encashment": "Approval", "Employee Grievance": "Approval", "Task": "Tugas"}
is_hr = frappe.session.user == "Administrator" or len(
    frappe.get_all("Has Role", filters={"parent": frappe.session.user, "parenttype": "User",
                                        "role": ["in", ["HR User", "HR Manager", "System Manager"]]},
                   limit_page_length=1)
) > 0
rows = frappe.get_all(
    "Notification Log",
    filters={"for_user": frappe.session.user},
    fields=["name", "subject", "email_content", "creation", "read", "document_type", "document_name"],
    order_by="creation desc",
    limit_page_length=50,
)
result = []
for r in rows:
    subj = nt_teks(r.subject)
    low = subj.lower()
    tone = "info"
    if "approved" in low or "disetujui" in low:
        tone = "ok"
    elif "rejected" in low or "ditolak" in low:
        tone = "bad"
    elif "waiting" in low or "requested" in low or "needs review" in low or "menunggu" in low or "perlu ditinjau" in low or "mengajukan" in low:
        tone = "warn"
    if r.document_type == "HR Announcement":
        tone = "warn" if frappe.db.get_value("HR Announcement", r.document_name, "priority") == "Important" else "info"
    body = nt_teks(r.email_content)
    file_url = None
    file_name = None
    if r.document_type == "Employee Document" and r.document_name:
        # file terbaru yang terlampir, hanya bila pemanggil berhak membaca dokumennya
        doc_emp = frappe.db.get_value("Employee Document", r.document_name, "employee")
        can_read = is_hr or (doc_emp and frappe.db.get_value("Employee", doc_emp, "user_id") == frappe.session.user)
        if can_read:
            f = frappe.get_all("File", filters={"attached_to_doctype": "Employee Document",
                                                 "attached_to_name": r.document_name},
                               fields=["file_url", "file_name"], order_by="creation desc", limit_page_length=1)
            if f:
                file_url = f[0].file_url
                file_name = f[0].file_name
    doc_status = None
    if r.document_type == "Employee Document" and r.document_name:
        doc_status = frappe.db.get_value("Employee Document", r.document_name, "status")
    result.append(
        {
            "name": r.name,
            "subject": subj,
            "body": body,
            "category": cat_map.get(r.document_type, "Pengumuman"),
            "tone": tone,
            "time": str(r.creation)[:19].replace(" ", "T"),
            "read": 1 if r.read else 0,
            "document_type": r.document_type,
            "document_name": r.document_name,
            "document_status": doc_status,
            "file_url": file_url,
            "file_name": file_name,
        }
    )
frappe.response["message"] = result

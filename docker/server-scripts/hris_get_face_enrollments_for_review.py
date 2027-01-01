# Server Script (type: API, method: hris_get_face_enrollments_for_review, allow_guest: 0)
# HR: daftar pendaftaran wajah berstatus Pending beserta foto dan skor, untuk ditinjau di aplikasi.
# Keputusan lewat hris_decide_face_enrollment. Hasil:
# [{"name","employee","employee_name","created","score_profile","spoof_mean",
#   "selfie_url","profile_url","min_profile"}]
# @include: _lib/face_lib.py
user = frappe.session.user
if user != "Administrator" and not (user in fl_hr_users()):
    frappe.throw(_("Only HR can review face registrations"), frappe.PermissionError)
rows = frappe.get_all("Face Enrollment", filters={"status": "Pending"},
                      fields=["name", "employee", "employee_name", "creation", "score_profile",
                              "selfie", "custom_spoof_mean"],
                      order_by="creation asc", limit_page_length=100)
min_prof = fl_setting("min_profile", 36)
out = []
for r in rows:
    out.append({"name": r.name, "employee": r.employee, "employee_name": r.employee_name,
                "created": str(r.creation)[:19], "score_profile": r.score_profile,
                "spoof_mean": r.custom_spoof_mean,
                "selfie_url": r.selfie, "profile_url": frappe.db.get_value("Employee", r.employee, "image"),
                "min_profile": min_prof})
frappe.response["message"] = out

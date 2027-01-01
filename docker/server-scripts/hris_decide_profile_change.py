# Server Script (type: API, method: hris_decide_profile_change, allow_guest: 0)
# POST: name, decision (approve | reject), note (wajib bila reject). Hanya HR User / HR Manager, hanya status Pending,
# dan HR TIDAK boleh memutuskan request miliknya sendiri (403). approve -> nilai usulan diterapkan ke Employee pemohon.
user = frappe.session.user
is_hr = user == "Administrator" or len(
    frappe.get_all("Has Role", filters={"parent": user, "parenttype": "User",
                                        "role": ["in", ["HR User", "HR Manager"]]}, limit_page_length=1)
) > 0
if not is_hr:
    frappe.throw(_("Only HR can decide profile changes"), frappe.PermissionError)
# @include: _lib/face_lib.py
name = frappe.form_dict.get("name")
decision = frappe.form_dict.get("decision")
note = (frappe.form_dict.get("note") or "").strip()
if decision != "approve" and decision != "reject":
    frappe.throw(_("decision must be approve or reject"))
if not name or not frappe.db.exists("Profile Change Request", name):
    frappe.throw(_("Profile change request not found"))
req = frappe.get_doc("Profile Change Request", name)
if req.status != "Pending":
    frappe.throw(_("This request has already been decided"))
requester_user = frappe.db.get_value("Employee", req.employee, "user_id")
if requester_user == user and user != "Administrator":
    frappe.throw(_("You cannot decide your own request. Another HR member must do it."), frappe.PermissionError)
if decision == "reject" and not note:
    frappe.throw(_("A note is required when rejecting a request"))
if decision == "approve":
    prop = json.loads(req.proposed) if req.proposed else {}
    target_emp = req.employee
    p_fields = {}
    if "phone" in prop:
        p_fields["cell_number"] = prop["phone"] or None
    if "personal_email" in prop:
        p_fields["personal_email"] = prop["personal_email"] or None
    if "address" in prop:
        p_fields["current_address"] = prop["address"] or None
    if "marital_status" in prop:
        p_fields["marital_status"] = prop["marital_status"] or None
    ec_rows = prop.get("emergency_contacts")
    fam_rows = prop.get("family")
    # @include: _lib/profile_apply.py
    if prop.get("photo") and req.photo:
        # Foto profil baru berlaku. Bila tidak mirip lagi dengan wajah terdaftar, karyawan harus mendaftar ulang.
        frappe.db.set_value("Employee", target_emp, "image", req.photo)
        act = fl_active(target_emp)
        if act:
            upd = {"profile_embedding": req.photo_embedding}
            if req.photo_score_face is not None and req.photo_score_face < fl_setting("min_profile", 36):
                upd["needs_reenroll"] = 1
                upd["grace_until"] = frappe.utils.add_days(frappe.utils.nowdate(), int(fl_setting("reenroll_grace_days", 3)))
                fl_notify(requester_user, _("Please register your face again", frappe.db.get_value("User", requester_user, "language") or frappe.db.get_single_value("System Settings", "language")),
                          _("Your new profile photo looks different from your registered face. Register again before {0}.",
                            frappe.db.get_value("User", requester_user, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(upd["grace_until"])), "Face Enrollment", act.name)
            frappe.db.set_value("Face Enrollment", act.name, upd)
word = "approved" if decision == "approve" else "rejected"
frappe.db.set_value("Profile Change Request", name,
                    {"status": "Approved" if decision == "approve" else "Rejected", "hr_note": note or None,
                     "decided_by": user, "decided_on": frappe.utils.now_datetime()})
if requester_user:
    frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": requester_user,
                    "subject": _("Your profile change request was approved" if decision == "approve" else "Your profile change request was rejected", frappe.db.get_value("User", requester_user, "language") or frappe.db.get_single_value("System Settings", "language")),
                    "email_content": note or _("Your profile data has been updated.", frappe.db.get_value("User", requester_user, "language") or frappe.db.get_single_value("System Settings", "language")),
                    "document_type": "Profile Change Request", "document_name": name}).insert(ignore_permissions=True)
frappe.response["message"] = {"name": name, "status": "Approved" if decision == "approve" else "Rejected",
                              "hr_note": note or None, "decided_by": user}

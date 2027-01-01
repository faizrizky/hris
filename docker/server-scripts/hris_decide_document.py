# Server Script (type: API, method: hris_decide_document, allow_guest: 0)
# POST: name, decision (verify | reject | allow_change | deny_change), reason (wajib bila reject; opsional deny_change).
# Hanya HR User / HR Manager. verify hanya untuk dokumen yang punya file. allow_change / deny_change hanya untuk
# status "Change Requested": allow -> Pending (verified_by dikosongkan, file lama tetap), deny -> kembali Verified.
# @fitur: dokumen
user = frappe.session.user
is_hr = user == "Administrator" or len(
    frappe.get_all("Has Role", filters={"parent": user, "parenttype": "User",
                                        "role": ["in", ["HR User", "HR Manager"]]}, limit_page_length=1)
) > 0
if not is_hr:
    frappe.throw(_("Only HR can verify documents"), frappe.PermissionError)
name = frappe.form_dict.get("name")
decision = frappe.form_dict.get("decision")
reason = (frappe.form_dict.get("reason") or "").strip()
if decision not in ("verify", "reject", "allow_change", "deny_change"):
    frappe.throw(_("decision must be verify, reject, allow_change or deny_change"))
if not name or not frappe.db.exists("Employee Document", name):
    frappe.throw(_("Document not found"))
if decision == "reject" and not reason:
    frappe.throw(_("A reason is required when rejecting a document"))
has_file = frappe.db.count("File", {"attached_to_doctype": "Employee Document", "attached_to_name": name}) > 0
if decision == "verify" and not has_file:
    frappe.throw(_("Only documents with an uploaded file can be verified"))
doc = frappe.get_doc("Employee Document", name)
if decision == "allow_change" or decision == "deny_change":
    if doc.status != "Change Requested":
        frappe.throw(_("This document has no pending change request"))
    target = frappe.db.get_value("Employee", doc.employee, "user_id")
    if decision == "allow_change":
        doc.status = "Pending"
        doc.verified_by = None
        msg = _("Your change request for \"{0}\" was approved. You can upload a new file.", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.document_name))
        body = _("Upload a new file; HR will verify it again.", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language"))
    else:
        doc.status = "Verified"
        msg = _("Your change request for \"{0}\" was denied", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(doc.document_name))
        body = reason or _("No reason given", frappe.db.get_value("User", target, "language") or frappe.db.get_single_value("System Settings", "language"))
    doc.flags.ignore_permissions = True
    doc.save()
    if target:
        frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": target, "subject": msg,
                        "email_content": body, "document_type": "Employee Document",
                        "document_name": name}).insert(ignore_permissions=True)
    frappe.response["message"] = {"name": name, "status": doc.status, "verified_by": doc.verified_by,
                                  "rejection_reason": doc.rejection_reason}
else:
    doc.status = "Verified" if decision == "verify" else "Rejected"
    doc.verified_by = user
    doc.rejection_reason = reason if decision == "reject" else None
    doc.flags.ignore_permissions = True
    doc.save()
    frappe.response["message"] = {"name": name, "status": doc.status, "verified_by": user,
                                  "rejection_reason": doc.rejection_reason}

"""Bagian seed yang aman untuk data klien: field yang dibutuhkan skrip, menu desk, dan Server Script.
Dipakai seed.py (mode penuh dan mode --skrip). Semua fungsi idempoten dan mengandaikan frappe sudah tersambung."""
import os
import frappe


def log(msg):
    print("[seed]", msg)


GUEST_SCRIPTS = {"hris_get_app_update", "hris_get_langganan"}  # API tanpa login (dipanggil aplikasi sebelum masuk)
EVENT_SCRIPTS = {  # script berbasis event dokumen: nama_file -> (DocType, event)
    "hris_notify_leave_created": ("Leave Application", "After Insert"),
    "hris_notify_leave_decided": ("Leave Application", "After Save"),
    "hris_notify_payslip": ("Salary Slip", "After Submit"),
    "hris_notify_attendance_correction": ("Attendance Request", "After Submit"),
    "hris_notify_document_status": ("Employee Document", "After Save"),
    "hris_notify_device": ("Registered Device", "After Save"),
    "hris_link_attachment": ("File", "After Insert"),
    "hris_guard_document_upload": ("File", "Before Insert"),
    "hris_employee_tax_status": ("Employee", "Before Save"),
    "hris_leave_rules": ("Leave Application", "Before Save"),
    "hris_overtime_hours": ("Overtime Request", "Before Save"),
    "hris_shift_location_map": ("Shift Location", "Before Save"),
    "hris_salary_slip_pph21": ("Salary Slip", "Before Save"),
    "hris_announcement_publish": ("HR Announcement", "Before Save"),
    "hris_notify_announcement": ("HR Announcement", "After Save"),
    "hris_push_on_notification": ("Notification Log", "After Insert"),
    "hris_notify_shift_created": ("Shift Request", "After Insert"),
    "hris_notify_shift_decided": ("Shift Request", "After Submit"),
    "hris_notify_encashment_created": ("Leave Encashment", "After Insert"),
    "hris_notify_encashment_done": ("Leave Encashment", "After Submit"),
    "hris_notify_promotion": ("Employee Promotion", "After Submit"),
    "hris_notify_separation": ("Employee Separation", "After Submit"),
    "hris_notify_training": ("Training Event", "After Submit"),
    "hris_notify_exit_interview": ("Exit Interview", "After Save"),
    "hris_notify_grievance": ("Employee Grievance", "After Save"),
}


def skema():
    # Tutorial aplikasi hanya tampil sekali per perangkat terdaftar, juga setelah pasang ulang.
    if frappe.db.exists("DocType", "Registered Device") and not frappe.get_meta("Registered Device").has_field("tutorial_seen"):
        doc = frappe.get_doc("DocType", "Registered Device")
        doc.append("fields", dict(fieldname="tutorial_seen", label="Tutorial Seen", fieldtype="Check", read_only=1))
        doc.flags.ignore_permissions = True
        doc.save()
        frappe.db.commit()
        frappe.clear_cache(doctype="Registered Device")
        log("Registered Device: field tutorial_seen ditambahkan")
    # Pengumuman untuk satu cabang (site lama: DocType sudah ada tanpa pilihan ini).
    if frappe.db.exists("DocType", "HR Announcement") and not frappe.get_meta("HR Announcement").has_field("branch"):
        doc = frappe.get_doc("DocType", "HR Announcement")
        for field in doc.fields:
            if field.fieldname == "audience":
                field.options = "All Employees\nDepartment\nBranch"
        at = next(n for n, field in enumerate(doc.fields) if field.fieldname == "department") + 1
        doc.append("fields", dict(fieldname="branch", label="Branch", fieldtype="Link", options="Branch",
                                  depends_on="eval:doc.audience=='Branch'", mandatory_depends_on="eval:doc.audience=='Branch'"))
        doc.fields.insert(at, doc.fields.pop())
        for n, field in enumerate(doc.fields, 1):
            field.idx = n
        doc.flags.ignore_permissions = True
        doc.save()
        frappe.db.commit()
        frappe.clear_cache(doctype="HR Announcement")
        log("HR Announcement: audience Branch ditambahkan")


def menu():
    # Kode menu ada di app inti (sentra_ats.desk_menu) supaya berlaku di semua site lewat migrate.
    from sentra_ats.desk_menu import menu as pasang_menu
    pasang_menu()


def server_script(SS_DIR):
    def exists(dt, name):
        return frappe.db.exists(dt, name)

    def make(d):
        doc = frappe.get_doc(d)
        doc.insert(ignore_permissions=True)
        log(f"dibuat {doc.doctype}: {doc.name}")

    # 9. Server Script (satu file .py per script, nama file = nama method API) ----------

    if os.path.isdir(SS_DIR):
        for fname in sorted(os.listdir(SS_DIR)):
            if not fname.endswith(".py"):
                continue
            name = fname[:-3]
            code = open(os.path.join(SS_DIR, fname), encoding="utf-8").read()
            # "# @include: _lib/xxx.py" disisipkan apa adanya, dengan indentasi baris include (Server Script tidak bisa import)
            _out = []
            for _ln in code.split("\n"):
                if _ln.startswith("# @fitur: "):  # fitur berbayar: tolak bila tidak termasuk paket HRIS Subscription site ini
                    _out.extend(open(os.path.join(SS_DIR, "_lib/paket_lib.py"), encoding="utf-8").read().rstrip("\n").split("\n"))
                    _out += [f'if "{_ln[len("# @fitur: "):].strip()}" not in pk_info()["fitur"]:',
                             '    frappe.throw(' + ('"{}"' if name.startswith("hris_get_") else '_("{}")').format("This feature is not included in your subscription plan") + ', frappe.PermissionError)']
                elif _ln.strip().startswith("# @include: "):
                    _ind = _ln[:len(_ln) - len(_ln.lstrip())]
                    _snip = open(os.path.join(SS_DIR, _ln.strip()[len("# @include: "):].strip()), encoding="utf-8").read().rstrip("\n")
                    _out.extend([(_ind + _l if _l.strip() else _l) for _l in _snip.split("\n")])
                else:
                    _out.append(_ln)
            code = "\n".join(_out)
            vals = dict(script_type="API", api_method=name, allow_guest=1 if name in GUEST_SCRIPTS else 0, disabled=0, script=code)
            if name in EVENT_SCRIPTS:  # script berbasis event dokumen, bukan API
                vals = dict(script_type="DocType Event", reference_doctype=EVENT_SCRIPTS[name][0],
                            doctype_event=EVENT_SCRIPTS[name][1], disabled=0, script=code)
            if name == "hris_announcement_visibility":  # Permission Query
                vals = dict(script_type="Permission Query", reference_doctype="HR Announcement", disabled=0, script=code)
            if exists("Server Script", name):
                doc = frappe.get_doc("Server Script", name)
                if any(doc.get(k) != v for k, v in vals.items()):
                    doc.update(vals)
                    doc.save(ignore_permissions=True)
                    log(f"diperbarui Server Script: {name}")
            else:
                make(dict(doctype="Server Script", name=name, **vals))
        frappe.db.commit()
        frappe.clear_cache()

"""Akun uji kepala departemen Sentra General (Role Profile dari sentra_ats.heads). Idempoten, aman untuk data klien.
Pakai: ./seed/akun_head.sh <site>   (password dibaca dari .credentials.local)"""
import os

import frappe

AKUN = {  # email: (nama depan, Role Profile, variabel password)
    os.environ.get("FM_USER_EMAIL", "fm.test@example.com"): ("Fajar", "Head of Facility Management", "FM_USER_PASSWORD"),
    os.environ.get("PROC_USER_EMAIL", "procurement.test@example.com"): ("Putri", "Head of Procurement", "PROC_USER_PASSWORD"),
}

for email, (first, profile, pw_var) in AKUN.items():
    if not frappe.db.exists("Role Profile", profile):
        raise SystemExit(f"Role Profile {profile} belum ada: rilis sentra_ats dulu")
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
    else:
        if not os.environ.get(pw_var):
            raise SystemExit(f"{pw_var} kosong (cek .credentials.local)")
        user = frappe.get_doc(dict(doctype="User", email=email, first_name=first, enabled=1, send_welcome_email=0,
                                   user_type="System User", new_password=os.environ[pw_var]))
        user.flags.ignore_password_policy = True
    user.set("role_profiles", [{"role_profile": profile}])
    user.save(ignore_permissions=True)  # save() inserts a new document too
    print(f"{email}: {profile} -> {sorted(r.role for r in user.roles)}")
frappe.db.commit()

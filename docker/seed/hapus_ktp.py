"""Sekali jalan, per site, sesudah rilis yang menghapus KTP dari verifikasi wajah. Aman diulang.
Tanpa --hapus hanya melaporkan. Pendaftaran wajah, selfie, dan foto profil tidak disentuh.

Dari ~/hris-docker (seed/seed.py di server harus versi rilis ini):
  docker compose exec -T -w /home/frappe/frappe-bench/sites backend ../env/bin/python - <site> [--hapus] < seed/hapus_ktp.py
Teks dua Client Script dibaca dari seed.py, jadi salin dulu: docker compose cp seed/seed.py backend:/tmp/seed.py
"""
import ast
import sys

import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

site, hapus = sys.argv[1], "--hapus" in sys.argv
frappe.init(site=site)
frappe.connect()

docs = frappe.get_all("Employee Document", filters={"document_name": ("like", "%KTP%")}, fields=["name", "document_name", "file"])
files = set()
for d in docs:
    files.update(frappe.get_all("File", filters={"attached_to_doctype": "Employee Document", "attached_to_name": d.name}, pluck="name"))
    if d.file:
        files.update(frappe.get_all("File", filters={"file_url": d.file}, pluck="name"))
print(site, "| dokumen KTP:", [d.document_name for d in docs], "| berkas:", len(files))
print("berkas lain bernama KTP (tidak disentuh):",
      [f for f in frappe.get_all("File", filters={"file_name": ("like", "%ktp%")}, fields=["name", "attached_to_doctype"]) if f.name not in files])
if not hapus:
    sys.exit()

for d in docs:
    frappe.db.set_value("Face Enrollment", {"ktp_document": d.name}, "ktp_document", None, update_modified=False)
for f in files:
    frappe.delete_doc("File", f, ignore_permissions=True, force=True)
for d in docs:
    frappe.delete_doc("Employee Document", d.name, ignore_permissions=True, force=True)

# Site lama: field KTP disembunyikan (kolom dan datanya tetap), Client Script disamakan dengan seed.py.
for dt, fields in (("Face Settings", ["min_ktp"]), ("Face Enrollment", ["score_ktp", "score_profile_ktp", "ktp_document"]),
                   ("Profile Change Request", ["photo_score_ktp"])):
    frappe.clear_cache(doctype=dt)
    for field in fields:
        if frappe.get_meta(dt).has_field(field):
            for prop in ("hidden", "in_list_view"):
                make_property_setter(dt, field, prop, int(prop == "hidden"), "Check")
    frappe.clear_cache(doctype=dt)

teks = {n.targets[0].id: n.value.value for n in ast.walk(ast.parse(open("/tmp/seed.py").read()))
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("_FJS", "_PJS")}
for nama, kunci in (("Face Enrollment - review", "_FJS"), ("Profile Change Request - review", "_PJS")):
    if frappe.db.exists("Client Script", nama):
        frappe.db.set_value("Client Script", nama, "script", teks[kunci])
frappe.db.commit()
frappe.clear_cache()
print("selesai")

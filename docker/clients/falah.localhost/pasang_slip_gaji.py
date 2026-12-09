# Memasang Letter Head "Kop Surat PT Falah" dan Print Format "Slip Gaji - PT Falah" di site falah.localhost.
# Format memakai {{ letter_head }} (kop mengikuti pilihan Letter Head) dan _() (bahasa mengikuti pilihan bahasa cetak).
# Jalankan sekali setelah mengubah kop_surat.html atau slip_gaji.html:
#   docker compose cp clients/falah.localhost backend:/tmp/falah-klien
#   docker compose exec -T -w /home/frappe/frappe-bench/sites backend ../env/bin/python /tmp/falah-klien/pasang_slip_gaji.py
# Nama format wajib "Slip Gaji - <nama company>"; company lain tidak terpengaruh.
import frappe
frappe.init(site="falah.localhost"); frappe.connect(); frappe.set_user("Administrator")
COMPANY = "PT Falah"
read = lambda f: open("/tmp/falah-klien/" + f, encoding="utf-8").read()


def upsert(doctype, name, values):
    doc = frappe.get_doc(doctype, name) if frappe.db.exists(doctype, name) else frappe.new_doc(doctype)
    doc.update(values)
    if doc.is_new():
        doc.name = name
        doc.insert(ignore_permissions=True)
    else:
        doc.save(ignore_permissions=True)


letter_head = "Kop Surat " + COMPANY
values = dict(letter_head_name=letter_head, source="HTML", content=read("kop_surat.html"), is_default=1, disabled=0)
if frappe.get_meta("Letter Head").has_field("custom_company"):
    values["custom_company"] = COMPANY
upsert("Letter Head", letter_head, values)
frappe.db.set_value("Company", COMPANY, "default_letter_head", letter_head)

name = "Slip Gaji - " + COMPANY
upsert("Print Format", name, dict(doc_type="Salary Slip", print_format_type="Jinja", standard="No", custom_format=1,
                                  disabled=0, html=read("slip_gaji.html")))
frappe.db.commit(); print("terpasang:", letter_head, "dan", name)

# Memasang Print Format "Slip Gaji - PT Falah" di site falah.localhost (dipakai hris_print_pdf untuk company itu).
# Jalankan sekali setelah mengubah slip_gaji.html:
#   docker compose cp clients/falah.localhost backend:/tmp/falah-klien
#   docker compose exec -T -w /home/frappe/frappe-bench/sites backend ../env/bin/python /tmp/falah-klien/pasang_slip_gaji.py
# Nama format wajib "Slip Gaji - <nama company>"; company lain tidak terpengaruh.
import frappe
frappe.init(site="falah.localhost"); frappe.connect(); frappe.set_user("Administrator")
name = "Slip Gaji - PT Falah"
vals = dict(doc_type="Salary Slip", print_format_type="Jinja", standard="No", custom_format=1, disabled=0,
            html=open("/tmp/falah-klien/slip_gaji.html", encoding="utf-8").read())
is_new = not frappe.db.exists("Print Format", name)
doc = frappe.new_doc("Print Format") if is_new else frappe.get_doc("Print Format", name)
doc.update(vals)
if is_new:
    doc.name = name
    doc.insert(ignore_permissions=True)
else:
    doc.save(ignore_permissions=True)
frappe.db.commit(); print("terpasang:", name)

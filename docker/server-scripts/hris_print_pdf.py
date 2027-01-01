# Server Script (type: API, method: hris_print_pdf, allow_guest: 0)
# Unduh PDF dokumen memakai template cetak di ERPNext site ini: Print Format company ("Slip Gaji - <company>"), lalu
# bawaan DocType, lalu template standar. Kop surat = Default Letter Head company dokumen; tanpa itu PDF tanpa kop
# (kop default site bisa milik company lain). Izin baca Frappe tetap berlaku: karyawan hanya bisa mengunduh slipnya.
# Panggil: GET /api/method/hris_print_pdf?doctype=Salary%20Slip&name=<nama>
fd = frappe.form_dict
dt = fd.get("doctype")
name = fd.get("name")
if dt not in ("Salary Slip",):
    frappe.throw(_("This document type cannot be downloaded"))
# frappe.get_list menerapkan izin baca (termasuk User Permission karyawan); has_permission tidak tersedia di Server Script.
if not name or not frappe.get_list(dt, filters={"name": name, "docstatus": 1}, pluck="name", limit_page_length=1):
    frappe.throw(_("You are not permitted to download this document"), frappe.PermissionError)
company = frappe.db.get_value(dt, name, "company")
letterhead = frappe.db.get_value("Company", company, "default_letter_head") if company else None
# Template company: Print Format bernama "Slip Gaji - <company>"; kalau tidak ada, bawaan DocType, lalu template standar.
named = "Slip Gaji - " + (company or "")
standard = frappe.get_all("Print Format", filters={"doc_type": dt, "disabled": 0, "standard": "Yes"}, pluck="name",
                          order_by="name desc")  # "Salary Slip Detailed" dulu
fmt = named if frappe.db.exists("Print Format", {"name": named, "disabled": 0}) else \
    (frappe.get_meta(dt).default_print_format or (standard[0] if standard else "Standard"))
frappe.response["filename"] = name.replace("/", "-") + ".pdf"
# Chrome: wkhtmltopdf gagal "network error" lewat HTTP karena memuat aset dari host site yang tidak terjangkau di container.
frappe.response["filecontent"] = frappe.get_print(dt, name, fmt, as_pdf=True, letterhead=letterhead,
                                                  no_letterhead=0 if letterhead else 1, pdf_generator="chrome")
frappe.response["type"] = "pdf"

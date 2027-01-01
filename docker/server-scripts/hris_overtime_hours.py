# Server Script (type: DocType Event, Overtime Request, Before Save)
# Lembur yang diisi di desk: jam dihitung dari mulai dan selesai (sebelumnya tersimpan 0), dan batasnya sama dengan
# jalur aplikasi: maks 4 jam hari kerja, 8 jam hari libur (hanya saat dokumen baru, supaya data lama tetap bisa disimpan).
# @fitur: lembur
def minutes(t):
    parts = str(t).split(":")
    return int(parts[0]) * 60 + int(parts[1])

if doc.start_time and doc.end_time:
    start = minutes(doc.start_time)
    end = minutes(doc.end_time)
    if end <= start:
        frappe.throw(_("End time must be after the start time"))
    hours = round((end - start) / 60.0, 2)
    cap = 8 if doc.is_holiday else 4
    if doc.is_new() and hours > cap:
        frappe.throw(_("Overtime cannot exceed {0} hours on this day").replace("{0}", str(cap)))
    if not doc.hours or doc.is_new():
        doc.hours = hours

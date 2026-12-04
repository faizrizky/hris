"""Desk menu entries for the HRIS doctypes. Core: applied by after_migrate on every site (the control plane too, which
the seed skips); the seed calls it again after it has created those doctypes on a new site."""

import frappe

REQUIRED = (
    "Overtime Request", "Registered Device", "WFH Schedule", "App Update", "Profile Change Request", "Face Enrollment",
    "Face Check Attempt", "Face Settings", "HR Announcement", "Geofence Settings",
)


def log(msg):
    print("[menu]", msg)


def menu():
    if not all(frappe.db.exists("DocType", dt) for dt in REQUIRED):
        return  # new site before the seed has created them
    # Sidebar modul Leaves (v16): tautan ke Overtime Request dan Travel Request lewat lapisan
    # kustom situs (Custom Sidebar), cara resmi menambah item tanpa mengubah sidebar bawaan hrms.
    # Workspace "HR Requests" percobaan lama dihapus.
    for _dt in ("Workspace", "Workspace Sidebar"):
        if frappe.db.exists(_dt, "HR Requests"):
            frappe.delete_doc(_dt, "HR Requests", ignore_permissions=True, force=True)
            log(f"{_dt} HR Requests dihapus")
    if frappe.db.exists("Sidebar", "Leaves"):
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item
        for _dt, _ic in (("Overtime Request", "clock"), ("Travel Request", "briefcase")):
            add_site_sidebar_item("Leaves", dict(label=_dt, type="Link", link_type="DocType", link_to=_dt,
                                                 icon=_ic, collapsible=1))
        log("sidebar Leaves: tautan Overtime Request dan Travel Request")
        # Urutan: tepat di bawah Leave Application (secara bawaan item tambahan jatuh di paling bawah).
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import _save_customization, layer_arrangement
        _arr = layer_arrangement("Leaves", None)
        _mine = [r for r in _arr if r.get("link_to") in ("Overtime Request", "Travel Request")]
        _rest = [r for r in _arr if r not in _mine]
        _at = next((n for n, r in enumerate(_rest) if r.get("link_to") == "Leave Application"), 0) + 1
        _mine.sort(key=lambda r: ["Overtime Request", "Travel Request"].index(r["link_to"]))
        _save_customization("Leaves", _rest[:_at] + _mine + _rest[_at:], None)
        log("sidebar Leaves: diurutkan di bawah Leave Application")
    frappe.db.commit()
    frappe.clear_cache()

    if frappe.db.exists("Sidebar", "HR Setup"):
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item as _asd
        _asd("HR Setup", dict(label="Registered Device", type="Link", link_type="DocType", link_to="Registered Device",
                              icon="mobile", collapsible=1))
        frappe.db.commit()

    # Sidebar: "Offline Check-in Review" di bawah "Employee Checkin" (Shift and Attendance).
    if frappe.db.exists("Sidebar", "Shift & Attendance"):
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item, _save_customization, layer_arrangement
        add_site_sidebar_item("Shift and Attendance", dict(label="Offline Check-in Review", type="Link", link_type="DocType",
                                                            link_to="Employee Checkin", icon="clock", collapsible=1,
                                                            route_options='{"custom_review_status": "Needs Review"}'))
        add_site_sidebar_item("Shift and Attendance", dict(label="WFH Schedule", type="Link", link_type="DocType",
                                                            link_to="WFH Schedule", icon="calendar", collapsible=1))
        _arr = layer_arrangement("Shift and Attendance", None)
        _mine = [r for r in _arr if r.get("label") == "Offline Check-in Review"]
        _rest = [r for r in _arr if r not in _mine]
        _at = next((n for n, r in enumerate(_rest) if r.get("link_to") == "Employee Checkin" and r.get("label") == "Employee Checkin"), 0) + 1
        _wfh = [r for r in _rest if r.get("label") == "WFH Schedule"]
        _rest = [r for r in _rest if r not in _wfh]
        _at = next((n for n, r in enumerate(_rest) if r.get("link_to") == "Employee Checkin" and r.get("label") == "Employee Checkin"), 0) + 1
        _ar = next((n for n, r in enumerate(_rest) if r.get("link_to") == "Attendance Request"), None)
        _rest = _rest[:_at] + _mine + _rest[_at:]
        if _ar is not None:
            _ar = next((n for n, r in enumerate(_rest) if r.get("link_to") == "Attendance Request"), _ar)
            _rest = _rest[:_ar + 1] + _wfh + _rest[_ar + 1:]
        else:
            _rest = _rest + _wfh
        _save_customization("Shift and Attendance", _rest, None)
        frappe.db.commit()
        log("sidebar: Offline Check-in Review di bawah Employee Checkin, WFH Schedule di bawah Attendance Request")
        frappe.clear_cache()

    if frappe.db.exists("Sidebar", "HR Setup"):
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item as _asi
        _asi("HR Setup", dict(label="App Update", type="Link", link_type="DocType", link_to="App Update", icon="upload",
                              collapsible=1))
        frappe.db.commit()

    # Sidebar HR Setup: Profile Change Request, Face Enrollment, Face Settings. Sebelumnya Profile Change Request ada di Leaves
    # dan tautan wajah salah nama sidebar; yang salah tempat dibersihkan dari lapisan kustom Leaves / Shift and Attendance.
    if frappe.db.exists("Sidebar", "HR Setup"):
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import (
            add_site_sidebar_item, _save_customization, layer_arrangement)
        _salah = {"Leaves": ("Profile Change Request",),
                  "Shift and Attendance": ("Face Enrollment", "Face Settings", "HR Announcement")}
        for _mod, _dts in _salah.items():
            try:
                _arr = layer_arrangement(_mod, None)
            except Exception:
                continue
            _sisa = [r for r in _arr if r.get("link_to") not in _dts]
            if len(_sisa) != len(_arr):
                _save_customization(_mod, _sisa, None)
                log("sidebar " + _mod + ": " + ", ".join(_dts) + " dipindahkan ke HR Setup")
        for _dt, _ic in (("Profile Change Request", "user"),):
            add_site_sidebar_item("HR Setup", dict(label=_dt, type="Link", link_type="DocType", link_to=_dt, icon=_ic,
                                                    collapsible=1))
        frappe.db.commit()
        frappe.clear_cache()
        # Semua yang berhubungan dengan wajah dikelompokkan dalam satu bagian "Face Verification" (bisa dilipat, seperti
        # "Masters"): Face Enrollment, Face Check Attempt, Face Settings. Idempoten.
        _FACE = ("Face Enrollment", "Face Check Attempt", "Face Settings")
        _arr = layer_arrangement("HR Setup", None)
        _ada = any(r.get("label") == "Face Verification" and r.get("type") == "Section Break" for r in _arr)
        _anak = [r.get("link_to") for r in _arr if r.get("child") and r.get("link_to") in _FACE]
        if not _ada or sorted(_anak) != sorted(_FACE):
            _baru = [r for r in _arr if r.get("link_to") not in _FACE and not (
                r.get("label") == "Face Verification" and r.get("type") == "Section Break")]
            # added=1: baris milik lapisan situs ini (tanpa itu dianggap rujukan ke item dasar yang tidak ada, lalu dibuang).
            _grup = [dict(label="Face Verification", type="Section Break", icon="scan-face", collapsible=1, child=0,
                          indent=1, added=1)]
            for _dt in _FACE:
                _grup.append(dict(label=_dt, type="Link", link_type="DocType", link_to=_dt, collapsible=1, child=1,
                                  indent=0, added=1))
            _pos = next((i + 1 for i, r in enumerate(_baru) if r.get("link_to") == "Profile Change Request"), len(_baru))
            _save_customization("HR Setup", _baru[:_pos] + _grup + _baru[_pos:], None)
            frappe.db.commit()
            frappe.clear_cache()
            log("sidebar HR Setup: bagian Face Verification (Face Enrollment, Face Check Attempt, Face Settings)")

    # HR Setup: HR Announcement, lalu bagian "Geofence & Office Location" (Geofence Settings, Shift Location). Idempoten.
    if frappe.db.exists("Sidebar", "HR Setup"):
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import _save_customization, layer_arrangement
        _GEO = ("Geofence Settings", "Shift Location")
        _arr = layer_arrangement("HR Setup", None)
        _anak = [r.get("link_to") for r in _arr if r.get("child") and r.get("link_to") in _GEO]
        if sorted(_anak) != sorted(_GEO) or not any(r.get("link_to") == "HR Announcement" for r in _arr):
            _baru = [r for r in _arr if r.get("link_to") not in _GEO + ("HR Announcement",)
                     and r.get("label") != "Geofence & Office Location"]
            _grup = [dict(label="HR Announcement", type="Link", link_type="DocType", link_to="HR Announcement",
                          icon="bell", collapsible=1, child=0, indent=0, added=1),
                     dict(label="Geofence & Office Location", type="Section Break", icon="map-pin", collapsible=1,
                          child=0, indent=1, added=1)]
            for _dt in _GEO:
                _grup.append(dict(label=_dt, type="Link", link_type="DocType", link_to=_dt, collapsible=1, child=1,
                                  indent=0, added=1))
            _save_customization("HR Setup", _baru + _grup, None)
            frappe.db.commit()
            frappe.clear_cache()
            log("sidebar HR Setup: HR Announcement dan bagian Geofence & Office Location")
    frappe.db.commit()
    frappe.clear_cache()

    # E2E 3.2, 7.2, 8.2: documents, transfers and exit interviews reachable from the menu.
    from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item
    for sidebar, dt, icon in (("HR Setup", "Employee Document", "file"), ("Tenure", "Employee Transfer", "repeat"),
                              ("Tenure", "Exit Interview", "message-square")):
        if frappe.db.exists("Sidebar", sidebar) and frappe.db.exists("DocType", dt):
            add_site_sidebar_item(sidebar, dict(label=dt, type="Link", link_type="DocType", link_to=dt, icon=icon, collapsible=1))
    frappe.db.commit()
    frappe.clear_cache()

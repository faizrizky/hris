# Server Script (type: API, method: hris_checkin, allow_guest: 0)
# Clock in/out dengan waktu ditentukan SERVER. POST: log_type = IN | OUT.
# Zona waktu = custom_timezone Travel Request approved yang mencakup hari ini; selain itu zona sistem.
# time disimpan sebagai jam dinding lokal zona itu (naive), zona yang dipakai disimpan di custom_timezone.
# Parameter OPSIONAL untuk check-in offline (tanpa parameter ini perilaku sama persis seperti sebelumnya):
#   offline (0/1), captured_ms (epoch UTC ms jam terpercaya saat ditekan), device_ms (epoch ms jam dinding HP),
#   trusted (0/1), anchor_age_s (detik sejak kontak server terakhir), client_id (unik per item antrean, idempotent).
# Aturan "bersih" (semua harus terpenuhi, nilai batas dari "Attendance Offline Settings"): offline=1, trusted=1,
#   captured_ms > 0 dan tidak > sekarang + future_tolerance_seconds, umur <= max_age_hours,
#   |device_ms - captured_ms| <= skew_tolerance_seconds, anchor_age <= max_anchor_age_hours,
#   jumlah check-in offline bulan ini < max_per_month, urutan tidak mundur. Bersih -> time = captured_ms (zona kerja).
#   Selain itu -> time = jam server saat diterima, review_status "Needs Review", alasan di flags.
# Parameter OPSIONAL geofence/GPS: lat, lng, accuracy_m, gps_ms (epoch ms cap waktu fix GPS), mocked (0/1).
#   Jarak dihitung ke "Shift Location" (hrms) terdekat (pendekatan bidang datar, cukup untuk jarak ratusan meter).
#   Mode di "Geofence Settings": Off (hanya simpan), Flag (diterima, review "Needs Review"), Block (default: Clock IN
#   online yang melanggar ditolak 417; Clock OUT tidak pernah ditolak dan tidak dicek area; offline hanya ditandai).
#   Bersih bila jarak <= radius + min(akurasi, 50 m), akurasi <= max_accuracy_m, selisih waktu GPS <= toleransi,
#   dan tidak mocked. Dinas luar aktif membebaskan syarat radius (jarak tetap disimpan).
# Hasil: {"name","log_type","time","timezone","timezone_label","offline","review_status","flags":[...]}
fd = frappe.form_dict
log_type = (fd.get("log_type") or "").upper()
if log_type != "IN" and log_type != "OUT":
    frappe.throw(_("log_type must be IN or OUT"))
me = frappe.get_all("Employee", filters={"user_id": frappe.session.user, "status": "Active"},
                    fields=["name", "employee_name", "reports_to"], limit_page_length=1)
if not me:
    frappe.throw(_("This account is not linked to an active employee"))
client_id = str(fd.get("client_id") or "").strip()
done = False
if client_id:
    prev = frappe.get_all("Employee Checkin", filters={"custom_client_id": client_id, "employee": me[0].name},
                          fields=["name", "log_type", "time", "custom_timezone", "custom_offline",
                                  "custom_review_status", "custom_flags"], limit_page_length=1)
    if prev:
        tzp = prev[0].custom_timezone or "Asia/Jakarta"
        fl = [x for x in (prev[0].custom_flags or "").split("; ") if x]
        frappe.response["message"] = {"name": prev[0].name, "log_type": prev[0].log_type,
                                      "time": str(prev[0].time)[:19], "timezone": tzp, "timezone_label": None,
                                      "offline": 1 if prev[0].custom_offline else 0,
                                      "review_status": prev[0].custom_review_status or "None", "flags": fl,
                                      "duplicate": 1}
        done = True
if not done:
    tz = frappe.utils.get_system_timezone()
    sys_today = frappe.utils.nowdate()
    trips = frappe.get_all("Travel Request", filters={"employee": me[0].name, "docstatus": 1, "custom_rejected": 0,
                                                       "custom_from_date": ["<=", sys_today],
                                                       "custom_to_date": [">=", sys_today]},
                           fields=["custom_timezone"], order_by="custom_from_date desc", limit_page_length=1)
    if trips and trips[0].custom_timezone:
        tz = trips[0].custom_timezone
    aware = str(frappe.utils.get_datetime_in_timezone(tz))
    local_now = aware[:19]
    offset = aware[-6:]
    osec = (1 if offset[0] == "+" else -1) * (int(offset[1:3]) * 3600 + int(offset[4:6]) * 60)
    tz_names = {"Asia/Jakarta": "WIB", "Asia/Makassar": "WITA", "Asia/Jayapura": "WIT"}
    tz_label = tz_names.get(tz)
    if not tz_label:
        tz_label = "GMT" + offset[0] + str(int(offset[1:3]))
        if offset[4:6] != "00":
            tz_label = tz_label + ":" + offset[4:6]

    epoch0 = "1970-01-01 00:00:00"
    now_s = frappe.utils.time_diff_in_seconds(str(frappe.utils.get_datetime_in_timezone("UTC"))[:19], epoch0)
    cap_ms = 0.0
    offline = str(fd.get("offline") or "0") == "1"
    flags = []
    time_value = local_now
    claimed = None
    skew = 0
    age = 0
    if offline:
        def setting(field, default):
            v = frappe.db.get_single_value("Attendance Offline Settings", field)
            return v if v else default
        max_age_h = setting("max_age_hours", 24)
        skew_tol = setting("skew_tolerance_seconds", 300)
        max_month = setting("max_per_month", 5)
        future_tol = setting("future_tolerance_seconds", 120)
        max_anchor_h = setting("max_anchor_age_hours", 72)
        cap_ms = frappe.utils.flt(fd.get("captured_ms"))
        dev_ms = frappe.utils.flt(fd.get("device_ms"))
        trusted = str(fd.get("trusted") or "0") == "1"
        anchor_age = frappe.utils.flt(fd.get("anchor_age_s"))
        cap_s = cap_ms / 1000.0
        dev_s = dev_ms / 1000.0
        if not trusted or cap_ms <= 0:
            flags.append("time unverified")
        else:
            age = now_s - cap_s
            if cap_s > now_s + future_tol:
                flags.append("claimed time in the future")
            if age > max_age_h * 3600:
                flags.append("queue older than " + str(int(max_age_h)) + "h")
            if dev_ms > 0:
                skew = abs(dev_s - cap_s)
                if skew > skew_tol:
                    flags.append("clock changed (skew " + str(int(skew)) + "s)")
            else:
                flags.append("device time missing")
            if anchor_age > max_anchor_h * 3600:
                flags.append("last server contact too old")
        month_start = local_now[:8] + "01 00:00:00"
        if frappe.db.count("Employee Checkin", {"employee": me[0].name, "custom_offline": 1,
                                                 "time": [">=", month_start]}) >= max_month:
            flags.append("monthly offline quota exceeded")
        # waktu klaim (dalam zona kerja) hanya bila masuk akal: dari 7 hari lalu s.d. sekarang + toleransi
        for cand in (cap_s if (trusted and cap_ms > 0) else 0, dev_s):
            if claimed is None and cand > 0 and cand <= now_s + future_tol and cand >= now_s - 7 * 86400:
                claimed = str(frappe.utils.add_to_date(frappe.utils.get_datetime(epoch0), seconds=cand + osec))[:19]
        if not flags:
            time_value = claimed
            last = frappe.get_all("Employee Checkin", filters={"employee": me[0].name}, fields=["time"],
                                  order_by="time desc", limit_page_length=1)
            if last and str(last[0].time)[:19] > time_value:
                frappe.throw(_("Offline check-in is earlier than your last recorded check-in"))
        else:
            time_value = local_now
            # beberapa item antrean mencurigakan dapat tiba dalam detik yang sama: geser 1 detik agar tidak bentrok
            for i in range(60):
                if not frappe.db.exists("Employee Checkin", {"employee": me[0].name, "time": time_value}):
                    break
                time_value = str(frappe.utils.add_to_date(frappe.utils.get_datetime(time_value), seconds=1))[:19]
    # @include: _lib/device_lib.py
    dev_flags = []
    dev_id = str(fd.get("device_id") or "").strip()[:140]
    dev_status = dv_resolve(me[0].name, me[0].employee_name, dev_id, fd.get("device_name"), fd.get("platform"))
    if dev_status != "Approved":
        has_approved = frappe.db.exists("Registered Device", {"employee": me[0].name, "status": "Approved"})
        if dev_status == "Unknown" and not has_approved:
            pass  # belum ada perangkat terdaftar sama sekali: aplikasi lama masih diizinkan
        elif log_type == "IN" and not offline:
            frappe.db.commit()  # simpan perangkat Pending yang baru terdaftar sebelum menolak
            frappe.throw(_("Clock In blocked: this device is {0}. Ask HR to approve it.").replace("{0}", _("not recognised" if dev_status == "Unknown" else "awaiting HR approval" if dev_status == "Pending" else "not allowed")))
        else:
            dev_flags.append("device not approved (" + dev_status.lower() + ")")
    # ---- Geofence dan validasi GPS (tidak mengubah penentuan jam di atas) ----
    # Aturan: geofence hanya untuk Clock IN (Clock OUT bebas di mana saja). Clock IN online di luar area,
    # tanpa lokasi (bila wajib), akurasi buruk, atau lokasi palsu DITOLAK pada mode Block. Check-in offline
    # tidak bisa ditolak (sudah terjadi): diterima dan ditandai. Dinas luar aktif dan jadwal WFH hari itu
    # membebaskan syarat area dan lokasi.
    def gsetting(field, default):
        v = frappe.db.get_single_value("Geofence Settings", field)
        return v if v else default
    mode = frappe.db.get_single_value("Geofence Settings", "geofence_mode") or "Flag"
    def lokasi_kerja(emp, tgl):
        # Lokasi dari Shift Assignment aktif; bila tidak ada yang berlokasi, semua Shift Location.
        nama = frappe.get_all("Shift Assignment",
                              filters={"employee": emp, "docstatus": 1, "status": "Active",
                                       "shift_location": ["is", "set"], "start_date": ["<=", tgl]},
                              or_filters=[["end_date", ">=", tgl], ["end_date", "is", "not set"]],
                              pluck="shift_location", limit_page_length=20)
        flt = {"name": ["in", nama]} if nama else {}
        return frappe.get_all("Shift Location", filters=flt,
                              fields=["name", "location_name", "latitude", "longitude", "checkin_radius"],
                              limit_page_length=100)
    wfh_fields = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    wd = frappe.utils.get_datetime(local_now).weekday()
    wfh_today = False
    for w in frappe.get_all("WFH Schedule", filters={"employee": me[0].name, "enabled": 1, "status": "Approved",
                                                     "from_date": ["<=", local_now[:10]],
                                                     "to_date": [">=", local_now[:10]]},
                            fields=wfh_fields, limit_page_length=20):
        # Tanpa hari yang dicentang = berlaku di semua tanggal dalam rentang (mis. pengajuan 1 hari saja).
        if w.get(wfh_fields[wd]) or not any([w.get(f) for f in wfh_fields]):
            wfh_today = True
    exempt = bool(trips) or wfh_today
    geo_flags = []
    geo_status = "No Location"
    dist = 0
    work_loc = None
    gps_acc = frappe.utils.flt(fd.get("accuracy_m"))
    gps_skew = 0
    mocked = str(fd.get("mocked") or "0") == "1"
    lat = 0
    lng = 0
    has_loc = fd.get("lat") not in (None, "") and fd.get("lng") not in (None, "")
    if has_loc:
        lat = frappe.utils.flt(fd.get("lat"))
        lng = frappe.utils.flt(fd.get("lng"))
        best_d = None
        best_wl = None
        for wl in lokasi_kerja(me[0].name, local_now[:10]):
            r = wl.latitude * 0.017453292519943295
            cosr = 1 - r * r / 2 + r * r * r * r / 24 - r * r * r * r * r * r / 720
            dx = (lng - wl.longitude) * 111320.0 * cosr
            dy = (lat - wl.latitude) * 110574.0
            d = (dx * dx + dy * dy) ** 0.5
            if best_d is None or d < best_d:
                best_d = d
                best_wl = wl
        if best_wl is not None:
            dist = int(best_d)
            work_loc = best_wl.location_name
            tol = 0
            if gps_acc > 0:
                tol = gps_acc if gps_acc < 50 else 50
            if best_d <= (best_wl.checkin_radius or 100) + tol:
                geo_status = "Inside"
            else:
                geo_status = "Outside"
                if wfh_today:
                    geo_status = "WFH"
                if log_type == "IN" and not exempt:
                    geo_flags.append(_("outside geofence ({0} m from {1})").replace("{0}", str(dist)).replace("{1}", str(work_loc)))
        if gps_acc > gsetting("max_accuracy_m", 100):
            geo_flags.append(_("GPS accuracy too low ({0} m)").replace("{0}", str(int(gps_acc))))
        gps_ms = frappe.utils.flt(fd.get("gps_ms"))
        if gps_ms > 0:
            ref_s = now_s
            if offline and cap_ms > 0:
                ref_s = cap_ms / 1000.0
            gps_skew = abs(gps_ms / 1000.0 - ref_s)
            if gps_skew > gsetting("gps_skew_tolerance_seconds", 300):
                geo_flags.append(_("GPS time differs from device time ({0}s)").replace("{0}", str(int(gps_skew))))
        if mocked and frappe.db.get_single_value("Geofence Settings", "block_mock_location") != 0:
            geo_flags.append(_("location is mocked"))
    elif wfh_today:
        geo_status = "WFH"
    elif log_type == "IN" and not exempt and frappe.db.get_single_value("Geofence Settings", "require_location"):
        geo_flags.append(_("no location provided"))
    if mode == "Off":
        geo_flags = []
    if geo_flags and mode == "Block" and log_type == "IN" and not offline:
        frappe.throw(_("Clock In blocked: {0}").replace("{0}", "; ".join(geo_flags)))
    # @include: _lib/face_lib.py
    face_flags = []
    face_act = fl_active(me[0].name)
    face_raw = fd.get("face_vec")
    if face_act:
        if face_act.needs_reenroll and face_act.grace_until and not offline \
                and frappe.utils.getdate(frappe.utils.nowdate()) > frappe.utils.getdate(face_act.grace_until):
            frappe.throw(_("Face re-registration is required before you can clock in or out"))
        fv = fl_parse(face_raw)
        if not fv:
            face_flags.append("face not verified")
        else:
            fpct = fl_pct(fl_centroid([fl_parse(x) for x in json.loads(face_act.face_embeddings)]), fv)
            if fpct is None or fpct < fl_setting("min_checkin", 36):
                face_flags.append("face mismatch (" + str(fpct) + "%)")
    elif log_type == "IN" and not offline and fl_setting("require_enrollment", 0):
        frappe.throw(_("Register your face first (Profile > Face registration)"))
    spoof_flags = []
    spoof_m = fd.get("spoof_mean")
    if spoof_m not in (None, "") and frappe.utils.flt(spoof_m) < 0.5:
        spoof_flags.append("anti-spoofing score low (" + str(frappe.utils.flt(spoof_m)) + "): possible photo/screen")
    all_flags = flags + geo_flags + face_flags + dev_flags + spoof_flags
    if offline and not flags and not claimed:
        claimed = time_value
    review = "Needs Review" if all_flags else "None"
    # Anti-spoofing: skor model di HP (rata-rata dan skor per frame) dicatat. HP menolak lebih dulu bila median skor
    # rendah; skor rata-rata < 0.5 yang tetap sampai ke server menandai absen "Perlu Ditinjau" (tidak memblokir).
    spoof_mean = fd.get("spoof_mean")
    spoof_mean = frappe.utils.flt(spoof_mean) if spoof_mean not in (None, "") else None
    spoof_scores = str(fd.get("spoof_scores") or "")[:600] or None
    doc = frappe.get_doc({"doctype": "Employee Checkin", "employee": me[0].name, "log_type": log_type,
                          "time": time_value, "device_id": dev_id or "hris-mobile", "custom_timezone": tz,
                          "custom_offline": 1 if offline else 0, "custom_clock_skew_seconds": int(skew),
                          "custom_queue_age_seconds": int(age) if offline else 0, "custom_claimed_time": claimed,
                          "custom_review_status": review, "custom_flags": "; ".join(all_flags),
                          "latitude": lat if has_loc else None, "longitude": lng if has_loc else None,
                          "custom_distance_m": dist, "custom_gps_accuracy_m": gps_acc,
                          "custom_gps_skew_seconds": int(gps_skew), "custom_mocked": 1 if mocked else 0,
                          "custom_geo_status": geo_status, "custom_work_location": work_loc,
                          "custom_client_id": client_id or None,
                          "custom_spoof_mean": spoof_mean, "custom_spoof_scores": spoof_scores})
    doc.insert(ignore_permissions=True)
    if all_flags:
        recipients = []
        if me[0].reports_to:
            boss = frappe.db.get_value("Employee", me[0].reports_to, "user_id")
            if boss:
                recipients.append(boss)
        for u in frappe.get_all("Has Role", filters={"role": ["in", ["HR Manager", "HR User"]], "parenttype": "User"},
                                pluck="parent", limit_page_length=100):
            if u != "Administrator" and u not in recipients:
                recipients.append(u)
        for u in recipients:
            if u != frappe.session.user:
                frappe.get_doc({"doctype": "Notification Log", "type": "Alert", "for_user": u,
                                "subject": _("Offline check-in needs review: {0}" if offline else "Check-in needs review: {0}", frappe.db.get_value("User", u, "language") or frappe.db.get_single_value("System Settings", "language")).replace("{0}", str(me[0].employee_name)),
                                "email_content": "; ".join(all_flags), "document_type": "Employee Checkin",
                                "document_name": doc.name}).insert(ignore_permissions=True)
    frappe.response["message"] = {"name": doc.name, "log_type": log_type, "time": time_value, "timezone": tz,
                                  "timezone_label": tz_label, "offline": 1 if offline else 0,
                                  "review_status": review, "flags": all_flags,
                                  "geo_status": geo_status, "distance_m": dist}

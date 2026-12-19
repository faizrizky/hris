"""Satu alur demo lengkap (lamaran -> diterima -> bekerja -> resign) yang mengisi setiap menu Sigi HR dan Sigi ATS.

HANYA untuk site demo: menulis data contoh. Idempoten (yang sudah ada dilewati). Dijalankan di server, dari ~/hris-docker:

    docker compose exec -T -w /home/frappe/frappe-bench/sites backend ../env/bin/python - demo.localhost < seed/alur_demo.py
"""

import sys

import frappe

SITE = sys.argv[1] if len(sys.argv) > 1 else ""
if not SITE.startswith("demo."):
    raise SystemExit("Hanya untuk site demo, mis. demo.localhost")
frappe.init(site=SITE, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
frappe.flags.mute_emails = True

C = frappe.db.get_default("company")
CO = frappe.get_doc("Company", C)
CUR, ABBR = CO.default_currency, CO.abbr
FAILED, MADE = [], []


def make(dt, key, values, submit=False, lax=False):
    """Buat sekali; `key` mengenali data yang sudah ada. `lax` melewati validasi untuk data contoh (hasil mesin)."""
    if not frappe.db.exists("DocType", dt):
        return None
    found = frappe.db.get_value(dt, key)
    if found:
        return found
    frappe.db.savepoint("alur")
    try:
        doc = frappe.get_doc({"doctype": dt, **values})
        doc.flags.ignore_permissions = True
        doc.flags.ignore_validate = lax
        doc.insert(set_name=values.get("__newname"), ignore_permissions=True, ignore_mandatory=lax, ignore_links=lax)
        if submit and doc.meta.is_submittable:
            doc.reload()  # time fields come back as typed values; submitting the typed strings looks like a change
            doc.flags.ignore_permissions, doc.flags.ignore_validate = True, lax
            doc.submit()
        MADE.append(dt)
        return doc.name
    except Exception as e:
        frappe.db.rollback(save_point="alur")
        frappe.local.message_log = []
        FAILED.append(f"{dt}: {type(e).__name__}: {str(e)[:220]}")
        return None


def first(dt, filters=None):
    return frappe.db.get_value(dt, filters or {}, "name")


def account(label, root, account_type=None):
    """Akun buku besar untuk klaim, uang muka, dan gaji."""
    name = f"{label} - {ABBR}"
    if not frappe.db.exists("Account", name):
        parent = first("Account", {"company": C, "root_type": root, "is_group": 1})
        make("Account", name, {"account_name": label, "company": C, "parent_account": parent,
                               "account_type": account_type, "account_currency": CUR})
    return name


hr_user = next(u for u in frappe.get_all("Has Role", {"role": "HR Manager", "parenttype": "User"}, pluck="parent")
               if u != "Administrator" and frappe.db.exists("Employee", {"user_id": u, "status": "Active"}))
HR = frappe.db.get_value("Employee", {"user_id": hr_user}, "name")
DEPT = first("Department", {"company": C, "is_group": 0})
DESIG = first("Designation", "Software Developer") or first("Designation")
COST = CO.cost_center
PAYABLE = account("Utang Gaji", "Liability", "Payable")
ADVANCE = account("Uang Muka Karyawan", "Asset", "Receivable")
CLAIMS = account("Utang Klaim Karyawan", "Liability", "Payable")
EXPENSE = account("Beban Perjalanan", "Expense", "Expense Account")
CASH = first("Account", {"company": C, "account_type": "Cash", "is_group": 0}) or account("Kas Kecil", "Asset", "Cash")
for field, value in (("default_payroll_payable_account", PAYABLE), ("default_employee_advance_account", ADVANCE),
                     ("default_expense_claim_payable_account", CLAIMS)):
    if CO.meta.has_field(field) and not CO.get(field):
        frappe.db.set_value("Company", C, field, value)

if CO.meta.has_field("default_holiday_list") and not CO.default_holiday_list:
    frappe.db.set_value("Company", C, "default_holiday_list", first("Holiday List"))

# ---- Master -------------------------------------------------------------------------------------------------------
make("Branch", "Jakarta", {"branch": "Jakarta"})
make("Employee Grade", "Staf", {"__newname": "Staf"})
make("Employment Type", "Full-time", {"employee_type_name": "Full-time"})
make("Skill", "Python", {"skill_name": "Python"})
SKILL = first("Skill")
ITYPE = first("Interview Type") or make("Interview Type", "Teknis", {"__newname": "Teknis", "expected_skill_set": [{"skill": first("Skill")}]})
make("Offer Term", "Gaji Pokok", {"offer_term": "Gaji Pokok"})
make("Job Offer Term Template", "Standar Staf", {"title": "Standar Staf", "offer_terms": [{"offer_term": "Gaji Pokok", "value": "Rp9.000.000 per bulan"}]})
letter_terms = [{"title": "Masa Percobaan", "description": "Masa percobaan selama tiga bulan."}]
ALT = make("Appointment Letter Template", {"template_name": "Surat Pengangkatan Staf"},
           {"template_name": "Surat Pengangkatan Staf", "introduction": "Dengan hormat, kami mengangkat Saudara sebagai karyawan.", "terms": letter_terms})
make("Job Opening Template", {"template_title": "Pengembang Perangkat Lunak"},
     {"template_title": "Pengembang Perangkat Lunak", "designation": DESIG, "department": DEPT, "description": "Membangun dan merawat aplikasi internal."})

# ---- Rekrutmen ----------------------------------------------------------------------------------------------------
make("Staffing Plan", {"company": C, "from_date": "2026-06-01"}, {
    "__newname": "Rencana Tenaga Kerja Semester 2 2026", "company": C, "department": DEPT, "from_date": "2026-06-01", "to_date": "2026-12-31",
    "staffing_details": [{"designation": DESIG, "vacancies": 1, "number_of_positions": 2, "estimated_cost_per_position": 9000000}]}, submit=True)
REQ = make("Job Requisition", {"designation": DESIG, "posting_date": "2026-06-01"}, {
    "designation": DESIG, "department": DEPT, "company": C, "no_of_positions": 1, "expected_compensation": 9000000, "status": "Open & Approved",
    "requested_by": HR, "posting_date": "2026-06-01", "description": "Kebutuhan satu pengembang untuk tim produk."}, lax=True)
OPENING = make("Job Opening", {"job_title": "Pengembang Aplikasi"}, {
    "job_title": "Pengembang Aplikasi", "designation": DESIG, "company": C, "department": DEPT, "status": "Open", "publish": 0,
    "job_requisition": REQ, "employment_type": "Full-time", "description": "Lowongan pengembang aplikasi internal.",
    "posted_on": "2026-06-02 09:00:00"}, lax=True)
EMAIL = "dimas.saputra@example.com"
APP = make("Job Applicant", {"email_id": EMAIL}, {
    "applicant_name": "Dimas Saputra", "email_id": EMAIL, "phone_number": "081200000001", "job_title": OPENING, "designation": DESIG,
    "status": "Accepted", "source": "Website", "cover_letter": "Saya berminat mengisi posisi pengembang aplikasi."}, lax=True)
make("Employee Referral", {"email": "nadia.putri@example.com"}, {
    "first_name": "Nadia", "last_name": "Putri", "date": "2026-06-03", "status": "Pending", "for_designation": DESIG,
    "email": "nadia.putri@example.com", "referrer": HR, "qualification_reason": "Pernah bekerja bersama."}, lax=True)
make("Resume Screening", {"job_applicant": APP}, {
    "naming_series": "RS-.YYYY.-.#####", "job_applicant": APP, "template": first("Resume Screening Template"), "status": "Done",
    "overall_score": 82}, lax=True)
BGC = make("Background Check", {"job_applicant": APP}, {
    "naming_series": "BGC-.YYYY.-.#####", "job_applicant": APP, "full_name": "Dimas Saputra", "status": "Done"}, lax=True)
make("Background Check Finding", {"background_check": BGC}, {"background_check": BGC, "finding_type": "Article",
     "title": "Pemberitaan lomba pemrograman", "summary": "Temuan netral: peserta lomba pemrograman."}, lax=True)
make("Background Check Crawler Account", {"account_label": "Akun Demo (tidak aktif)"}, {
    "platform": first("Background Check Platform"), "account_label": "Akun Demo (tidak aktif)", "enabled": 0}, lax=True)
INTERVIEW = make("Interview", {"job_applicant": APP}, {
    "interview_type": ITYPE, "job_applicant": APP, "scheduled_on": "2026-06-12", "from_time": "09:00:00", "to_time": "10:00:00",
    "status": "Cleared", "interview_details": [{"interviewer": hr_user}]}, submit=True, lax=True)
make("Interview Feedback", {"interview": INTERVIEW}, {
    "interview": INTERVIEW, "interviewer": hr_user, "job_applicant": APP, "result": "Cleared", "feedback": "Kemampuan teknis baik.",
    "skill_assessment": [{"skill": SKILL, "rating": 0.8}]}, submit=True, lax=True)
OFFER = make("Job Offer", {"job_applicant": APP}, {
    "job_applicant": APP, "applicant_name": "Dimas Saputra", "applicant_email": EMAIL, "status": "Accepted", "offer_date": "2026-06-18",
    "designation": DESIG, "company": C, "job_offer_term_template": "Standar Staf",
    "offer_terms": [{"offer_term": "Gaji Pokok", "value": "Rp9.000.000 per bulan"}]}, submit=True)
make("Appointment Letter", {"job_applicant": APP}, {
    "job_applicant": APP, "applicant_name": "Dimas Saputra", "company": C, "appointment_date": "2026-06-22",
    "appointment_letter_template": ALT, "introduction": "Dengan hormat, kami mengangkat Saudara sebagai karyawan.", "terms": letter_terms}, lax=True)

# ---- Onboarding dan karyawan --------------------------------------------------------------------------------------
TASKS = [{"activity_name": "Serah terima laptop", "description": "Perangkat kerja diserahkan."},
         {"activity_name": "Orientasi perusahaan", "description": "Pengenalan budaya dan aturan kerja."}]
ONB = make("Employee Onboarding Template", {"title": "Onboarding Staf"}, {"title": "Onboarding Staf", "company": C, "activities": TASKS})
make("Employee Onboarding", {"job_applicant": APP}, {
    "job_applicant": APP, "job_offer": OFFER, "company": C, "employee_name": "Dimas Saputra", "date_of_joining": "2026-07-01",
    "boarding_begins_on": "2026-07-01", "holiday_list": first("Holiday List"), "employee_onboarding_template": ONB, "department": DEPT, "designation": DESIG,
    "activities": TASKS}, submit=True)
EMP = make("Employee", {"personal_email": EMAIL}, {
    "first_name": "Dimas", "last_name": "Saputra", "company": C, "gender": "Male", "date_of_birth": "1998-04-12",
    "date_of_joining": "2026-07-01", "status": "Active", "department": DEPT, "designation": DESIG, "branch": "Jakarta", "grade": "Staf",
    "employment_type": "Full-time", "job_applicant": APP, "personal_email": EMAIL, "cell_number": "081200000001",
    "reports_to": HR, "create_user_permission": 0})
if not EMP:
    raise SystemExit("Karyawan demo gagal dibuat: " + "; ".join(FAILED))
frappe.db.set_value("Employee", EMP, "status", "Active")  # a rerun must be able to add records; set to Left again below
who = {"employee": EMP, "company": C}

make("Employee Group", "Tim Produk", {"employee_group_name": "Tim Produk", "employee_list": [{"employee": EMP}]})
make("Employee Document", {"employee": EMP}, {
    "employee": EMP, "document_name": "Perjanjian Kerja", "category": "Contract", "status": "Verified"}, lax=True)
make("Registered Device", {"employee": EMP}, {"employee": EMP, "status": "Approved", "device_name": "Ponsel Dimas",
     "platform": "android", "device_id": "demo-dimas-01", "registered_on": "2026-07-01 08:00:00"}, lax=True)
make("Face Enrollment", {"employee": EMP}, {"employee": EMP, "status": "Active"}, lax=True)
make("Profile Change Request", {"employee": EMP}, {"employee": EMP, "status": "Approved", "reason": "Pindah alamat tempat tinggal."}, lax=True)
make("HR Announcement", {"title": "Selamat Bergabung, Dimas"}, {"title": "Selamat Bergabung, Dimas", "priority": "Normal",
     "audience": "All Employees", "published": 1, "content": "Mari sambut rekan baru kita di tim produk."}, lax=True)

# ---- Jam kerja, kehadiran -----------------------------------------------------------------------------------------
SHIFT = first("Shift Type")
PLACE = first("Shift Location")
HOLIDAYS = first("Holiday List")
make("Holiday List Assignment", {"assigned_to": EMP}, {"applicable_for": "Employee", "assigned_to": EMP, "holiday_list": HOLIDAYS,
     "from_date": "2026-07-01"}, submit=True)
make("Shift Assignment", {"employee": EMP, "start_date": "2026-07-01"}, who | {"shift_type": SHIFT, "start_date": "2026-07-01",
     "end_date": "2026-12-15", "shift_location": PLACE, "status": "Active"}, submit=True)
SCHED = make("Shift Schedule", {"shift_type": SHIFT}, {"__newname": "Senin sampai Jumat", "shift_type": SHIFT, "frequency": "Every Week",
             "repeat_on_days": [{"day": d} for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")]}, submit=True)
make("Shift Schedule Assignment", {"employee": EMP}, who | {"shift_schedule": SCHED, "create_shifts_after": "2026-12-31", "enabled": 0}, lax=True)
make("Shift Request", {"employee": EMP}, who | {"shift_type": SHIFT, "status": "Approved", "approver": hr_user,
     "from_date": "2026-12-16", "to_date": "2026-12-16"}, submit=True, lax=True)
for day in ("2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"):
    make("Attendance", {"employee": EMP, "attendance_date": day}, who | {"attendance_date": day, "status": "Present", "shift": SHIFT,
         "working_hours": 8}, submit=True, lax=True)
    for log_type, hour in (("IN", "08:00:00"), ("OUT", "17:00:00")):
        make("Employee Checkin", {"employee": EMP, "time": f"{day} {hour}"}, {"employee": EMP, "time": f"{day} {hour}", "log_type": log_type}, lax=True)
make("Attendance Request", {"employee": EMP}, who | {"from_date": "2026-08-18", "to_date": "2026-08-18", "reason": "On Duty",
     "explanation": "Kunjungan ke klien."}, submit=True, lax=True)
make("WFH Schedule", {"employee": EMP}, {"employee": EMP, "from_date": "2026-09-01", "to_date": "2026-09-30", "fri": 1,
     "reason": "Bekerja dari rumah setiap Jumat.", "status": "Approved", "enabled": 1}, lax=True)
ACT = first("Activity Type")
make("Timesheet", {"employee": EMP}, who | {"time_logs": [{"activity_type": ACT, "from_time": "2026-12-07 09:00:00",
     "to_time": "2026-12-07 12:00:00", "hours": 3}]}, submit=True)
make("Overtime Request", {"employee": EMP}, {"employee": EMP, "date": "2026-10-14", "start_time": "17:00:00", "end_time": "19:00:00",
     "hours": 2, "note": "Rilis aplikasi.", "status": "approved"}, lax=True)

# ---- Cuti ---------------------------------------------------------------------------------------------------------
LEAVE = "Annual Leave" if frappe.db.exists("Leave Type", "Annual Leave") else first("Leave Type", {"is_lwp": 0})
make("Leave Type", "Cuti Dapat Diuangkan", {"leave_type_name": "Cuti Dapat Diuangkan", "allow_encashment": 1, "max_leaves_allowed": 12,
     "earning_component": first("Salary Component", {"type": "Earning"})})
PERIOD = make("Leave Period", {"company": C, "from_date": "2026-01-01"}, {"company": C, "from_date": "2026-01-01", "to_date": "2026-12-31", "is_active": 1})
POLICY = first("Leave Policy", {"docstatus": 1})
make("Leave Policy Assignment", {"employee": EMP}, who | {"leave_policy": POLICY, "effective_from": "2026-07-01",
     "effective_to": "2026-12-31"}, submit=True, lax=True)
for leave_type, days in ((LEAVE, 6), ("Cuti Dapat Diuangkan", 6)):
    make("Leave Allocation", {"employee": EMP, "leave_type": leave_type}, {"employee": EMP, "leave_type": leave_type,
         "from_date": "2026-07-01", "to_date": "2026-12-31", "new_leaves_allocated": days}, submit=True)
make("Leave Application", {"employee": EMP}, who | {"leave_type": LEAVE, "from_date": "2026-08-10", "to_date": "2026-08-11",
     "posting_date": "2026-08-03", "status": "Approved", "leave_approver": hr_user, "description": "Acara keluarga."}, submit=True)
make("Leave Block List", "Tutup Buku Akhir Tahun", {"leave_block_list_name": "Tutup Buku Akhir Tahun", "company": C,
     "applies_to_all_departments": 0, "leave_block_list_dates": [{"block_date": "2026-12-30", "reason": "Tutup buku"}]})

# ---- Gaji dan pajak -----------------------------------------------------------------------------------------------
def component(name, kind, abbr, **more):
    return first("Salary Component", name) or make("Salary Component", name, {"salary_component": name, "salary_component_abbr": abbr, "type": kind, **more})


BASE = component("Gaji Pokok Demo", "Earning", "GPD")
OT = component("Upah Lembur", "Earning", "UL")
BONUS = component("Bonus Kinerja", "Earning", "BK")
BENEFIT = component("Tunjangan Kacamata", "Earning", "TKM", is_flexible_benefit=1, payout_method="Allow claim for full benefit amount", max_benefit_amount=2000000)
STRUCT = make("Salary Structure", "Struktur Staf Demo", {"__newname": "Struktur Staf Demo", "company": C, "currency": CUR,
              "payroll_frequency": "Monthly", "is_active": "Yes", "leave_encashment_amount_per_day": 300000,
              "earnings": [{"salary_component": BASE, "amount": 9000000}],
              "employee_benefits": [{"salary_component": BENEFIT, "amount": 2000000}]}, submit=True)
PAYPERIOD = first("Payroll Period", {"company": C}) or make("Payroll Period", {"company": C}, {"__newname": "Periode Gaji 2026",
            "company": C, "start_date": "2026-01-01", "end_date": "2026-12-31"})
SLAB = make("Income Tax Slab", "PPh21 Demo 2026", {"__newname": "PPh21 Demo 2026", "company": C, "currency": CUR, "effective_from": "2026-01-01",
            "slabs": [{"from_amount": 0, "to_amount": 60000000, "percent_deduction": 5},
                      {"from_amount": 60000001, "to_amount": 250000000, "percent_deduction": 15}]}, submit=True)
make("Salary Structure Assignment", {"employee": EMP}, who | {"salary_structure": STRUCT, "from_date": "2026-07-01", "base": 9000000,
     "currency": CUR, "income_tax_slab": SLAB, "payroll_payable_account": PAYABLE}, submit=True)
for start, end in (("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-30")):
    make("Salary Slip", {"employee": EMP, "start_date": start}, who | {"salary_structure": STRUCT, "start_date": start, "end_date": end,
         "posting_date": end, "currency": CUR, "exchange_rate": 1, "payroll_frequency": "Monthly"}, submit=True)
make("Additional Salary", {"employee": EMP}, who | {"salary_component": BONUS, "amount": 1000000, "currency": CUR,
     "payroll_date": "2026-12-15", "overwrite_salary_structure_amount": 0}, submit=True)
make("Payroll Entry", {"company": C, "start_date": "2026-12-01"}, {"company": C, "posting_date": "2026-12-19", "currency": CUR,
     "exchange_rate": 1, "payroll_frequency": "Monthly", "start_date": "2026-12-01", "end_date": "2026-12-31",
     "payroll_payable_account": PAYABLE, "cost_center": COST, "payment_account": CASH}, lax=True)
make("Salary Withholding", {"employee": EMP}, {"employee": EMP, "company": C, "posting_date": "2026-12-10", "payroll_frequency": "Monthly",
     "number_of_withholding_cycles": 1, "from_date": "2026-12-01", "to_date": "2026-12-31", "reason_for_withholding_salary": "Menunggu pengembalian aset."}, lax=True)
CAT = make("Employee Tax Exemption Category", "Iuran Pensiun", {"__newname": "Iuran Pensiun", "max_amount": 2400000})
SUB = make("Employee Tax Exemption Sub Category", "Iuran Jaminan Pensiun", {"__newname": "Iuran Jaminan Pensiun",
           "exemption_category": CAT, "max_amount": 2400000})
claim = {"exemption_sub_category": SUB, "exemption_category": CAT, "max_amount": 2400000, "amount": 1200000}
make("Employee Tax Exemption Declaration", {"employee": EMP}, who | {"payroll_period": PAYPERIOD, "currency": CUR, "declarations": [claim]}, submit=True)
make("Employee Tax Exemption Proof Submission", {"employee": EMP}, who | {"payroll_period": PAYPERIOD, "currency": CUR,
     "submission_date": "2026-12-05", "tax_exemption_proofs": [claim | {"type_of_proof": "Bukti potong", "amount": 1200000}]}, submit=True)
make("Employee Benefit Application", {"employee": EMP}, who | {"payroll_period": PAYPERIOD, "date": "2026-07-02", "currency": CUR,
     "employee_benefits": [{"earning_component": BENEFIT, "salary_component": BENEFIT, "amount": 2000000}]}, submit=True, lax=True)
make("Employee Benefit Claim", {"employee": EMP}, who | {"payroll_date": "2026-11-30", "currency": CUR, "earning_component": BENEFIT,
     "claimed_amount": 500000}, submit=True, lax=True)
make("Employee Benefit Ledger", {"employee": EMP}, who | {"salary_component": BENEFIT, "transaction_type": "Accrual", "amount": 2000000,
     "posting_date": "2026-07-31", "payroll_period": PAYPERIOD}, lax=True)
make("Gratuity Rule", "Uang Pisah Demo", {"__newname": "Uang Pisah Demo", "calculate_gratuity_amount_based_on": "Current Slab",
     "applicable_earnings_component": [{"salary_component": BASE}],
     "gratuity_rule_slabs": [{"from_year": 0, "to_year": 0, "fraction_of_applicable_earnings": 0.5}]})
make("Gratuity", {"employee": EMP}, who | {"posting_date": "2026-12-15", "gratuity_rule": "Uang Pisah Demo", "amount": 4500000,
     "current_work_experience": 1, "pay_via_salary_slip": 0, "payable_account": PAYABLE, "expense_account": EXPENSE, "mode_of_payment": "Cash"}, lax=True)
make("Overtime Type", "Lembur Hari Kerja", {"__newname": "Lembur Hari Kerja", "overtime_salary_component": OT, "standard_multiplier": 1.5,
     "applicable_salary_component": [{"salary_component": BASE}]}, lax=True)
make("Overtime Slip", {"employee": EMP}, who | {"posting_date": "2026-10-31", "start_date": "2026-10-01", "end_date": "2026-10-31",
     "overtime_details": [{"date": "2026-10-14", "overtime_type": "Lembur Hari Kerja", "overtime_duration": 7200}]}, lax=True)
make("Retention Bonus", {"employee": EMP}, who | {"salary_component": BONUS, "bonus_amount": 750000, "bonus_payment_date": "2026-12-31", "currency": CUR}, lax=True)
make("Leave Encashment", {"employee": EMP}, who | {"leave_period": PERIOD, "leave_type": "Cuti Dapat Diuangkan", "currency": CUR,
     "encashment_date": "2026-12-15"}, submit=True)

# ---- Klaim, uang muka, perjalanan ---------------------------------------------------------------------------------
make("Expense Claim Type", "Travel", {"expense_type": "Travel"})
TYPE = "Travel" if frappe.db.exists("Expense Claim Type", "Travel") else first("Expense Claim Type")
ctype = frappe.get_doc("Expense Claim Type", TYPE)
if not any(a.company == C for a in ctype.accounts):
    ctype.append("accounts", {"company": C, "default_account": EXPENSE})
    ctype.save(ignore_permissions=True)
make("Purpose of Travel", "Kunjungan Klien", {"purpose_of_travel": "Kunjungan Klien"})
make("Travel Request", {"employee": EMP}, {"employee": EMP, "company": C, "travel_type": "Domestic", "purpose_of_travel": "Kunjungan Klien",
     "description": "Implementasi di Bandung.", "itinerary": [{"travel_from": "Jakarta", "travel_to": "Bandung", "mode_of_travel": "Train",
     "departure_date": "2026-09-08 07:00:00"}]}, submit=True)
make("Driver", {"full_name": "Joko Santoso"}, {"full_name": "Joko Santoso", "status": "Active"})
make("Vehicle", "B 1234 SGI", {"license_plate": "B 1234 SGI", "make": "Toyota", "model": "Avanza", "last_odometer": 12000,
     "fuel_type": "Petrol", "uom": "Litre"}, lax=True)
make("Vehicle Log", {"employee": EMP}, {"naming_series": "HR-VLOG-.YYYY.-", "license_plate": "B 1234 SGI", "employee": EMP,
     "date": "2026-09-08", "odometer": 12150, "last_odometer": 12000}, submit=True, lax=True)
advance = make("Employee Advance", {"employee": EMP}, who | {"posting_date": "2026-09-01", "purpose": "Uang muka perjalanan dinas.",
               "advance_amount": 1000000, "currency": CUR, "exchange_rate": 1, "advance_account": ADVANCE, "mode_of_payment": "Cash"}, submit=True)
make("Expense Claim", {"employee": EMP}, who | {"posting_date": "2026-09-10", "currency": CUR, "exchange_rate": 1, "expense_approver": hr_user,
     "approval_status": "Approved", "payable_account": CLAIMS, "expenses": [{"expense_date": "2026-09-08", "expense_type": TYPE,
     "description": "Tiket kereta Jakarta-Bandung", "cost_center": COST, "amount": 350000, "sanctioned_amount": 350000}]}, submit=True)


def pay_advance():
    if not advance or frappe.db.exists("Payment Entry", {"party": EMP}):
        return
    frappe.db.savepoint("alur")
    try:
        from hrms.overrides.employee_payment_entry import get_payment_entry_for_employee

        entry = get_payment_entry_for_employee("Employee Advance", advance)
        entry.update({"reference_no": "UM-DEMO-01", "reference_date": "2026-09-02", "posting_date": "2026-09-02", "paid_from": CASH})
        entry.insert(ignore_permissions=True)
        entry.submit()
        MADE.append("Payment Entry")
    except Exception as e:
        frappe.db.rollback(save_point="alur")
        FAILED.append(f"Payment Entry: {str(e)[:220]}")


pay_advance()
make("Journal Entry", {"user_remark": "Biaya orientasi karyawan baru"}, {"voucher_type": "Journal Entry", "company": C,
     "posting_date": "2026-07-01", "user_remark": "Biaya orientasi karyawan baru",
     "accounts": [{"account": EXPENSE, "debit_in_account_currency": 250000, "cost_center": COST},
                  {"account": CASH, "credit_in_account_currency": 250000}]}, submit=True)

# ---- Kinerja ------------------------------------------------------------------------------------------------------
KRA = first("KRA")
CRIT = first("Employee Feedback Criteria")
TMPL = make("Appraisal Template", "Penilaian Pengembang", {"template_title": "Penilaian Pengembang",
            "goals": [{"key_result_area": KRA, "per_weightage": 100}],
            "rating_criteria": [{"criteria": CRIT, "per_weightage": 100}]})
CYCLE = first("Appraisal Cycle")
APPRAISAL = make("Appraisal", {"employee": EMP}, who | {"appraisal_cycle": CYCLE, "appraisal_template": TMPL,
                 "appraisal_kra": [{"kra": KRA, "per_weightage": 100}]}, lax=True)
make("Goal", {"employee": EMP}, who | {"goal_name": "Rilis modul absensi", "start_date": "2026-08-01", "end_date": "2026-11-30",
     "kra": KRA, "appraisal_cycle": CYCLE, "progress": 100, "status": "Completed"}, lax=True)
make("Employee Performance Feedback", {"employee": EMP}, who | {"reviewer": HR, "appraisal": APPRAISAL, "appraisal_cycle": CYCLE,
     "added_on": "2026-11-01 10:00:00", "feedback": "Kerja sama tim sangat baik.",
     "feedback_ratings": [{"criteria": CRIT, "rating": 0.8, "per_weightage": 100}]}, submit=True, lax=True)
for dt, date_field, table in (("Employee Promotion", "promotion_date", "promotion_details"),
                              ("Employee Transfer", "transfer_date", "transfer_details")):
    make(dt, {"employee": EMP}, who | {date_field: "2026-11-02", table: [{"property": "Branch", "fieldname": "branch",
         "current": "Jakarta", "new": "Jakarta"}]}, submit=True, lax=True)

# ---- Pelatihan dan hubungan kerja ---------------------------------------------------------------------------------
make("Training Program", "Keamanan Aplikasi", {"training_program": "Keamanan Aplikasi", "company": C, "description": "Dasar keamanan aplikasi web."})
EVENT = make("Training Event", {"event_name": "Pelatihan Keamanan Aplikasi"}, {"event_name": "Pelatihan Keamanan Aplikasi",
             "training_program": "Keamanan Aplikasi", "event_status": "Completed", "type": "Workshop", "company": C, "location": "Jakarta",
             "start_time": "2026-08-20 09:00:00", "end_time": "2026-08-20 16:00:00", "introduction": "Pelatihan satu hari.",
             "employees": [{"employee": EMP, "status": "Completed", "attendance": "Present"}]}, submit=True)
make("Training Feedback", {"employee": EMP}, {"employee": EMP, "training_event": EVENT, "feedback": "Materi mudah diterapkan."}, submit=True, lax=True)
make("Training Result", {"training_event": EVENT}, {"training_event": EVENT, "employees": [{"employee": EMP, "hours": 7, "grade": "A"}]}, submit=True, lax=True)
make("Employee Skill Map", {"employee": EMP}, {"employee": EMP, "employee_skills": [{"skill": SKILL, "proficiency": 0.8,
     "evaluation_date": "2026-11-01"}]}, lax=True)
make("Grievance Type", "Fasilitas Kerja", {"__newname": "Fasilitas Kerja"})
make("Employee Grievance", {"raised_by": EMP}, {"subject": "Pendingin ruangan rusak", "raised_by": EMP, "date": "2026-08-25", "status": "Resolved",
     "grievance_against_party": "Department", "grievance_against": DEPT, "grievance_type": "Fasilitas Kerja",
     "description": "Pendingin ruang tim tidak berfungsi.", "cause_of_grievance": "Perangkat lama.", "resolved_by": hr_user,
     "resolution_date": "2026-08-27", "resolution_detail": "Unit sudah diganti."}, submit=True, lax=True)

# ---- Resign -------------------------------------------------------------------------------------------------------
BYE = [{"activity_name": "Pengembalian laptop", "description": "Perangkat diterima kembali."},
       {"activity_name": "Serah terima pekerjaan", "description": "Dokumentasi diserahkan."}]
SEP = make("Employee Separation Template", {"title": "Resign Staf"}, {"title": "Resign Staf", "company": C, "activities": BYE})
make("Employee Separation", {"employee": EMP}, who | {"boarding_begins_on": "2026-11-16", "resignation_letter_date": "2026-11-16",
     "employee_separation_template": SEP, "activities": BYE}, submit=True)
if not frappe.db.get_value("Employee", EMP, "relieving_date"):
    frappe.db.set_value("Employee", EMP, {"resignation_letter_date": "2026-11-16", "relieving_date": "2026-12-15",
                                          "reason_for_leaving": "Melanjutkan studi."})
make("Exit Interview", {"employee": EMP}, who | {"date": "2026-12-11", "status": "Completed", "employee_status": "Exit Confirmed",
     "interviewers": [{"interviewer": hr_user}], "interview_summary": "Keluar untuk melanjutkan studi; bersedia kembali."}, submit=True, lax=True)
make("Full and Final Statement", {"employee": EMP}, who | {"transaction_date": "2026-12-15", "date_of_joining": "2026-07-01", "relieving_date": "2026-12-15",
     "payables": [{"component": "Gaji bulan terakhir", "amount": 4500000, "status": "Settled", "account": PAYABLE}],
     "receivables": [{"component": "Uang muka belum dikembalikan", "amount": 650000, "status": "Settled", "account": ADVANCE}]}, lax=True)
frappe.db.set_value("Employee", EMP, "status", "Left")
frappe.db.commit()

# ---- Laporan: menu yang masih kosong ------------------------------------------------------------------------------
docks = frappe.db.sql_list("select link_to from `tabDock Item` where parent in ('hrms', 'sentra_ats') and link_type = 'Sidebar'")
linked = frappe.db.sql_list("select distinct link_to from `tabSidebar Item` where link_type = 'DocType' and parent in %s", (docks,))
empty = [dt for dt in linked if frappe.db.exists("DocType", dt) and not frappe.get_meta(dt).issingle and not frappe.db.count(dt)]
print("DIBUAT", len(MADE))
print("GAGAL", len(FAILED), *FAILED, sep="\n  ")
print("MENU KOSONG", sorted(empty))

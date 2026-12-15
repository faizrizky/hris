from datetime import timedelta

from sentra_ats.attendance_live import day_summary
from sentra_ats.company_scope import owner_of, should_scope
from sentra_ats.maps import google_host, parse

SHIFT = {"start_time": timedelta(hours=8), "end_time": timedelta(hours=17), "enable_late_entry_marking": 1,
	"late_entry_grace_period": 10, "enable_early_exit_marking": 1, "early_exit_grace_period": 10,
	"working_hours_threshold_for_half_day": 4, "working_hours_threshold_for_absent": 0}


def logs(*pairs):
	return [{"log_type": kind, "time": f"2026-05-04 {clock}"} for kind, clock in pairs]


def test_late_and_early_come_from_the_shift():
	status, _in, _out, hours, late, early = day_summary(logs(("IN", "08:25:00"), ("OUT", "16:00:00")), SHIFT)
	assert (status, late, early, hours) == ("Present", 1, 1, 7.58)


def test_late_even_when_the_shift_switch_is_off():
	# The Armansyah case: in at 20:39 on a 09:00-18:00 shift, out a minute later.
	shift = {**SHIFT, "start_time": timedelta(hours=9), "end_time": timedelta(hours=18), "enable_late_entry_marking": 0,
		"working_hours_threshold_for_absent": 2}
	status, _in, _out, _hours, late, _early = day_summary(logs(("IN", "20:39:34"), ("OUT", "20:40:10")), shift)
	assert (status, late) == ("Absent", 1)


def test_grace_and_open_day():
	assert day_summary(logs(("IN", "08:09:00")), SHIFT)[4:] == (0, 0)
	assert day_summary(logs(("IN", "07:55:00"), ("OUT", "16:55:00")), SHIFT)[4:] == (0, 0)


def test_half_day_and_no_checkin():
	assert day_summary(logs(("IN", "08:00:00"), ("OUT", "10:00:00")), SHIFT)[0] == "Half Day"
	assert day_summary(logs(("OUT", "10:00:00")), SHIFT) is None


def test_company_scope_only_for_shared_sites():
	assert should_scope(3, False)
	assert not should_scope(1, False)
	assert not should_scope(3, True)


def test_google_maps_links():
	pin = "https://www.google.com/maps/place/X/@-6.2,106.8,17z/data=!3m1!4b1!3d-6.2088!4d106.8456"
	assert parse(pin) == (-6.2088, 106.8456)
	assert parse("https://www.google.com/maps/@-6.2,106.81,15z") == (-6.2, 106.81)
	assert parse("https://maps.google.com/?q=-6.2,106.8") == (-6.2, 106.8)
	assert parse("https://example.com/@999.1,999.1") is None
	assert google_host("https://maps.app.goo.gl/abc")
	assert not google_host("https://evil.com/?u=google.com")


def test_owner_of_reads_the_company_from_the_name():
	companies = {"PT Falah": "PF", "PT TalentaKu AI Nusantara": "TKAI"}
	assert owner_of("Hari Libur Nasional 2026 - TKAI", companies) == "PT TalentaKu AI Nusantara"
	assert owner_of("Kop Surat Resmi PT TalentaKu AI Nusantara", companies) == "PT TalentaKu AI Nusantara"
	assert owner_of("Company Letterhead", companies) is None


def test_exit_questionnaire_link_states():
	from datetime import datetime, timedelta

	from sentra_ats.exit_questionnaire import MAX_TEXT, clean, problem

	now = datetime(2026, 12, 10, 12)
	assert problem(None, now) == "invalid"
	assert problem({"custom_questionnaire_expires": now - timedelta(minutes=1)}, now) == "expired"
	assert problem({"custom_questionnaire_expires": now + timedelta(days=1)}, now) is None
	assert len(clean("x" * (MAX_TEXT + 50))) == MAX_TEXT
	assert clean(None) == "" and clean("  hai ") == "hai"



def test_job_opening_route_gets_a_free_suffix():
	from sentra_ats.job_opening import free_route

	assert free_route("jobs/x/designer", set()) == "jobs/x/designer"
	assert free_route("jobs/x/designer", {"jobs/x/designer", "jobs/x/designer-2"}) == "jobs/x/designer-3"

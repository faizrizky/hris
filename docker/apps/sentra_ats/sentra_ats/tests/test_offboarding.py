from sentra_ats.offboarding import should_leave


def test_employee_leaves_on_the_relieving_date():
	assert should_leave("Active", "2026-12-04", "2026-12-04")
	assert not should_leave("Active", "2026-12-05", "2026-12-04")
	assert not should_leave("Active", None, "2026-12-04")
	assert not should_leave("Left", "2026-01-01", "2026-12-04")


def test_finished_separation_leaves_on_the_planned_day_never_in_the_past():
	from sentra_ats.offboarding import leave_date

	assert str(leave_date("2026-12-20", "2026-12-09")) == "2026-12-20"
	assert str(leave_date("2026-12-01", "2026-12-09")) == "2026-12-09"
	assert str(leave_date(None, "2026-12-09")) == "2026-12-09"

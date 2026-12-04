from sentra_ats.offboarding import should_leave


def test_employee_leaves_on_the_relieving_date():
	assert should_leave("Active", "2026-12-04", "2026-12-04")
	assert not should_leave("Active", "2026-12-05", "2026-12-04")
	assert not should_leave("Active", None, "2026-12-04")
	assert not should_leave("Left", "2026-01-01", "2026-12-04")

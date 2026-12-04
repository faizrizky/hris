from sentra_ats.employee_form import confirmation_date


def test_confirmation_date_is_joining_plus_probation():
	assert confirmation_date("2026-01-31", 1) == "2026-02-28"
	assert confirmation_date("2026-03-10", 3) == "2026-06-10"
	assert confirmation_date("2026-03-10", 0) is None
	assert confirmation_date(None, 3) is None

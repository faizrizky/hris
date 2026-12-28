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


def test_transfer_changes_only_the_listed_properties():
	from sentra_ats.employee_transfer import outside

	assert outside(["department", "branch", "designation", "company", "employee_number"]) == []
	assert outside(["designation", "relieving_date"]) == ["relieving_date"]


def test_questionnaire_feedback_lists_only_given_answers(monkeypatch):
	import sentra_ats.exit_questionnaire as eq

	monkeypatch.setattr(eq, "_", lambda text: text)
	assert eq.feedback(" The team ", "", "Yes") == "What You Liked: The team\nWould You Recommend This Company?: Yes"
	assert eq.feedback("", "", "") == ""


def test_hr_head_prefers_a_head_title():
	from sentra_ats.offboarding import pick_hr_head

	assert pick_hr_head([("Meli", "HR Staff"), ("Budi", "Kepala SDM")]) == ("Budi", "Kepala SDM")
	assert pick_hr_head([("Meli", None)]) == ("Meli", None)
	assert pick_hr_head([]) is None

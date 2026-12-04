from sentra_ats.employee_account import allowed_access, can_manage, current_access


def test_hr_user_only_reads():
	assert allowed_access(["HR User"]) == []
	assert allowed_access(["HR Manager"])[-1] == "HR Manager"
	assert allowed_access(["Employee"]) == []


def test_hr_cannot_take_over_a_stronger_account():
	assert not can_manage(["System Manager", "Employee"], ["HR Manager"])
	assert not can_manage(["HR Manager"], ["HR User"])
	assert not can_manage(["Accounts Manager"], ["HR Manager"])
	assert can_manage(["Employee", "All"], ["HR Manager"])
	assert not can_manage(["Employee"], ["HR User"])
	assert not can_manage(["Employee"], ["Employee"])


def test_current_access_reads_the_highest_level():
	assert current_access(["Employee", "Leave Approver", "HR User"]) == "HR User"
	assert current_access([]) == "Employee"

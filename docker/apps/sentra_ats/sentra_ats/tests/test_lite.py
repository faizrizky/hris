from sentra_ats.lite import is_lite


def test_everyone_but_admins_and_hr_manager_gets_the_hr_focus_desk():
	assert is_lite(["HR User", "Employee"])
	assert not is_lite(["HR Manager", "Employee"])
	assert not is_lite(["System Manager", "HR Manager"])


def test_filter_items_drops_named_links_and_whole_hidden_sections():
	from sentra_ats.lite.profile import filter_items

	items = [
		{"type": "Link", "label": "Home", "child": 0},
		{"type": "Link", "label": "Roster", "child": 0},
		{"type": "Section Break", "label": "Reports", "child": 0},
		{"type": "Link", "label": "Leave Balance", "child": 1},
		{"type": "Section Break", "label": "Setup", "child": 0},
		{"type": "Link", "label": "Leave Type", "child": 1},
		{"type": "Link", "label": "Settings", "child": 0},
	]
	kept = [i["label"] for i in filter_items(items, {"Home", "Settings", "Reports"})]
	assert kept == ["Roster", "Setup", "Leave Type"]


def test_subscription_status_and_lock():
	from sentra_ats.subscription import compute_status, is_locked

	assert compute_status(1, None, "2026-12-01") == "Active"
	assert compute_status(1, "2026-12-01", "2026-12-01") == "Active"  # valid through the date itself
	assert compute_status(1, "2026-11-30", "2026-12-01") == "Inactive"
	assert compute_status(0, None, "2026-12-01") == "Inactive"
	assert compute_status(1, "0001-01-01", "2026-12-01") == "Active"  # how an empty date comes back from the old single

	managed = {"hris_subscription_active": 1, "hris_subscription_until": "2026-11-30"}
	assert is_locked(managed, "2026-12-01")
	assert not is_locked(managed, "2026-11-30")
	assert is_locked({"hris_subscription_active": 0}, "2026-01-01")
	assert not is_locked({}, "2026-12-01")  # unmanaged site is never locked
	assert not is_locked({**managed, "hris_control_plane": 1}, "2026-12-01")
	assert not is_locked({**managed, "hris_subscription_enforce": 0}, "2026-12-01")


def test_wants_json_matches_frappe_rule():
	from sentra_ats.subscription import wants_json

	assert wants_json("/api/method/ping", "application/json", False)  # mobile app
	assert wants_json("/api/method/x", "*/*", False)  # API call without a text accept header
	assert wants_json("/app", "text/html", True)  # XHR
	assert not wants_json("/login", "text/html,application/xhtml+xml", False)  # browser navigation


def test_filter_items_drops_a_section_with_nothing_left_under_it():
	from sentra_ats.lite.profile import filter_items

	items = [
		{"type": "Link", "label": "Expense Claim", "child": 0},
		{"type": "Section Break", "label": "Travel", "child": 0},  # its children were removed by permissions
		{"type": "Section Break", "label": "Accounting Entries", "child": 0},
		{"type": "Link", "label": "Journal Entry", "child": 1},
		{"type": "Section Break", "label": "Trailing", "child": 0},
	]
	assert [i["label"] for i in filter_items(items, set())] == ["Expense Claim", "Accounting Entries", "Journal Entry"]


def test_drop_reports_settings():
	from sentra_ats.lite.profile import drop_reports_settings

	items = [
		{"type": "Link", "label": "Employee", "link_to": "Employee", "link_type": "DocType"},
		{"type": "Link", "label": "Fixed Asset Register", "link_to": "Fixed Asset Register", "link_type": "Report"},
		{"type": "Section Break", "label": "Reports"},
		{"type": "Link", "label": "Leave Balance", "link_to": "Employee Leave Balance", "link_type": "Report", "child": 1},
		{"type": "Link", "label": "Settings", "link_to": "HR Settings", "link_type": "DocType", "child": 0},
		{"type": "Section Break", "label": "Face Verification"},
		{"type": "Link", "label": "Face Enrollment", "link_to": "Face Enrollment", "link_type": "DocType", "child": 1},
		{"type": "Link", "label": "Face Settings", "link_to": "Face Settings", "link_type": "DocType", "child": 1},
	]
	assert [i["label"] for i in drop_reports_settings(items)] == ["Employee", "Face Verification", "Face Enrollment"]


def test_readable_settings_are_locked_settings():
	from sentra_ats.lite.profile import READABLE_SETTINGS, SETTINGS_LOCKED

	assert set(READABLE_SETTINGS) <= set(SETTINGS_LOCKED)

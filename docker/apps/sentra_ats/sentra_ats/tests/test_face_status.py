from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[4] / "server-scripts" / "hris_get_face_status.py"
FRESH = {"needs_reenroll": 0, "grace_until": None}
IN_GRACE = {"needs_reenroll": 1, "grace_until": "2027-01-10"}
EXPIRED = {"needs_reenroll": 1, "grace_until": "2026-12-20"}


# A decorator, not a module-level skip: bench run-tests imports this file too and does not understand pytest.skip.
@pytest.mark.skipif(not SCRIPT.exists(), reason="server-scripts are not shipped with the app")
@pytest.mark.parametrize("active, pending, expected", [
	(FRESH, True, "active"),
	(IN_GRACE, True, "active"),
	(EXPIRED, True, "pending"),
	(None, True, "pending"),
	(FRESH, False, "active"),
	(IN_GRACE, False, "needs_reenroll"),
	(None, False, "none"),
])
def test_a_new_request_does_not_hide_a_face_still_accepted_at_clock_in(active, pending, expected):
	def get_all(doctype, filters=None, **kwargs):
		if doctype == "Employee":
			return [SimpleNamespace(name="EMP-1", image="/files/a.jpg")]
		return [SimpleNamespace(name="FACE-2", status="Pending", hr_note=None)] if pending else []

	frappe = SimpleNamespace(
		session=SimpleNamespace(user="a@x"), response={}, get_all=get_all,
		utils=SimpleNamespace(nowdate=lambda: "2027-01-01", getdate=date.fromisoformat))
	exec(SCRIPT.read_text(), {"frappe": frappe, "fl_setting": lambda field, default: default,
		"fl_active": lambda emp: SimpleNamespace(**active) if active else None})
	assert frappe.response["message"]["state"] == expected

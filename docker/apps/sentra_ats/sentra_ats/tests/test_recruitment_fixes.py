# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Fixes from the recruitment-to-resignation SQA run (docs/SQA-alur-rekrutmen.md). Logic only; the screens are checked in the browser."""

import types

import frappe
import pytest

from sentra_ats import job_opening, overtime
from sentra_ats.scoring import workflow


class FakeDb:
	def __init__(self, values=None, names=None):
		self.values, self.names, self.sets = values or {}, names or {}, []

	def get_value(self, doctype, filters, field=None, *a, **k):
		return self.values.get((doctype, str(filters), field)) if not isinstance(filters, str) else self.values.get((doctype, filters, field))

	def set_value(self, doctype, name, field, value, *a, **k):
		self.sets.append((doctype, name, field, value))

	def escape(self, v):
		return "'" + str(v).replace("'", "''") + "'"


def test_opening_address_follows_the_title():
	assert job_opening.auto_route("Sigi", "QA Engineer (Uji SQA)") == "jobs/sigi/qa-engineer-(uji-sqa)"
	assert job_opening.free_route("jobs/sigi/qa", {"jobs/sigi/qa", "jobs/sigi/qa-2"}) == "jobs/sigi/qa-3"


@pytest.mark.parametrize("current,new,moves", [
	("New Applied", "Interview", True), ("Interview", "Offer", True), ("Offer", "Hired", True),
	("Hired", "Interview", False), ("Offer", "Interview", False), ("Hired", "Offer", False), (None, "Interview", True), ("Rejected", "Interview", True),
])
def test_applicant_stage_only_moves_forward(monkeypatch, current, new, moves):
	db = FakeDb({("Job Applicant", "A", "recruitment_stage"): current})
	monkeypatch.setattr(frappe, "db", db, raising=False)
	workflow.advance_stage("A", new)
	assert bool(db.sets) is moves


def test_a_rejected_applicant_stays_rejected(monkeypatch):
	db = FakeDb({("Job Applicant", "A", "recruitment_stage"): "Rejected", ("Job Applicant", "A", "status"): "Rejected"})
	monkeypatch.setattr(frappe, "db", db, raising=False)
	workflow.advance_stage("A", "Screening")
	assert not db.sets


def _as(monkeypatch, user, roles, employees, own="EMP-1"):
	"""`employees` answers frappe.get_all for the team lookups: (filter key) -> names."""
	monkeypatch.setattr(frappe, "get_roles", lambda u=None: roles, raising=False)
	monkeypatch.setattr(frappe, "session", types.SimpleNamespace(user=user), raising=False)
	monkeypatch.setattr(frappe, "get_all", lambda dt, filters=None, pluck=None, **k: employees.get(next(iter(filters))) or [], raising=False)
	monkeypatch.setattr(frappe, "db", FakeDb({("Employee", str({"user_id": user}), "name"): own}), raising=False)


def doc(employee, owner="someone@x.id"):
	return types.SimpleNamespace(employee=employee, owner=owner, get=lambda k: employee if k == "employee" else None)


def test_supervisor_can_open_a_team_members_overtime(monkeypatch):
	_as(monkeypatch, "aldi@x.id", ["Leave Approver", "Employee"], {"user_id": ["EMP-8"], "reports_to": ["EMP-10"], "leave_approver": []}, own="EMP-8")
	assert overtime.has_permission(doc("EMP-10")) is True
	assert overtime.has_permission(doc("EMP-99")) is False  # someone else's team


def test_leave_approver_reads_the_requests_he_approves(monkeypatch):
	_as(monkeypatch, "mss@x.id", ["Leave Approver"], {"user_id": ["EMP-3"], "reports_to": [], "leave_approver": ["EMP-1", "EMP-5"]}, own="EMP-3")
	assert overtime.has_permission(doc("EMP-5")) is True and overtime.has_permission(doc("EMP-6")) is False


def test_employee_sees_only_his_own_and_hr_sees_all(monkeypatch):
	_as(monkeypatch, "rani@x.id", ["Employee"], {"user_id": ["EMP-1"], "reports_to": [], "leave_approver": []})
	assert overtime.has_permission(doc("EMP-1")) is True and overtime.has_permission(doc("EMP-2")) is False
	assert "'EMP-1'" in overtime.query_conditions() and "'EMP-2'" not in overtime.query_conditions()
	_as(monkeypatch, "hr@x.id", ["HR Manager"], {})
	assert overtime.query_conditions() == "" and overtime.has_permission(doc("EMP-2")) is True


def test_query_condition_escapes_the_user(monkeypatch):
	_as(monkeypatch, "x'@y.id", ["Leave Approver"], {"user_id": [], "reports_to": [], "leave_approver": []})
	assert "x''@y.id" in overtime.query_conditions()

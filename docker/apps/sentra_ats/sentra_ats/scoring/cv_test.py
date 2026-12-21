# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Back end of the CV Import Test page: test CVs made from a job description, scored without saving anything
(`run_tests`), and the same files pushed through the real bulk import queue with throwaway records (`run_queue_test`)."""

from __future__ import annotations

import json
import os
import secrets
import time

import frappe
from frappe import _

import re

from sentra_ats.scoring import cvgen
from sentra_ats.scoring.workflow import build_criteria, template_config

TEST_PREFIX = "[UJI CV] "
TEST_DOMAIN = "@cv-uji.invalid"
MAX_COPIES = 100
TEST_FILE_RE = re.compile(r"^[a-z_]+-[0-9a-f]{6}\.(pdf|docx|exe)$")


def _require_access() -> None:
	if not set(frappe.get_roles()) & {"System Manager", "HR Manager"}:
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _json(value, default):
	if isinstance(value, str):
		return json.loads(value) if value.strip() else default
	return value if value is not None else default


@frappe.whitelist()
def get_defaults() -> dict:
	_require_access()
	return {
		"criteria": cvgen.SAMPLE_CRITERIA,
		"templates": frappe.get_all("Resume Screening Template", filters={"enabled": 1}, pluck="name"),
		"job_openings": frappe.get_all("Job Opening", filters={"status": "Open"}, fields=["name", "job_title"], limit=100, order_by="modified desc"),
		"scenarios": [{"key": s["key"], "title": s["title"], "covers": s["covers"]} for s in cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA)],
		"max_mb": int(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb") or 0),
		"max_copies": MAX_COPIES,
	}


@frappe.whitelist()
def get_job_criteria(job_opening: str) -> dict:
	_require_access()
	frappe.has_permission("Job Opening", "read", job_opening, throw=True)
	criteria = build_criteria(job_opening)
	return {k: v for k, v in criteria.items() if k not in ("applicant_name", "city")} | {
		"screening_template": frappe.db.get_value("Job Opening", job_opening, "screening_template")}


def _template(name: str | None) -> dict:
	return template_config(frappe.get_doc("Resume Screening Template", name)) if name else cvgen.DEFAULT_TEMPLATE


@frappe.whitelist(methods=["POST"])
def run_tests(criteria: str | dict, template: str | None = None, keys: str | list | None = None) -> dict:
	"""Score the generated CVs with the chosen template and report pass/fail per expectation. Nothing is saved."""
	_require_access()
	criteria, keys = _json(criteria, {}), _json(keys, None)
	max_mb = int(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb") or 0)
	from frappe.utils.synchronization import filelock

	try:
		with filelock("sentra_cv_test_page", timeout=1):
			started = time.time()
			rows = cvgen.run_all(criteria, _template(template), keys, max_mb)
	except Exception as exc:
		if exc.__class__.__name__ == "LockTimeoutError":
			frappe.throw(_("A test run is already in progress. Wait for it to finish."))
		raise
	for row in rows:  # the page needs the numbers, not the whole text
		row["outcome"].pop("contact", None)
	failed = [r["key"] for r in rows if not r["passed"]]
	return {"rows": rows, "seconds": round(time.time() - started, 1), "failed": failed, "load": os.getloadavg()[0], "cpus": os.cpu_count()}


@frappe.whitelist(methods=["POST"])
def run_queue_test(criteria: str | dict, template: str | None = None, keys: str | list | None = None, copies: int = 0) -> dict:
	"""Upload the test CVs as private files, create a throwaway job opening and send them through the real bulk import."""
	_require_access()
	criteria, keys, copies = _json(criteria, {}), _json(keys, None), min(max(int(copies or 0), 0), MAX_COPIES)
	if not template:  # without a template every uploaded CV would fail with "no screening template"
		template = frappe.db.get_value("Resume Screening Template", {"enabled": 1}, "name", order_by="creation asc")
	if not template:
		frappe.throw(_("Create a screening template first: the queue needs one to score the CVs."))
	run = secrets.token_hex(3)
	scenarios = [s for s in cvgen.build_scenarios(criteria) if not keys or s["key"] in keys]
	ideal = next(s for s in cvgen.build_scenarios(criteria) if s["key"] == "ideal")
	jobs = [(s, cvgen.personalize(s, criteria, run, i)) for i, s in enumerate(scenarios)]
	jobs += [(ideal, cvgen.personalize(ideal, criteria, run, 50 + i)) for i in range(copies)]
	# The same candidate twice must be caught as a duplicate (the second file differs by one byte so Frappe keeps both).
	if any(s["key"] == "ideal" for s, _f in jobs):
		first = next(f for s, f in jobs if s["key"] == "ideal")
		jobs.append(({"key": "duplicate", "title": "Kandidat yang sama dikirim dua kali", "expect": {"status": "Done"}}, dict(first, data=first["data"] + b"\n%dup\n")))
	frappe.flags.mute_messages = True  # the staffing plan notice of Job Opening is not for this page

	opening = frappe.new_doc("Job Opening")
	opening.job_title = f"{TEST_PREFIX}{run}"
	opening.designation = frappe.db.sql("select name from `tabDesignation` where name not in (select designation from `tabStaffing Plan Detail`) limit 1")[0][0]
	opening.company = frappe.defaults.get_user_default("Company") or frappe.db.get_value("Company", {}, "name")
	opening.status = "Open"
	opening.publish = 0
	for field in ("min_education", "education_majors", "min_years_experience", "relevant_titles", "required_skills", "preferred_skills", "certification_keywords"):
		opening.set(field, criteria.get(field))
	if template:
		opening.screening_template = template
	opening.flags.ignore_permissions = True
	opening.insert()

	urls, expected, refused = [], {}, []
	for scn, f in jobs:
		doc = frappe.get_doc({"doctype": "File", "file_name": f"{scn['key']}-{run}{os.path.splitext(f['name'])[1]}", "content": f["data"], "is_private": 1})
		doc.flags.ignore_permissions = True
		try:
			doc.insert()
		except Exception:  # Frappe's own upload checks refuse damaged files: that refusal is the expected outcome for them
			refused.append({"key": scn["key"], "expected": cvgen.queue_expectation(scn)})
			continue
		urls.append(doc.file_url)
		expected[doc.file_url] = {"key": scn["key"], "expected": cvgen.queue_expectation(scn)}
	frappe.db.commit()
	from sentra_ats.scoring.bulk_upload import start_bulk_upload

	started = frappe.utils.now_datetime()
	batch = start_bulk_upload(opening.name, urls, 1)["batch"]
	return {"batch": batch, "opening": opening.name, "run": run, "started": str(started), "expected": expected, "refused": refused, "total": len(urls),
		"load": os.getloadavg()[0], "cpus": os.cpu_count()}


@frappe.whitelist()
def queue_test_status(batch: str, opening: str, expected: str | dict) -> dict:
	"""Progress of a queue test: file results so far, and the screening score of each created applicant."""
	_require_access()
	expected = _json(expected, {})
	doc = frappe.get_doc("Resume Upload Batch", batch)
	rows = []
	for item in doc.items:
		applicant = item.job_applicant
		screening = frappe.db.get_value("Job Applicant", applicant, ["screening_status", "resume_score", "recruitment_stage"], as_dict=True) if applicant else None
		want = expected.get(item.file_url) or {}
		rows.append({"file": item.file_name, "key": want.get("key"), "expected": want.get("expected"), "status": item.status, "message": item.message,
			"applicant": applicant, "screening": screening.screening_status if screening else None, "score": screening.resume_score if screening else None})
	waiting = [r for r in rows if r["status"] == "Created" and r["screening"] in (None, "Queued", "Screening")]
	return {"status": doc.status, "processed": doc.processed_files, "total": doc.total_files, "rows": rows,
		"screening_pending": len(waiting), "load": os.getloadavg()[0], "cpus": os.cpu_count(), "modified": str(doc.modified)}


@frappe.whitelist(methods=["POST"])
def cleanup_queue_tests() -> dict:
	"""Delete every record the queue tests created (opening, batches, applicants, screenings, files)."""
	_require_access()
	removed = {"applicants": 0, "openings": 0, "batches": 0, "files": 0}
	for name in frappe.get_all("Job Opening", filters={"job_title": ("like", f"{TEST_PREFIX}%")}, pluck="name"):
		for applicant in frappe.get_all("Job Applicant", filters={"job_title": name}, pluck="name"):
			for screening in frappe.get_all("Resume Screening", filters={"job_applicant": applicant}, pluck="name"):
				frappe.delete_doc("Resume Screening", screening, force=True, ignore_permissions=True)
			frappe.delete_doc("Job Applicant", applicant, force=True, ignore_permissions=True)
			removed["applicants"] += 1
		for batch in frappe.get_all("Resume Upload Batch", filters={"job_opening": name}, pluck="name"):
			frappe.delete_doc("Resume Upload Batch", batch, force=True, ignore_permissions=True)
			removed["batches"] += 1
		frappe.delete_doc("Job Opening", name, force=True, ignore_permissions=True)
		removed["openings"] += 1
	for f in frappe.get_all("File", filters={"attached_to_doctype": ("in", ("Job Applicant", None, ""))}, fields=["name", "file_name"]):
		if TEST_FILE_RE.match(f.file_name or ""):
			frappe.delete_doc("File", f.name, force=True, ignore_permissions=True)
			removed["files"] += 1
	frappe.db.commit()
	return removed

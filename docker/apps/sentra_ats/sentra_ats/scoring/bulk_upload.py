# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Bulk CV upload for a Job Opening: one Job Applicant per readable CV. The files are processed strictly one after
another by a chain of small jobs (each job handles one file, then queues the next), so other work on the queue
interleaves and a busy server slows the chain down instead of being overrun. Screening then runs through the normal
Job Applicant hook, behind the same one-at-a-time lock."""

from __future__ import annotations

import json
import os

import frappe
from frappe import _

from sentra_ats.scoring import intake, throttle
from sentra_ats.scoring.extract import extract_cv
from sentra_ats.scoring.intake import extract_contact  # noqa: F401  (kept importable from here)
from sentra_ats.scoring.workflow import resolve_file_path

MAX_FILES_PER_BATCH = 500
STALE_MINUTES = 15


def _max_mb() -> int:
	return int(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb") or 0)


def file_issue(url: str) -> str | None:
	"""Why this uploaded file cannot be imported (a reason for the item, never an exception), or None."""
	problem = intake.url_problem(url)
	if problem:
		return problem
	row = frappe.db.get_value("File", {"file_url": url}, ["file_name", "owner", "is_private"], as_dict=True)
	if not row:
		return "This file was not uploaded to this site."
	problem = intake.owner_problem(row.owner, frappe.session.user, set(frappe.get_roles()), bool(row.is_private))
	if problem:
		return problem
	path = resolve_file_path(url)
	if not path or not os.path.isfile(path):
		return "The file could not be found on the server."
	with open(path, "rb") as fh:
		head = fh.read(8)
	return intake.file_problem(row.file_name or url, head, os.path.getsize(path), _max_mb(), path)


def _translated(issue: str | None) -> str | None:
	return _(issue) if issue else issue


@frappe.whitelist(methods=["POST"])
def start_bulk_upload(job_opening: str, file_urls: str | list, consent_confirmed: int = 0,
		screening_template: str | None = None) -> dict[str, str]:
	"""Create a batch and start its chain. HR must confirm candidate consent first."""
	frappe.has_permission("Job Applicant", "create", throw=True)
	if not int(consent_confirmed or 0):
		frappe.throw(
			_("Confirm that these candidates agreed to their data being processed for recruitment before uploading."),
			title=_("Consent Required"),
		)
	if not frappe.db.exists("Job Opening", job_opening):
		frappe.throw(_("Job Opening {0} not found.").format(job_opening))
	frappe.has_permission("Job Opening", "read", job_opening, throw=True)
	if screening_template and not frappe.db.get_value("Resume Screening Template", screening_template, "enabled"):
		frappe.throw(_("Screening Template {0} is not available.").format(screening_template))
	urls = json.loads(file_urls) if isinstance(file_urls, str) else list(file_urls)
	urls = [u for u in dict.fromkeys(urls) if isinstance(u, str) and u]
	if not urls:
		frappe.throw(_("Choose at least one CV file."))
	if len(urls) > MAX_FILES_PER_BATCH:
		frappe.throw(_("At most {0} files per upload.").format(MAX_FILES_PER_BATCH))
	open_batches = frappe.db.count("Resume Upload Batch", {"owner": frappe.session.user, "status": ("in", ("Queued", "Processing"))})
	if open_batches >= intake.MAX_PENDING_BATCHES_PER_USER:
		frappe.throw(_("You already have {0} uploads being processed. Wait for one to finish.").format(open_batches))
	waiting = frappe.db.count("Resume Upload Batch Item", {"status": ("in", ("Queued", "Processing"))})
	if waiting + len(urls) > intake.MAX_QUEUED_ITEMS_PER_SITE:
		frappe.throw(_("The queue is full ({0} CVs waiting). Try again later.").format(waiting))

	batch = frappe.new_doc("Resume Upload Batch")
	batch.job_opening = job_opening
	batch.screening_template = screening_template
	batch.status = "Queued"
	batch.total_files = len(urls)
	batch.processed_files = 0
	batch.consent_confirmed = 1
	batch.consent_confirmed_by = frappe.session.user
	batch.consent_confirmed_on = frappe.utils.now_datetime()
	for url in urls:
		issue = _translated(file_issue(url))
		file_name = frappe.db.get_value("File", {"file_url": url}, "file_name") or os.path.basename(url.split("?")[0])
		batch.append("items", {"file_url": url, "file_name": file_name[:140], "status": "Failed" if issue else "Queued", "message": issue})
	batch.processed_files = sum(1 for r in batch.items if r.status == "Failed")
	if batch.processed_files == len(urls):
		batch.status = "Done"
	batch.insert(ignore_permissions=True)
	frappe.db.commit()
	if batch.status != "Done":
		_enqueue_next(batch.name)
	return {"batch": batch.name}


def _enqueue_next(batch_name: str) -> None:
	frappe.enqueue("sentra_ats.scoring.bulk_upload.run_batch", queue="long", batch_name=batch_name, enqueue_after_commit=True)


def _set_item(item_name: str, **values) -> None:
	frappe.db.set_value("Resume Upload Batch Item", item_name, values, update_modified=False)


def _refresh_batch(batch_name: str) -> None:
	rows = frappe.get_all("Resume Upload Batch Item", filters={"parent": batch_name}, pluck="status")
	processed = sum(1 for s in rows if s not in ("Queued", "Processing"))
	status = "Done" if processed == len(rows) else "Processing"
	frappe.db.set_value("Resume Upload Batch", batch_name, {"processed_files": processed, "status": status})


def run_batch(batch_name: str) -> None:
	"""One link of the chain: wait for server room, take the next waiting file, process it, queue the next link."""
	if not frappe.db.exists("Resume Upload Batch", batch_name):
		return
	throttle.wait_for_turn()
	item = frappe.db.get_value(
		"Resume Upload Batch Item", {"parent": batch_name, "status": "Queued"}, "name", order_by="idx asc", for_update=True
	)
	if not item:  # another link already took the last file
		_refresh_batch(batch_name)
		frappe.db.commit()
		return
	_set_item(item, status="Processing")
	frappe.db.commit()
	with throttle.one_cv_at_a_time():
		process_upload_item(batch_name, item)
	if frappe.db.exists("Resume Upload Batch Item", {"parent": batch_name, "status": "Queued"}):
		_enqueue_next(batch_name)


def process_upload_item(batch_name: str, item_name: str) -> None:
	item = frappe.db.get_value(
		"Resume Upload Batch Item", item_name, ["file_url", "file_name", "status"], as_dict=True
	)
	if not item or item.status not in ("Queued", "Processing"):
		return
	job_opening, template = frappe.db.get_value("Resume Upload Batch", batch_name, ["job_opening", "screening_template"])
	_set_item(item_name, status="Processing")
	try:
		extraction = extract_cv(resolve_file_path(item.file_url))
		if extraction.error:
			# Unreadable (scan, encrypted, unsupported): kept for manual review
			_set_item(item_name, status="Needs Review", message=extraction.error[:300])
			return
		stem = os.path.splitext(item.file_name or "")[0].replace("_", " ").replace("-", " ").strip()
		contact = extract_contact(extraction.raw_text or extraction.normalized_text, stem or _("Unnamed applicant"))
		if not contact["email"]:
			_set_item(
				item_name, status="Needs Review",
				message=_("No email address found in the CV. Create this applicant manually."),
			)
			return
		existing = frappe.db.get_value(
			"Job Applicant", {"email_id": contact["email"], "job_title": job_opening}, "name"
		)
		if existing:
			_set_item(item_name, status="Duplicate", job_applicant=existing,
				message=_("This candidate already applied to this job opening."))
			return

		applicant = frappe.new_doc("Job Applicant")
		applicant.applicant_name = contact["name"]
		applicant.email_id = contact["email"]
		if contact["phone"]:
			applicant.phone_number = contact["phone"]
		applicant.job_title = job_opening
		applicant.resume_attachment = item.file_url
		applicant.insert(ignore_permissions=True)
		if template:  # set before the commit that releases the screening job; empty means the job opening's own
			frappe.db.set_value("Resume Screening", {"job_applicant": applicant.name}, "template", template)
		# Attach the uploaded file to the applicant it now belongs to
		for file_name in frappe.get_all("File", filters={"file_url": item.file_url}, pluck="name"):
			frappe.db.set_value("File", file_name, {
				"attached_to_doctype": "Job Applicant",
				"attached_to_name": applicant.name,
				"attached_to_field": "resume_attachment",
			})
		_set_item(item_name, status="Created", job_applicant=applicant.name, message=contact["name"][:140])
	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(title="Bulk CV upload failed", message=frappe.get_traceback())
		_set_item(item_name, status="Failed", message=str(e)[:300])
	finally:
		_refresh_batch(batch_name)
		frappe.db.commit()


def requeue_batches() -> None:
	"""Hourly: a batch with files still waiting and no progress for 15 minutes lost its chain (restart, full queue)."""
	cutoff = frappe.utils.add_to_date(frappe.utils.now_datetime(), minutes=-STALE_MINUTES)
	for name in frappe.get_all("Resume Upload Batch", filters={"status": ("in", ("Queued", "Processing")), "modified": ("<", cutoff)}, pluck="name"):
		frappe.db.sql(
			"update `tabResume Upload Batch Item` set status='Queued' where parent=%s and status='Processing'", name
		)
		frappe.db.set_value("Resume Upload Batch", name, "status", "Queued")
		if frappe.db.exists("Resume Upload Batch Item", {"parent": name, "status": "Queued"}):
			_enqueue_next(name)
		else:
			_refresh_batch(name)

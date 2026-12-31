# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Alur otomatisasi Resume Screening, hooks Job Applicant, dan background job.
"""

from __future__ import annotations

import json
import math
import os
from typing import Any

import frappe
from frappe import _

from sentra_ats.scoring.engine import evaluate_resume
from sentra_ats.uploads import starts_like
from sentra_ats.scoring.extract import extract_cv


def resolve_file_path(file_url: str | None) -> str:
	"""Mencari lokasi absolut berkas pada filesystem."""
	if not file_url:
		return ""
	if os.path.isabs(file_url) and os.path.exists(file_url):
		return file_url

	try:
		from frappe.utils.file_manager import get_file_path
		p = get_file_path(file_url)
		if os.path.exists(p):
			return p
	except Exception:
		pass

	clean_url = file_url.lstrip("/")
	p1 = frappe.get_site_path(clean_url)
	if os.path.exists(p1):
		return p1
	p2 = frappe.get_site_path("public", clean_url)
	if os.path.exists(p2):
		return p2
	return p1


RULE_TABLES = {
	"metric_weights": ("metric", "weight", "enabled"),
	"score_labels": ("label_type", "score_from", "score_to", "label", "indicator", "description"),
	"penalty_rules": ("rule", "enabled", "points", "threshold", "secondary_threshold"),
	"custom_rules": ("label", "enabled", "section", "operator", "value", "count", "effect", "points"),
	"knockout_rules": ("condition", "enabled", "value", "match", "action", "cap_score", "description"),
}


def build_criteria(job_opening_name: str | None, applicant_name: str = "", city: str = "") -> dict[str, Any]:
	"""Job Opening criteria the metrics score against."""
	criteria: dict[str, Any] = {"applicant_name": applicant_name, "city": city}
	if job_opening_name and frappe.db.exists("Job Opening", job_opening_name):
		jo = frappe.get_doc("Job Opening", job_opening_name)
		for field in (
			"min_education", "education_majors", "min_years_experience", "relevant_titles",
			"required_skills", "preferred_skills", "certification_keywords",
		):
			criteria[field] = jo.get(field)
	return criteria


def template_config(template) -> dict[str, Any]:
	"""Plain-dict rules of a Resume Screening Template, as evaluate_resume expects them."""
	config: dict[str, Any] = {
		"min_score_to_pass": template.min_score_to_pass,
		"pass_description": template.pass_description,
		"fail_description": template.fail_description,
		"allowed_languages": template.get("allowed_languages") or "",
	}
	for table, fields in RULE_TABLES.items():
		config[table] = [{f: row.get(f) for f in fields} for row in (template.get(table) or [])]
	return config


def apply_result_to_screening(screening, result: dict[str, Any]) -> None:
	"""Copy an evaluate_resume result onto a Resume Screening document (not saved)."""
	screening.status = result["status"]
	screening.error = result["error"] if result["status"] != "Done" else None
	screening.resume_text = result["resume_text"]
	for field in (
		"base_score", "penalty_points", "total_score", "passed", "needs_hr_review", "result_label",
		"result_description", "result_indicator", "confidence", "confidence_reason", "detected_language",
		"review_reason", "message_data",
	):
		screening.set(field, result.get(field))
	if result.get("experience_level"):
		screening.experience_level = result["experience_level"]
	screening.set("results", [])
	for r in result["results"]:
		screening.append("results", r)
	screening.set("rule_results", [])
	for r in result["rule_results"]:
		screening.append("rule_results", r)


def get_template_for_job(job_opening_name: str | None) -> str | None:
	"""Memilih template screening berdasarkan prioritas:
	1. Job Opening.screening_template
	2. Template aktif yang memuat Designation lowongan
	"""
	if not job_opening_name:
		return None

	jo = frappe.get_doc("Job Opening", job_opening_name)
	if jo.get("screening_template"):
		return jo.screening_template

	return template_for_designation(jo.designation)


def template_for_designation(designation: str | None) -> str | None:
	"""The newest enabled template that lists this designation."""
	if not designation:
		return None
	matched = frappe.db.sql(
		"""
		SELECT parent
		FROM `tabResume Screening Template Role`
		WHERE designation = %s
		  AND parent IN (SELECT name FROM `tabResume Screening Template` WHERE enabled = 1)
		ORDER BY modified DESC
		LIMIT 1
		""",
		(designation,),
	)
	return matched[0][0] if matched else None


def check_resume_size(file_url: str | None) -> None:
	"""Reject a CV larger than Resume Screening Settings allows (0 means no limit). ATS uploads only."""
	limit = int(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb") or 0)
	if not file_url or limit <= 0:
		return
	row = frappe.db.get_value("File", {"file_url": file_url}, ["file_name", "file_size"], as_dict=True)
	if row and (row.file_size or 0) > limit * 1024 * 1024:
		size = math.ceil(row.file_size / (1024 * 1024) * 10) / 10
		frappe.throw(_("File {0} is {1} MB. CV files may be at most {2} MB.").format(row.file_name, size, limit))


def check_resume_content(file_url: str | None) -> None:
	"""Reject a file whose content does not match its extension, before it becomes an empty queued screening."""
	path = resolve_file_path(file_url)
	if not path or not os.path.isfile(path):
		return
	with open(path, "rb") as f:
		head = f.read(8)
	if not starts_like(os.path.splitext(path)[1], head):
		frappe.throw(_("The CV file is damaged or is not a real PDF or Word document. Please upload it again."), title=_("Invalid CV file"))


def validate_job_applicant(doc, method=None):
	"""Only a new or replaced CV is checked, so older applicants can still be saved."""
	if doc.get("resume_attachment") and (doc.is_new() or doc.has_value_changed("resume_attachment")):
		check_resume_size(doc.resume_attachment)
		check_resume_content(doc.resume_attachment)


def on_job_applicant_insert(doc, method=None):
	"""Hook saat Job Applicant baru dibuat."""
	# Set tahap awal New Applied
	if not doc.get("recruitment_stage"):
		doc.db_set("recruitment_stage", "New Applied")

	# Jika pelamar mendaftar dari web /jobs, beri source 'Website' bila belum diisi
	if not doc.get("source"):
		doc.db_set("source", "Website")

	trigger_screening_if_eligible(doc)


def on_job_applicant_update(doc, method=None):
	"""Hook saat Job Applicant diubah."""
	# Jika status pelamar diubah menjadi Rejected, pindahkan stage ke Rejected
	if doc.status == "Rejected" and doc.get("recruitment_stage") != "Rejected":
		doc.db_set("recruitment_stage", "Rejected")

	if doc.get("resume_link") and doc.has_value_changed("resume_link"):
		# Interviews copy the link when they are made; one added later must reach the open ones too
		frappe.db.set_value("Interview", {"job_applicant": doc.name, "docstatus": 0, "resume_link": ("is", "not set")},
			"resume_link", doc.resume_link)

	trigger_screening_if_eligible(doc)


def trigger_screening_if_eligible(doc):
	"""Memicu pembuatan dan penilaian Resume Screening jika resume terisi."""
	if not doc.get("resume_attachment"):
		return

	# Periksa pengaturan Resume Screening
	try:
		settings = frappe.get_single("Resume Screening Settings")
	except Exception:
		return

	if not settings.enabled or not settings.auto_screen:
		return

	# Periksa apakah sudah ada dokumen Resume Screening
	existing_name = frappe.db.get_value(
		"Resume Screening",
		{"job_applicant": doc.name},
		"name",
	)

	if existing_name:
		screening = frappe.get_doc("Resume Screening", existing_name)
		# Jika berkas resume sama dan status sudah Done/Screening, jangan proses ulang
		if screening.resume_file == doc.resume_attachment and screening.status in ("Done", "Screening"):
			return
		screening.resume_file = doc.resume_attachment
		screening.status = "Queued"
		screening.save(ignore_permissions=True)
	else:
		screening = frappe.new_doc("Resume Screening")
		screening.job_applicant = doc.name
		screening.resume_file = doc.resume_attachment
		screening.status = "Queued"
		screening.flags.queued_by_caller = True
		screening.insert(ignore_permissions=True)

	enqueue_screening(screening.name, doc.name)


def enqueue_screening(screening_name: str, applicant: str) -> None:
	frappe.db.set_value("Job Applicant", applicant, {"resume_screening": screening_name, "screening_status": "Queued"})
	advance_stage(applicant, "Screening")  # as soon as it is screened, whatever the outcome

	# Masukkan ke background queue long
	frappe.enqueue(
		"sentra_ats.scoring.workflow.process_resume_screening",
		queue="long",
		enqueue_after_commit=True,  # the worker must find the saved document, or the job ends silently
		screening_name=screening_name,
	)


def process_resume_screening(screening_name: str):
	"""Background job pemrosesan skrining resume. A crash leaves a reason on the document, never a silent Queued."""
	try:
		from sentra_ats.scoring import throttle

		throttle.wait_for_turn()
		with throttle.one_cv_at_a_time():
			_process_resume_screening(screening_name)
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"Resume screening failed: {screening_name}")
		fail_screening(screening_name, _("The CV could not be screened. Check that the file is a readable PDF or Word document, then screen again."))


def fail_screening(screening_name: str, reason: str) -> None:
	if not frappe.db.exists("Resume Screening", screening_name):
		return
	frappe.db.set_value("Resume Screening", screening_name, {"status": "Failed", "error": reason, "result_label": _("Failed"),
		"result_description": reason, "result_indicator": "red"})
	applicant = frappe.db.get_value("Resume Screening", screening_name, "job_applicant")
	if applicant:
		frappe.db.set_value("Job Applicant", applicant, "screening_status", "Failed")
	frappe.db.commit()


def requeue_stale():
	"""Hourly: a screening still Queued after 15 minutes lost its job (restart, full queue), so it is queued again."""
	cutoff = frappe.utils.add_to_date(frappe.utils.now_datetime(), minutes=-15)
	for name in frappe.get_all("Resume Screening", filters={"status": "Queued", "modified": ("<", cutoff), "resume_file": ("is", "set")}, pluck="name"):
		frappe.enqueue("sentra_ats.scoring.workflow.process_resume_screening", queue="long", screening_name=name)
		frappe.db.set_value("Resume Screening", name, "modified", frappe.utils.now_datetime(), update_modified=False)
	for name in frappe.get_all("Resume Screening", filters={"status": "Queued", "modified": ("<", cutoff), "resume_file": ("is", "not set")}, pluck="name"):
		fail_screening(name, _("The applicant's CV is not attached."))


def _process_resume_screening(screening_name: str):
	if not frappe.db.exists("Resume Screening", screening_name):
		return

	screening = frappe.get_doc("Resume Screening", screening_name)
	applicant = frappe.get_doc("Job Applicant", screening.job_applicant)
	settings = frappe.get_single("Resume Screening Settings")

	# 1. Tentukan template
	template_name = screening.template or get_template_for_job(applicant.job_title)
	if not template_name:
		screening.status = "Failed"
		screening.error = _("No screening template configured for this position.")
		screening.result_label = _("Failed")
		screening.result_description = _("No screening template configured for this position.")
		screening.result_indicator = "red"
		screening.save(ignore_permissions=True)
		applicant.db_set("screening_status", "Failed")
		return

	screening.template = template_name
	screening.status = "Screening"
	screening.save(ignore_permissions=True)
	applicant.db_set("screening_status", "Screening")

	template = frappe.get_doc("Resume Screening Template", template_name)

	# 2. Siapkan kriteria dari Job Opening
	criteria = build_criteria(applicant.job_title, applicant.applicant_name, applicant.get("city") or "")

	# Snapshot of the criteria and the full template rules (version = template modified time)
	config = template_config(template)
	screening.template_version = str(template.modified)
	screening.criteria_snapshot = frappe.as_json({
		"criteria": criteria,
		"template": template_name,
		"template_version": str(template.modified),
		"rules": config,
	})

	# 3. Read the CV and score it with the template (same path as the template simulation)
	file_path = resolve_file_path(screening.resume_file or applicant.resume_attachment)
	extraction = extract_cv(file_path)

	def on_metric_done(metric_name: str, idx: int, total: int) -> None:
		frappe.publish_realtime(
			"resume_screening_progress",
			{
				"screening": screening.name,
				"metric": metric_name,
				"metric_status": "Done",
				"progress": int((idx / total) * 100),
				"status": "Screening",
			},
			doctype="Resume Screening",
			docname=screening.name,
		)

	result = evaluate_resume(
		extraction, config, criteria,
		metric_pass_threshold=settings.metric_pass_threshold or 60.0,
		on_metric_done=on_metric_done,
	)
	apply_result_to_screening(screening, result)
	screening.screened_on = frappe.utils.now_datetime()
	screening.save(ignore_permissions=True)

	if result["status"] == "Needs Review":
		applicant.db_set("resume_screening", screening.name)
		applicant.db_set("screening_status", "Needs Review")
		return

	# 6. Salin hasil ke Job Applicant dan stage sudah 'Screening' sejak antre
	applicant.db_set("resume_screening", screening.name)
	applicant.db_set("resume_score", screening.total_score)
	applicant.db_set("screening_status", "Done")

	# Beri tahu form Job Applicant yang sedang terbuka agar memuat ulang sendiri
	frappe.publish_realtime(
		"sentra_ats_screening_finished",
		{"applicant": applicant.name, "score": screening.total_score},
		doctype="Job Applicant",
		docname=applicant.name,
	)

	# Publish complete realtime event
	frappe.publish_realtime(
		"resume_screening_progress",
		{
			"screening": screening.name,
			"progress": 100,
			"status": "Done",
			"total_score": screening.total_score,
			"result_label": screening.result_label,
		},
		doctype="Resume Screening",
		docname=screening.name,
	)

	# 7. Notification Log ke pembuat lowongan
	if applicant.job_title:
		jo_owner = frappe.db.get_value("Job Opening", applicant.job_title, "owner")
		if jo_owner and jo_owner != "Administrator":
			try:
				notif = frappe.new_doc("Notification Log")
				notif.for_user = jo_owner
				notif.from_user = "Administrator"
				notif.subject = _("Resume screening completed: {0} ({1} points)").format(
					applicant.applicant_name, screening.total_score
				)
				notif.type = "Alert"
				notif.document_type = "Resume Screening"
				notif.document_name = screening.name
				notif.insert(ignore_permissions=True)
			except Exception:
				pass


@frappe.whitelist()
def rescreen(screening_name: str) -> dict[str, Any]:
	"""Aksi 'Screen Ulang' di form Resume Screening."""
	if not frappe.db.exists("Resume Screening", screening_name):
		frappe.throw(_("Resume Screening document {0} not found.").format(screening_name))

	frappe.has_permission("Resume Screening", "write", screening_name, throw=True)
	screening = frappe.get_doc("Resume Screening", screening_name)
	screening.status = "Queued"
	screening.save()

	frappe.enqueue(
		"sentra_ats.scoring.workflow.process_resume_screening",
		queue="long",
		enqueue_after_commit=True,  # the worker must find the saved document, or the job ends silently
		screening_name=screening.name,
	)
	return {"status": "Queued", "name": screening.name}


@frappe.whitelist()
def bulk_rescreen(applicant_names: list[str] | str) -> dict[str, Any]:
	"""Aksi massal 'Screen Ulang' dari list Job Applicant."""
	if isinstance(applicant_names, str):
		applicant_names = json.loads(applicant_names)

	queued = []
	for app_name in applicant_names:
		screening_name = frappe.db.get_value("Resume Screening", {"job_applicant": app_name}, "name")
		if screening_name:
			rescreen(screening_name)
			queued.append(screening_name)
		else:
			frappe.has_permission("Job Applicant", "write", app_name, throw=True)
			app_doc = frappe.get_doc("Job Applicant", app_name)
			trigger_screening_if_eligible(app_doc)
			queued.append(app_name)

	return {"message": _("{0} applicants scheduled for rescreening.").format(len(queued)), "count": len(queued)}


@frappe.whitelist()
def rescreen_applicant(applicant_name: str) -> dict[str, Any]:
	"""Aksi 'Screen Ulang' langsung dari form Job Applicant."""
	if not frappe.db.exists("Job Applicant", applicant_name):
		frappe.throw(_("Applicant {0} not found.").format(applicant_name))
	frappe.has_permission("Job Applicant", "write", applicant_name, throw=True)

	screening_name = frappe.db.get_value("Resume Screening", {"job_applicant": applicant_name}, "name")
	if screening_name:
		return rescreen(screening_name)
	else:
		app_doc = frappe.get_doc("Job Applicant", applicant_name)
		trigger_screening_if_eligible(app_doc)
		return {"status": "Queued", "applicant": applicant_name}


def validate_interview(doc, method=None):
	"""Validasi sebelum Interview disimpan:
	Jika pelamar memiliki berkas Background Check, hr_conclusion wajib diisi terlebih dahulu.
	"""
	if not doc.get("job_applicant"):
		return

	# Prioritaskan BGC yang terhubung langsung di Job Applicant
	bgc_name = frappe.db.get_value("Job Applicant", doc.job_applicant, "background_check")
	if not bgc_name:
		# Jika belum ditautkan di field, cari BGC aktif terbaru
		bgc_records = frappe.get_all(
			"Background Check",
			filters={"job_applicant": doc.job_applicant, "consent_status": ["!=", "Withdrawn"]},
			fields=["name"],
			order_by="creation desc",
			limit=1,
		)
		if bgc_records:
			bgc_name = bgc_records[0].name

	if bgc_name:
		bgc = frappe.db.get_value(
			"Background Check",
			bgc_name,
			["name", "hr_conclusion", "status", "consent_status"],
			as_dict=True,
		)
		if bgc and bgc.consent_status != "Withdrawn":
			if not bgc.hr_conclusion or not bgc.hr_conclusion.strip():
				frappe.throw(
					_("Interview cannot be created before HR Conclusion (hr_conclusion) is filled on Background Check {0}.").format(bgc.name),
					frappe.ValidationError,
				)


STAGES = ("New Applied", "Screening", "Background Check", "Interview", "Offer", "Hired")


def advance_stage(applicant: str, stage: str) -> None:
	"""A stage only moves forward: saving an old interview after the offer must not pull the applicant back."""
	current = frappe.db.get_value("Job Applicant", applicant, "recruitment_stage")
	if current == "Rejected" and frappe.db.get_value("Job Applicant", applicant, "status") == "Rejected":
		return
	if current in STAGES and STAGES.index(current) >= STAGES.index(stage):
		return
	frappe.db.set_value("Job Applicant", applicant, "recruitment_stage", stage)


def on_interview_update(doc, method=None):
	"""Perpindahan tahap ke Interview saat wawancara dibuat."""
	if doc.get("job_applicant"):
		advance_stage(doc.job_applicant, "Interview")


def grant_interviewer_role(doc, method=None):
	"""Anyone named as an interviewer needs the Interviewer role to open the interview and give feedback."""
	for row in doc.get("interview_details") or []:
		user = row.get("interviewer")
		if user and frappe.db.get_value("User", user, "enabled") and "Interviewer" not in frappe.get_roles(user):
			account = frappe.get_doc("User", user)
			account.flags.ignore_permissions = True  # HR names the interviewer; it must not need the right to edit users
			account.add_roles("Interviewer")


def on_job_offer_update(doc, method=None):
	"""Perpindahan tahap ke Offer saat Job Offer dibuat / Hired saat Accepted."""
	if doc.get("job_applicant"):
		advance_stage(doc.job_applicant, "Hired" if doc.get("status") == "Accepted" else "Offer")

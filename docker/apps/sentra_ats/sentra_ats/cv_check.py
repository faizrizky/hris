# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Public CV check. Anyone can pick a published job opening, enter what the scorer reads (name, email, phone, city,
a CV) and see the score on the same page once the queue has scored it. The candidate also lands in the opening's applicant
list, like a candidate from the careers page. Guests are never trusted: every field and the file are checked here."""

from __future__ import annotations

import os
import re
import secrets
import tempfile
from typing import Any

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, getdate, nowdate, strip_html_tags

from sentra_ats import i18n
from sentra_ats.scoring import intake
from sentra_ats.scoring.workflow import get_template_for_job, trigger_screening_if_eligible

SOURCE = "CV Check Page"
TOKEN_TTL = 24 * 60 * 60
SUBMITS_PER_HOUR = 5  # per IP; a site raises it with `hris_cv_check_submits_per_hour` in site_config
POLLS_PER_10_MIN = 300
NAME_RE = re.compile(r"^[^\W\d_][^\W\d_ .'\-]*(?:[ .'\-]+[^\W\d_][^\W\d_.'\-]*)*\.?$", re.UNICODE)
PHONE_DIGITS = re.compile(r"^(?:\+?62|0)8\d{7,12}$")
CITY_RE = re.compile(r"^[^\W\d_][\w .,'\-]{1,59}$", re.UNICODE)
# What a candidate should know before sending a CV: the rest of the scorer's sheet, in plain words.
GUIDANCE = (
	"Use a text PDF or Word file, not a photo or scan of paper.",
	"Put your name, email, phone number and city at the top.",
	"Use clear headings: Experience, Education, Skills, Certifications.",
	"Write every job with its period, for example January 2021 - March 2023, always in the same format.",
	"Write the skills, degree, major and certifications in the same words as the job description.",
	"Add measurable results (numbers, %, Rp, people, projects) to your experience.",
	"Keep it to a few pages and check spelling.",
)
TIPS = {
	"ATS friendly": "Use one column, standard headings, and put your email and phone number in the text.",
	"Grammar": "Fix repeated words, double spaces and common spelling mistakes.",
	"Date consistency": "Write every period in one format and in order, without overlaps.",
	"Information completeness": "Add the missing contact details and the Experience, Education and Skills sections.",
	"Education relevance": "State your degree level and major in the Education section, in the words of the job description.",
	"Skill relevance": "List the required and preferred skills of this job that you really have.",
	"Experience relevance": "Show the dates and the job titles of your relevant experience.",
	"Achievement relevance": "Add results with numbers: percentages, amounts, team size, projects.",
	"Certification relevance": "List the requested certifications, or leave it out if you have none.",
}


# --- pure helpers (tested without a site) ------------------------------------------------------

def clean_name(value: str | None) -> str | None:
	name = re.sub(r"\s+", " ", strip_html_tags(value or "")).strip()
	return name if 2 <= len(name) <= 60 and NAME_RE.match(name) else None


def clean_phone(value: str | None) -> str | None:
	phone = re.sub(r"[\s\-().]", "", value or "")
	return phone if PHONE_DIGITS.match(phone) else None


def clean_city(value: str | None) -> str | None:
	city = re.sub(r"\s+", " ", strip_html_tags(value or "")).strip()
	return city if CITY_RE.match(city) else None


def clean_email(value: str | None) -> str | None:
	email = (value or "").strip().lower()
	return email if len(email) <= 120 and intake.EMAIL_RE.fullmatch(email) and "\n" not in email else None


def safe_file_name(name: str | None, ext: str) -> str:
	stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(os.path.basename(name or "cv"))[0]).strip("._") or "cv"
	return f"{stem[:60]}{ext}"


def pick_lang(url_lang: str | None, accept_language: str | None) -> str:
	if url_lang in ("id", "en"):
		return url_lang
	for part in (accept_language or "").split(","):
		code = part.split(";")[0].strip().lower()
		if code.startswith("en"):
			return "en"
		if code.startswith("id"):
			return "id"
	return "id"


# --- openings ----------------------------------------------------------------------------------

def _screening_on() -> bool:
	settings = frappe.get_single("Resume Screening Settings")
	return bool(settings.enabled and settings.auto_screen)


def open_jobs() -> list[dict[str, Any]]:
	"""Published, open openings that can be scored: they have a screening template and screening is switched on."""
	if not _screening_on():
		return []
	today = getdate(nowdate())
	rows = frappe.get_all("Job Opening", filters={"publish": 1, "status": "Open"}, fields=["name", "job_title", "department", "designation", "closes_on", "route"], order_by="modified desc", limit=100)
	return [r for r in rows if (not r.closes_on or getdate(r.closes_on) >= today) and get_template_for_job(r.name)]


def job_view(name: str, lang: str) -> dict[str, Any] | None:
	job = next((j for j in open_jobs() if name in (j.name, j.route)), None)
	if not job:
		return None
	doc = frappe.get_doc("Job Opening", job.name)
	template = frappe.get_doc("Resume Screening Template", get_template_for_job(job.name))
	lines = lambda v: [x.strip() for x in re.split(r"[\n,;]+", v or "") if x.strip()]  # noqa: E731
	criteria = [
		(_("Required skills"), lines(doc.get("required_skills"))),
		(_("Preferred skills"), lines(doc.get("preferred_skills"))),
		(_("Minimum education"), [doc.get("min_education")] if doc.get("min_education") else []),
		(_("Education majors"), lines(doc.get("education_majors"))),
		(_("Minimum years of experience"), [f"{doc.min_years_experience:g}"] if doc.get("min_years_experience") else []),
		(_("Relevant job titles"), lines(doc.get("relevant_titles"))),
		(_("Certifications"), lines(doc.get("certification_keywords"))),
	]
	total = sum(r.weight or 0 for r in template.metric_weights if r.enabled) or 1
	return {
		"name": doc.name, "title": doc.job_title, "department": doc.get("department"), "company": doc.get("company"),
		"description": strip_html_tags(doc.get("description") or "")[:1200],
		"criteria": [(label, items) for label, items in criteria if items],
		"weights": [(_(r.metric), round((r.weight or 0) / total * 100)) for r in template.metric_weights if r.enabled and r.weight],
		"pass_score": template.min_score_to_pass,
		"max_mb": cint(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb")) or 5,
	}


# --- submit ------------------------------------------------------------------------------------

def _fail(message: str, code: str = "invalid") -> dict[str, Any]:
	return {"ok": False, "code": code, "message": message}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=lambda: cint(frappe.conf.get("hris_cv_check_submits_per_hour")) or SUBMITS_PER_HOUR, seconds=3600, methods=["POST"])
def submit() -> dict[str, Any]:
	form = frappe.form_dict
	frappe.local.lang = form.get("lang") if form.get("lang") in ("id", "en") else "id"
	if form.get("website"):  # honeypot: only a script fills it
		return _fail(_("Could not send. Please try again."))
	job = job_view(form.get("job") or "", frappe.local.lang)
	if not job:
		return _fail(_("This job opening is not available for CV checks."), "unavailable")
	name, email, phone, city = clean_name(form.get("full_name")), clean_email(form.get("email")), clean_phone(form.get("phone")), clean_city(form.get("city"))
	for ok, message in ((name, _("Enter your full name (letters only).")), (email, _("Enter a valid email address.")),
		(phone, _("Enter a valid Indonesian mobile number, for example 081234567890.")), (city, _("Enter your city or domicile."))):
		if not ok:
			return _fail(message)
	if not cint(form.get("consent")):
		return _fail(_("Please agree to the processing of your data before sending."))
	upload = frappe.request.files.get("cv") if frappe.request else None
	if not upload:
		return _fail(_("Attach your CV (PDF or Word)."))
	if frappe.db.count("Resume Screening", {"status": ("in", ("Queued", "Screening"))}) >= intake.MAX_QUEUED_ITEMS_PER_SITE:
		return _fail(_("We are busy right now. Please try again in a few minutes."), "busy")
	limit = job["max_mb"] * 1024 * 1024
	data = upload.stream.read(limit + 1)
	if len(data) > limit:  # only limit + 1 bytes were read, so the true size is unknown
		return _fail(_("The file is larger than {0} MB.").format(job["max_mb"]))
	ext = os.path.splitext(upload.filename or "")[1].lower()
	problem = intake.file_problem(upload.filename or "", data[:8], len(data), job["max_mb"])
	if not problem:
		with tempfile.TemporaryDirectory() as tmp:
			path = os.path.join(tmp, "cv" + ext)
			with open(path, "wb") as fh:
				fh.write(data)
			problem = intake.structure_problem(path, ext)
	if problem:
		return _fail(_(problem))

	existing = frappe.db.get_value("Job Applicant", {"email_id": email, "job_title": job["name"]}, "name")
	retry = form.get("retry_token")
	if existing and not (retry and frappe.cache.get_value(f"cvcheck:{retry}") == existing):
		return _fail(_("This email has already been sent for this job. To try another CV, use the same browser as before, or contact HR."), "duplicate")
	applicant = frappe.get_doc("Job Applicant", existing) if existing else frappe.new_doc("Job Applicant")
	applicant.applicant_name, applicant.email_id, applicant.phone_number = name, email, phone
	if frappe.get_meta("Job Applicant").has_field("city"):
		applicant.city = city
	if not existing:
		applicant.job_title = job["name"]
		applicant.source = SOURCE
		applicant.insert(ignore_permissions=True)
	else:
		applicant.save(ignore_permissions=True)
	file = frappe.get_doc({"doctype": "File", "file_name": safe_file_name(upload.filename, ext), "content": data, "is_private": 1,
		"attached_to_doctype": "Job Applicant", "attached_to_name": applicant.name, "attached_to_field": "resume_attachment"})
	file.insert(ignore_permissions=True)
	applicant.db_set("resume_attachment", file.file_url)
	applicant.add_comment("Info", _("The candidate agreed to the processing of their data on the CV check page ({0}).").format(frappe.utils.now()))
	trigger_screening_if_eligible(applicant)
	token = secrets.token_urlsafe(18)
	frappe.cache.set_value(f"cvcheck:{token}", applicant.name, expires_in_sec=TOKEN_TTL)
	return {"ok": True, "token": token, "job": job["title"]}


# --- result ------------------------------------------------------------------------------------

@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=POLLS_PER_10_MIN, seconds=600, methods=["POST"])
def status(token: str, lang: str = "id") -> dict[str, Any]:
	"""Progress, then the result. Only the browser that sent the CV holds the token, so nobody else's result is reachable."""
	frappe.local.lang = lang if lang in ("id", "en") else "id"
	applicant = frappe.cache.get_value(f"cvcheck:{token}") if token and len(token) < 80 else None
	if not applicant:
		return {"state": "expired", "message": _("This result is no longer available. Send your CV again.")}
	row = frappe.db.get_value("Resume Screening", {"job_applicant": applicant}, ["name", "status", "creation"], as_dict=True)
	if not row or row.status in ("Queued", "Screening"):
		ahead = frappe.db.count("Resume Screening", {"status": ("in", ("Queued", "Screening")), "creation": ("<", row.creation)}) if row else 0
		return {"state": "waiting", "ahead": ahead}
	doc = frappe.get_doc("Resume Screening", row.name)
	if doc.status != "Done":
		reason = i18n.render(doc.error or doc.review_reason or "", None, frappe.local.lang) or _("Your CV could not be read automatically.")
		return {"state": "review", "message": _("Your CV was received, but it could not be scored automatically. The HR team will read it themselves."), "reason": reason}
	return {"state": "done", "result": describe(doc, frappe.local.lang)}


def describe(doc, lang: str) -> dict[str, Any]:
	threshold = cint(frappe.db.get_single_value("Resume Screening Settings", "metric_pass_threshold")) or 60
	metrics = []
	for r in doc.results:
		if not r.applicable or not r.weight:  # a criterion the template does not count is not shown as a score
			continue
		metrics.append({"metric": _(r.metric), "score": round(r.score or 0), "weight": round(r.weight or 0), "ok": (r.score or 0) >= threshold,
			"reason": i18n.render(r.reason_template, r.reason_params, lang) or r.reason or "", "tip": "" if (r.score or 0) >= threshold else _(TIPS.get(r.metric, ""))})
	penalties = [{"rule": _(r.rule), "points": r.points, "reason": i18n.render(r.reason_template, r.reason_params, lang) or r.reason or ""}
		for r in doc.rule_results if r.triggered]
	return {
		"total": round(doc.total_score or 0), "label": doc.result_label, "description": doc.result_description, "indicator": doc.result_indicator or "blue",
		"passed": bool(doc.passed), "metrics": metrics, "penalties": penalties,
		"notes": [_(x) for x in (doc.review_reason or "").split("\n") if x.strip()],
	}

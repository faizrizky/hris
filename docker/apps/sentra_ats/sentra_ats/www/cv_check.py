# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint

from sentra_ats import cv_check

no_cache = 1


def get_context(context):
	context.no_breadcrumbs = True
	request = getattr(frappe.local, "request", None)
	lang = cv_check.pick_lang(frappe.form_dict.get("lang"), request.headers.get("Accept-Language") if request else None)
	frappe.local.lang = lang
	context.lang = lang
	context.guidance = [_(x) for x in cv_check.GUIDANCE]
	wanted = frappe.form_dict.get("job")
	context.job = cv_check.job_view(wanted, lang) if wanted else None
	if wanted and not context.job:
		context.error = _("This job opening is not available for CV checks.")
	context.custom = not wanted
	context.jobs = [] if wanted else cv_check.open_jobs()
	context.educations = cv_check.EDUCATION
	context.max_mb = cint(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb")) or 5
	context.job_param = wanted or ""
	context.js_text = frappe.as_json({
		"sending": _("Sending your CV..."), "waiting": _("Waiting in line to be read. CVs before yours: {0}"), "reading": _("Reading your CV..."),
		"error": _("Something went wrong. Please try again."), "limit": _("Too many attempts from your connection. Please try again later."), "retry": _("Try another CV"), "score": _("Score"), "of": _("of 100"),
		"pass": _("Minimum to pass"), "details": _("Score per criterion"), "missing": _("Skills not found in your CV"), "total": _("Total score"), "passmark": _("Pass mark {0}"), "n_ok": _("Passed"), "n_todo": _("Needs work"),
		"msg_pass": _("Your score is above the pass mark."), "msg_fail": _("Your score is below the pass mark. Complete the items marked."), "sub": _("Compare your CV with this job."),
	})

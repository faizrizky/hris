# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _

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
	context.jobs = [] if wanted else cv_check.open_jobs()
	context.job_param = wanted or ""
	context.js_text = frappe.as_json({
		"sending": _("Sending your CV..."), "waiting": _("Waiting in line to be read. CVs before yours: {0}"), "reading": _("Reading your CV..."),
		"error": _("Something went wrong. Please try again."), "limit": _("Too many attempts from your connection. Please try again later."), "retry": _("Try another CV"), "score": _("Score"), "of": _("of 100"),
		"pass": _("Minimum to pass"), "details": _("Score per criterion"), "penalties": _("Deductions"), "notes": _("Notes"),
		"tip": _("How to improve"), "weight": _("weight"), "done_note": _("Your details and CV were also saved in the applicant list of this job. The HR team makes the final decision; this score is only a guide."),
	})

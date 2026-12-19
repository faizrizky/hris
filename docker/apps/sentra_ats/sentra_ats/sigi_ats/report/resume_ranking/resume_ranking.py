# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Candidates of one Job Opening ranked by screening score, with the score of every criterion side by side."""

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	if not filters.get("job_opening"):
		return _columns([]), []

	conditions = {"job_opening": filters["job_opening"], "status": "Done"}
	if filters.get("min_score"):
		conditions["total_score"] = (">=", float(filters["min_score"]))
	screenings = frappe.get_list(
		"Resume Screening",
		filters=conditions,
		fields=["name", "job_applicant", "applicant_name", "total_score", "result_label", "experience_level", "needs_hr_review"],
		order_by="total_score desc, applicant_name asc",
		limit_page_length=0,
	)
	scores = {}
	metrics = []
	if screenings:
		for r in frappe.get_all(
			"Resume Screening Result",
			filters={"parent": ("in", [s.name for s in screenings]), "parenttype": "Resume Screening"},
			fields=["parent", "metric", "score", "applicable"],
			order_by="idx asc",
			limit_page_length=0,
		):
			if r.metric not in metrics:
				metrics.append(r.metric)
			scores.setdefault(r.parent, {})[r.metric] = r.score if r.applicable else None

	rows = []
	for rank, s in enumerate(screenings, start=1):
		row = {
			"rank": rank,
			"screening": s.name,
			"applicant_name": s.applicant_name,
			"total_score": s.total_score,
			"result_label": _(s.result_label or ""),
			"experience_level": _(s.experience_level or ""),
			"needs_hr_review": _("Yes") if s.needs_hr_review else "",
		}
		for i, m in enumerate(metrics):
			row[f"m{i}"] = scores.get(s.name, {}).get(m)
		rows.append(row)
	return _columns(metrics), rows


def _columns(metrics):
	cols = [
		{"fieldname": "rank", "label": _("Rank"), "fieldtype": "Int", "width": 60},
		{"fieldname": "screening", "label": _("Resume Screening"), "fieldtype": "Link", "options": "Resume Screening", "width": 150},
		{"fieldname": "applicant_name", "label": _("Applicant"), "fieldtype": "Data", "width": 180},
		{"fieldname": "total_score", "label": _("Total Score"), "fieldtype": "Float", "precision": 0, "width": 100},
		{"fieldname": "result_label", "label": _("Result"), "fieldtype": "Data", "width": 140},
		{"fieldname": "experience_level", "label": _("Experience Level"), "fieldtype": "Data", "width": 130},
		{"fieldname": "needs_hr_review", "label": _("Needs HR review"), "fieldtype": "Data", "width": 110},
	]
	for i, m in enumerate(metrics):
		cols.append({"fieldname": f"m{i}", "label": _(m), "fieldtype": "Float", "precision": 0, "width": 110})
	return cols

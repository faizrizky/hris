# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""The job form page (/job-form): one short form that saves a Job Opening, for a company that uses only Sigi ATS. Signed-in
users only, with their own rights. The fields are checked by the same rules as the Check your Resume page."""

from typing import Any

import frappe
from frappe import _

from sentra_ats.cv_check import clean_job, description_html


def _start(lang: str) -> None:
	frappe.local.lang = lang if lang in ("id", "en") else "id"
	frappe.has_permission("Job Opening", "create", throw=True)


def _templates() -> list[str]:
	return frappe.get_list("Resume Screening Template", filters={"enabled": 1}, pluck="name", order_by="creation asc", limit=0)


def _companies() -> list[str]:
	return frappe.get_list("Company", pluck="name", order_by="name asc", limit=0)


@frappe.whitelist(methods=["GET"])
def options(lang: str = "id") -> dict[str, Any]:
	"""What the page needs to draw its choices, plus the token its save request must carry."""
	_start(lang)
	companies = _companies()
	default = frappe.defaults.get_user_default("Company")
	return {"templates": _templates(), "companies": companies, "company": default if default in companies else (companies or [""])[0],
		"designations": frappe.get_all("Designation", pluck="name", order_by="name asc", limit=500), "csrf_token": frappe.sessions.get_csrf_token()}


def designation_for(title: str) -> str:
	"""Job Opening needs a designation: the one with this name (MariaDB ignores case), or a new one."""
	found = frappe.db.get_value("Designation", {"name": title}, "name")
	return found or frappe.get_doc({"doctype": "Designation", "designation_name": title}).insert(ignore_permissions=True).name


@frappe.whitelist(methods=["POST"])
def save() -> dict[str, Any]:
	form = frappe.form_dict
	_start(form.get("lang"))
	job, problem = clean_job(form)
	if problem:
		return {"ok": False, "message": problem}
	if form.get("screening_template") not in _templates():
		return {"ok": False, "message": _("Choose a screening template.")}
	if form.get("company") not in _companies():
		return {"ok": False, "message": _("Choose a company.")}
	opening = frappe.new_doc("Job Opening")
	opening.update({**job, "description": description_html(job["description"]), "status": "Open", "company": form.get("company"),
		"screening_template": form.get("screening_template"), "designation": designation_for(job["job_title"])})
	opening.insert()
	return {"ok": True, "name": opening.name, "title": opening.job_title}

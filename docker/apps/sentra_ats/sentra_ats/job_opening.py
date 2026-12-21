"""Frappe HR builds a Job Opening's web address from the company and the title, so a second opening with the same title
failed with "Route must be unique". The address gets a numeric suffix instead. The address also follows the title until
the opening is saved, and an opening without a screening template gets the one of its designation or a notice."""

import frappe
from frappe import _


def free_route(route, taken):
	candidate, n = route, 2
	while candidate in taken:
		candidate, n = f"{route}-{n}", n + 1
	return candidate


def auto_route(company, title):
	return f"jobs/{frappe.scrub(company)}/{frappe.scrub(title).replace('_', '-')}"


def validate(doc, method=None):
	if doc.is_new() and doc.get("company") and doc.get("job_title"):
		doc.route = auto_route(doc.company, doc.job_title)  # the form fills it from the first title it saw
	if doc.get("route"):
		taken = set(frappe.get_all("Job Opening", filters={"route": ("like", f"{doc.route}%"), "name": ("!=", doc.name)}, pluck="route"))
		doc.route = free_route(doc.route, taken)
	if not doc.get("screening_template"):
		from sentra_ats.scoring.workflow import template_for_designation

		template = template_for_designation(doc.get("designation"))
		if template:
			doc.screening_template = template
		else:
			frappe.msgprint(_("This job opening has no screening template, so uploaded CVs cannot be scored. Choose one under Screening Criteria."),
				alert=True, indicator="orange")

"""Frappe HR builds a Job Opening's web address from the company and the title, so a second opening with the same title
failed with "Route must be unique". The address gets a numeric suffix instead."""

import frappe


def free_route(route, taken):
	candidate, n = route, 2
	while candidate in taken:
		candidate, n = f"{route}-{n}", n + 1
	return candidate


def validate(doc, method=None):
	if not doc.get("route"):
		return
	taken = set(frappe.get_all("Job Opening", filters={"route": ("like", f"{doc.route}%"), "name": ("!=", doc.name)}, pluck="route"))
	doc.route = free_route(doc.route, taken)

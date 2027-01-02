import frappe


def execute():
	"""Templates created before the Grammar red flag default was raised still take off 3 points; now 10."""
	frappe.db.set_value("Resume Screening Penalty Rule", {"rule": "Grammar", "points": 3}, "points", 10)

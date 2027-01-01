# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

import json
import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
	"Job Opening": [
		{
			"fieldname": "screening_criteria_section",
			"label": "Screening Criteria",
			"fieldtype": "Section Break",
			"insert_after": "description",
			"collapsible": 0,
		},
		{
			"fieldname": "screening_template",
			"label": "Screening Template",
			"fieldtype": "Link",
			"options": "Resume Screening Template",
			"insert_after": "screening_criteria_section",
		},
		{
			"fieldname": "min_education",
			"label": "Minimum Education",
			"fieldtype": "Select",
			"options": "\nSMA/SMK\nD3\nD4/S1\nS2\nS3",
			"insert_after": "screening_template",
		},
		{
			"fieldname": "education_majors",
			"label": "Education Majors",
			"fieldtype": "Small Text",
			"description": "Separate with comma or new line",
			"insert_after": "min_education",
		},
		{
			"fieldname": "min_years_experience",
			"label": "Minimum Experience (Years)",
			"fieldtype": "Float",
			"insert_after": "education_majors",
		},
		{
			"fieldname": "relevant_titles",
			"label": "Relevant Job Titles",
			"fieldtype": "Small Text",
			"description": "Separate with comma or new line",
			"insert_after": "min_years_experience",
		},
		{
			"fieldname": "column_break_screening",
			"fieldtype": "Column Break",
			"insert_after": "relevant_titles",
		},
		{
			"fieldname": "required_skills",
			"label": "Required Skills",
			"fieldtype": "Small Text",
			"description": "One skill per line",
			"insert_after": "column_break_screening",
		},
		{
			"fieldname": "preferred_skills",
			"label": "Preferred Skills",
			"fieldtype": "Small Text",
			"description": "One skill per line",
			"insert_after": "required_skills",
		},
		{
			"fieldname": "certification_keywords",
			"label": "Certification Keywords",
			"fieldtype": "Small Text",
			"description": "One keyword per line",
			"insert_after": "preferred_skills",
		},
	],
	"Job Applicant": [
		{
			"fieldname": "recruitment_stage",
			"label": "Recruitment Stage",
			"fieldtype": "Select",
			"options": "New Applied\nScreening\nBackground Check\nInterview\nOffer\nHired\nRejected",
			"default": "New Applied",
			"insert_after": "status",
			"in_standard_filter": 1,
			"in_list_view": 1,
		},
		{
			"fieldname": "city",
			"label": "City / Region",
			"fieldtype": "Data",
			"insert_after": "country",
		},
		{
			"fieldname": "address",
			"label": "Address",
			"fieldtype": "Data",
			"insert_after": "city",
		},
		{
			"fieldname": "postal_code",
			"label": "Postal Code",
			"fieldtype": "Data",
			"insert_after": "address",
		},
		{
			"fieldname": "column_break_screening",
			"fieldtype": "Column Break",
			"insert_after": "resume_attachment",
		},
		{
			"fieldname": "section_break_cover",
			"fieldtype": "Section Break",
			"insert_after": "resume_attachment",
		},
		{
			"fieldname": "resume_screening",
			"label": "Resume Screening",
			"fieldtype": "Link",
			"options": "Resume Screening",
			"read_only": 1,
			"insert_after": "resume_attachment",
		},
		{
			"fieldname": "resume_score",
			"label": "Resume Score",
			"fieldtype": "Float",
			"read_only": 1,
			"insert_after": "resume_screening",
			"in_list_view": 1,
		},
		{
			"fieldname": "screening_status",
			"label": "Screening Status",
			"fieldtype": "Select",
			"options": "\nQueued\nScreening\nDone\nNeeds Review\nFailed",
			"read_only": 1,
			"insert_after": "resume_score",
			"in_list_view": 1,
		},
		{
			"fieldname": "bgc_risk_level",
			"label": "BGC Risk Level",
			"fieldtype": "Select",
			"options": "\nLow\nMedium\nHigh\nNeeds verification",
			"read_only": 1,
			"insert_after": "screening_status",
			"in_list_view": 1,
		},
		{
			"fieldname": "bgc_conclusion",
			"label": "BGC Conclusion",
			"fieldtype": "Small Text",
			"read_only": 1,
			"insert_after": "bgc_risk_level",
		},
		{
			"fieldname": "background_check",
			"label": "Background Check",
			"fieldtype": "Link",
			"options": "Background Check",
			"read_only": 1,
			"insert_after": "bgc_conclusion",
		},
	],
}


BANK_FIELDS = {
	"Employee": [
		{"fieldname": "custom_bank_account", "label": "Bank Account", "fieldtype": "Link", "options": "Bank Account",
			"insert_after": "bank_details_section", "depends_on": "eval:doc.salary_mode == 'Bank'"},
		{"fieldname": "custom_ba_account_name", "label": "Account Name", "fieldtype": "Data", "read_only": 1,
			"fetch_from": "custom_bank_account.account_name", "insert_after": "custom_bank_account"},
		{"fieldname": "custom_ba_bank", "label": "Bank", "fieldtype": "Data", "read_only": 1,
			"fetch_from": "custom_bank_account.bank", "insert_after": "custom_ba_account_name"},
		{"fieldname": "custom_ba_column", "fieldtype": "Column Break", "insert_after": "custom_ba_bank"},
		{"fieldname": "custom_ba_account_no", "label": "Bank Account No", "fieldtype": "Data", "read_only": 1,
			"fetch_from": "custom_bank_account.bank_account_no", "insert_after": "custom_ba_column"},
		{"fieldname": "custom_ba_iban", "label": "IBAN", "fieldtype": "Data", "read_only": 1,
			"fetch_from": "custom_bank_account.iban", "insert_after": "custom_ba_account_no"},
		{"fieldname": "custom_ba_branch_code", "label": "Branch Code", "fieldtype": "Data", "read_only": 1,
			"fetch_from": "custom_bank_account.branch_code", "insert_after": "custom_ba_iban"},
	]
}


def setup_custom_fields():
	create_custom_fields(CUSTOM_FIELDS, update=True)
	# The "Skills & Certifications" heading is gone; create_custom_fields never removes a field.
	frappe.delete_doc_if_exists("Custom Field", "Job Opening-section_break_skills")
	create_custom_fields(BANK_FIELDS, update=True)
	create_custom_fields(
		{"User": [{"fieldname": "custom_menu_color", "label": "Menu Color", "fieldtype": "Data", "insert_after": "desk_theme", "hidden": 1, "no_copy": 1}]},
		update=True,
	)
	from sentra_ats.bank import setup_bank_account_access

	setup_bank_account_access()
	setup_job_applicant_layout()
	setup_exit_reference()
	setup_transfer_fields()


def setup_exit_reference():
	"""Exit interview reference taken from the employee's separation only (see offboarding.link_separation)."""
	if not frappe.db.exists("DocType", "Exit Interview"):
		return
	create_custom_fields({"Exit Interview": [
		{"fieldname": "custom_separation_doctype", "label": "Reference Document Type", "fieldtype": "Data",
			"default": "Employee Separation", "read_only": 1, "no_copy": 1, "insert_after": "reference_document_name"},
		{"fieldname": "custom_separation", "label": "Reference Document Name", "fieldtype": "Link",
			"options": "Employee Separation", "no_copy": 1, "insert_after": "custom_separation_doctype"},
	]}, update=True)


def setup_transfer_fields():
	"""Where the employee sits now, shown next to Company and Department: the property table can change them."""
	if not frappe.db.exists("DocType", "Employee Transfer"):
		return
	create_custom_fields({"Employee Transfer": [
		{"fieldname": "custom_branch", "label": "Branch", "fieldtype": "Link", "options": "Branch",
			"fetch_from": "employee.branch", "read_only": 1, "no_copy": 1, "insert_after": "company"},
		{"fieldname": "custom_designation", "label": "Designation", "fieldtype": "Link", "options": "Designation",
			"fetch_from": "employee.designation", "read_only": 1, "no_copy": 1, "insert_after": "department"},
	]}, update=True)


def setup_retirement_on_exit_tab():
	"""HR reads the retirement date with the other leaving dates, not under Joining."""
	frappe.clear_cache(doctype="Employee")
	names = [f.fieldname for f in frappe.get_meta("Employee").fields]
	if "date_of_retirement" not in names or "relieving_date" not in names:
		return
	names.remove("date_of_retirement")
	names.insert(names.index("relieving_date") + 1, "date_of_retirement")
	frappe.make_property_setter(
		{
			"doctype": "Employee",
			"doctype_or_field": "DocType",
			"property": "field_order",
			"value": json.dumps(names),
			"property_type": "Data",
		}
	)
	frappe.clear_cache(doctype="Employee")


def setup_one_exit_summary():
	"""The interview is written up on Exit Interview; the second summary box on Employee Separation is hidden, not dropped."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	if frappe.get_meta("Employee Separation").has_field("exit_interview"):
		make_property_setter("Employee Separation", "exit_interview", "hidden", 1, "Check")


def setup_shift_location_form():
	"""Shift Location opens in full, and one dropdown picks between searching a place and pasting a Maps link."""
	frappe.clear_cache(doctype="Shift Location")
	if not frappe.get_meta("Shift Location").has_field("search_location"):
		return  # the search box and map come from the seed
	create_custom_fields({"Shift Location": [
		{"fieldname": "location_method", "label": "Find the Location By", "fieldtype": "Select",
			"options": "Search Place\nPaste Google Maps Link", "default": "Search Place",
			"insert_after": "location_name", "no_copy": 1, "print_hide": 1},
		{"fieldname": "maps_link", "label": "Google Maps Link", "fieldtype": "Data", "length": 1000,
			"depends_on": 'eval:doc.location_method=="Paste Google Maps Link"', "insert_after": "location_method",
			"description": "Paste the link copied from Google Maps; the map and coordinates follow.",
			"no_copy": 1, "print_hide": 1},
	]}, update=True)
	names = [f.fieldname for f in frappe.get_meta("Shift Location").fields
		if f.fieldname not in ("location_method", "maps_link")]
	pos = names.index("search_location")
	names[pos:pos] = ["location_method", "maps_link"]
	for field, prop, value, kind in (
		(None, "field_order", json.dumps(names), "Data"),
		(None, "quick_entry", 0, "Check"),
		("search_location", "depends_on", 'eval:doc.location_method!="Paste Google Maps Link"', "Data"),
	):
		frappe.make_property_setter({"doctype": "Shift Location", "doctype_or_field": "DocField" if field else "DocType",
			"fieldname": field, "property": prop, "value": value, "property_type": kind})
	frappe.clear_cache(doctype="Shift Location")


def setup_job_applicant_layout():
	"""Susun bagian Resume di Job Applicant menjadi dua kolom:
	kiri  = Link, Resume Score, Resume Screening
	kanan = Attachment, Screening Status, Background Check
	lalu Cover Letter selebar penuh di bawahnya."""
	frappe.clear_cache(doctype="Job Applicant")
	names = [f.fieldname for f in frappe.get_meta("Job Applicant").fields]
	block = [
		"resume_attachment",
		"resume_preview_html",
		"open_resume_button",
		"resume_score",
		"resume_screening",
		"column_break_screening",
		"resume_link",
		"screening_status",
		"background_check",
		"section_break_cover",
		"cover_letter",
		"bgc_risk_level",
		"bgc_conclusion",
	]
	if "section_break_6" not in names or any(b not in names for b in block):
		return
	names = [n for n in names if n not in block]
	pos = names.index("section_break_6") + 1  # the Resume section
	names[pos:pos] = block
	frappe.make_property_setter(
		{
			"doctype": "Job Applicant",
			"doctype_or_field": "DocType",
			"property": "field_order",
			"value": json.dumps(names),
			"property_type": "Data",
		}
	)
	frappe.clear_cache(doctype="Job Applicant")


def setup_kanban_board():
	"""Membuat Kanban Board 'Recruitment Stages' untuk Job Applicant jika belum ada."""
	if frappe.db.exists("Kanban Board", "Tahap Rekrutmen"):
		if frappe.db.exists("Kanban Board", "Recruitment Stages"):
			frappe.delete_doc("Kanban Board", "Tahap Rekrutmen", force=True)
		else:
			frappe.rename_doc("Kanban Board", "Tahap Rekrutmen", "Recruitment Stages", force=True)

	if not frappe.db.exists("Kanban Board", "Recruitment Stages"):
		kb = frappe.new_doc("Kanban Board")
		kb.kanban_board_name = "Recruitment Stages"
		kb.reference_doctype = "Job Applicant"
		kb.field_name = "recruitment_stage"
		stages = [
			("New Applied", "Gray"),
			("Screening", "Blue"),
			("Background Check", "Orange"),
			("Interview", "Yellow"),
			("Offer", "Purple"),
			("Hired", "Green"),
			("Rejected", "Red"),
		]
		for stage, ind in stages:
			kb.append("columns", {
				"column_name": stage,
				"status": "Active",
				"indicator": ind,
			})
		kb.insert(ignore_permissions=True)


def drop_missing_board(data: str, boards: set) -> str | None:
	"""Saved view settings without a last Kanban board that no longer exists; None if nothing to change."""
	settings = json.loads(data or "{}")
	last = (settings.get("Kanban") or {}).get("last_kanban_board")
	if not last or last in boards:
		return None
	del settings["Kanban"]["last_kanban_board"]
	return json.dumps(settings)


def clear_missing_kanban_pointers():
	"""Frappe opens a user's last board even after it is deleted, leaving the Kanban page unusable."""
	boards = set(frappe.get_all("Kanban Board", pluck="name"))
	rows = frappe.db.sql("select `user`, `doctype`, `data` from `__UserSettings` where `data` like '%%last_kanban_board%%'")
	for user, doctype, data in rows:
		fixed = drop_missing_board(data, boards)
		if fixed:
			frappe.db.sql(
				"update `__UserSettings` set `data`=%s where `user`=%s and `doctype`=%s", (fixed, user, doctype)
			)
			frappe.cache.hdel("_user_settings", f"{doctype}::{user}")


def setup_job_application_form():
	"""HRMS's public form asks for the job title through a method guests may not call, which opens an error popup."""
	script = frappe.db.get_value("Web Form", "job-application", "client_script") or ""
	if '"frappe.client.get_value"' in script:
		script = script.replace('"frappe.client.get_value"', '"sentra_ats.web.job_opening_title"')
		frappe.db.set_value("Web Form", "job-application", "client_script", script)
	# The CV is the attached file; the link is for a portfolio. HRMS's migrate restores its form, so this runs every time.
	for fieldname, values in (("resume_attachment", {"reqd": 1}), ("resume_link", {"label": "Portfolio Link"})):
		row = frappe.db.get_value("Web Form Field", {"parent": "job-application", "fieldname": fieldname})
		if row:
			frappe.db.set_value("Web Form Field", row, values)
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	for dt in ("Job Applicant", "Interview"):
		make_property_setter(dt, "resume_link", "label", "Portfolio Link", "Data")
	make_property_setter("Job Applicant", "resume_attachment", "label", "Resume", "Data")


NUMBER_CARDS = [
	# (name = label, doctype, filters, color)
	("New Applicants", "Job Applicant", [["Job Applicant", "recruitment_stage", "=", "New Applied", False]], "#718096"),
	("Screening Stage", "Job Applicant", [["Job Applicant", "recruitment_stage", "=", "Screening", False]], "#3182ce"),
	("Background Check Stage", "Job Applicant", [["Job Applicant", "recruitment_stage", "=", "Background Check", False]], "#dd6b20"),
	("Interview Stage", "Job Applicant", [["Job Applicant", "recruitment_stage", "=", "Interview", False]], "#38a169"),
	("Offer Stage", "Job Applicant", [["Job Applicant", "recruitment_stage", "=", "Offer", False]], "#805ad5"),
	("Hired", "Job Applicant", [["Job Applicant", "recruitment_stage", "=", "Hired", False]], "#2f855a"),
	("Checks Waiting Consent", "Background Check", [["Background Check", "consent_status", "=", "Pending", False]], "#d69e2e"),
	("High Risk Checks", "Background Check", [["Background Check", "risk_level_auto", "in", ["High", "Tinggi"], False]], "#e53e3e"),
]

DASHBOARD_CHARTS = [
	{
		"chart_name": "Applicants by Stage",
		"chart_type": "Group By",
		"document_type": "Job Applicant",
		"group_by_type": "Count",
		"group_by_based_on": "recruitment_stage",
		"number_of_groups": 0,
		"type": "Bar",
		"color": "#3182ce",
	},
	{
		"chart_name": "Background Check by Risk",
		"chart_type": "Group By",
		"document_type": "Background Check",
		"group_by_type": "Count",
		"group_by_based_on": "risk_level_auto",
		"number_of_groups": 0,
		"type": "Bar",
		"color": "#dd6b20",
	},
	{
		"chart_name": "Applications per Month",
		"chart_type": "Count",
		"document_type": "Job Applicant",
		"based_on": "creation",
		"timeseries": 1,
		"time_interval": "Monthly",
		"timespan": "Last Year",
		"type": "Line",
		"color": "#38a169",
	},
]


def setup_number_cards():
	"""Membuat Number Card metrik rekrutmen (nama kartu = label)."""
	for label, doctype, filters, color in NUMBER_CARDS:
		if frappe.db.exists("Number Card", label):
			continue
		doc = frappe.new_doc("Number Card")
		doc.label = label
		doc.document_type = doctype
		doc.function = "Count"
		doc.filters_json = json.dumps(filters)
		doc.color = color
		doc.is_public = 1
		doc.show_percentage_stats = 1
		doc.stats_time_interval = "Monthly"
		doc.insert(ignore_permissions=True)


def setup_dashboard_charts():
	for c in DASHBOARD_CHARTS:
		if frappe.db.exists("Dashboard Chart", c["chart_name"]):
			# Keep the shipped look in sync (a donut formatted counts as currency)
			frappe.db.set_value("Dashboard Chart", c["chart_name"], {"type": c["type"], "color": c.get("color")}, update_modified=False)
			continue
		doc = frappe.new_doc("Dashboard Chart")
		doc.update({**c, "is_public": 1, "filters_json": "[]", "dynamic_filters_json": "[]"})
		doc.insert(ignore_permissions=True)


def _block(kind: str, data: dict | None = None) -> dict:
	import uuid

	return {"id": uuid.uuid4().hex[:10], "type": kind, "data": data or {}}


def _header(text: str, col: int = 12) -> dict:
	return _block("header", {"text": f'<span class="h4"><b>{text}</b></span>', "col": col})


def setup_rekrutmen_workspace():
	"""Workspace 'Rekrutmen' (modul Sigi ATS): kartu angka, grafik, pintasan, dan kartu tautan.

	Hanya menyentuh workspace milik app ini; workspace 'Recruitment' bawaan HRMS tidak diubah.
	"""
	ws_name = "Rekrutmen"
	if frappe.db.exists("Workspace", ws_name):
		ws = frappe.get_doc("Workspace", ws_name)
	else:
		ws = frappe.new_doc("Workspace")
		ws.name = ws_name
	ws.label = ws_name
	ws.title = ws_name
	ws.module = "Sigi ATS"
	ws.icon = "users"
	ws.public = 1
	ws.is_hidden = 0
	ws.sequence_id = 15

	card_names = [c[0] for c in NUMBER_CARDS if frappe.db.exists("Number Card", c[0])]
	ws.set("number_cards", [])
	for name in card_names:
		ws.append("number_cards", {"number_card_name": name, "label": name})

	chart_names = [c["chart_name"] for c in DASHBOARD_CHARTS if frappe.db.exists("Dashboard Chart", c["chart_name"])]
	ws.set("charts", [])
	for name in chart_names:
		ws.append("charts", {"chart_name": name, "label": name})

	shortcuts = [
		("Job Opening", "Job Opening", "DocType", "Blue", {"status": "Open"}, "{} Open"),
		("Job Applicant", "Job Applicant", "DocType", "Grey", {"status": "Open"}, "{} Open"),
		("Resume Screening", "Resume Screening", "DocType", "Green", {"status": "Needs Review"}, "{} Needs review"),
		("Background Check", "Background Check", "DocType", "Orange", {"status": ["in", ["Waiting Consent", "Queued", "Crawling"]]}, "{} Active"),
		("Interview", "Interview", "DocType", "Yellow", None, None),
		("Job Offer", "Job Offer", "DocType", "Purple", None, None),
		("Crawl Test", "bgc-crawl-test", "Page", "Cyan", None, None),
		("Background Check Settings", "Background Check Settings", "DocType", "Grey", None, None),
	]
	ws.set("shortcuts", [])
	used_shortcuts = []
	for label, link_to, kind, color, stats, fmt in shortcuts:
		if kind == "DocType" and not frappe.db.exists("DocType", link_to):
			continue
		if kind == "Page" and not frappe.db.exists("Page", link_to):
			continue
		row = {"label": label, "link_to": link_to, "type": kind, "color": color}
		if stats:
			row["stats_filter"] = json.dumps(stats)
			row["format"] = fmt
		ws.append("shortcuts", row)
		used_shortcuts.append(label)

	groups = [
		(
			"Rekrutmen",
			[("Job Opening", "DocType"), ("Job Applicant", "DocType"), ("Interview", "DocType"), ("Job Offer", "DocType"),
			 ("Appointment Letter", "DocType"), ("Employee Onboarding", "DocType")],
		),
		(
			"Screening Resume",
			[("Resume Screening", "DocType"), ("Resume Screening Template", "DocType"), ("Resume Screening Settings", "DocType")],
		),
		(
			"Background Check",
			[("Background Check", "DocType"), ("Background Check Finding", "DocType"), ("Background Check Platform", "DocType"),
			 ("Background Check Lexicon", "DocType"), ("Background Check Crawler Account", "DocType"),
			 ("Background Check Settings", "DocType"), ("bgc-crawl-test", "Page")],
		),
	]
	ws.set("links", [])
	card_blocks = []
	for group_label, items in groups:
		ws.append("links", {"type": "Card Break", "label": group_label, "hidden": 0})
		for link_to, kind in items:
			if kind == "DocType" and not frappe.db.exists("DocType", link_to):
				continue
			label = "Crawl Test" if kind == "Page" else link_to
			ws.append("links", {"type": "Link", "label": label, "link_type": kind, "link_to": link_to, "onboard": 0})
		card_blocks.append(_block("card", {"card_name": group_label, "col": 4}))

	content = [_header("Pipeline Rekrutmen")]
	content += [_block("number_card", {"number_card_name": n, "col": 3}) for n in card_names]
	content += [_block("spacer"), _header("Analitik")]
	for i, name in enumerate(chart_names):
		content.append(_block("chart", {"chart_name": name, "col": 6 if i < 2 else 12}))
	content += [_block("spacer"), _header("Pintasan")]
	content += [_block("shortcut", {"shortcut_name": n, "col": 3}) for n in used_shortcuts]
	content += [_block("spacer"), _header("Menu")]
	content += card_blocks
	ws.content = json.dumps(content)
	ws.flags.ignore_permissions = True
	ws.save()


# Blueprint presets: core qualifications carry the score; reading quality metrics (ATS friendly,
# Date consistency, Information completeness) are turned off and only feed "reading confidence".
SCREENING_PRESETS = [
	{
		"template_name": "ATS Preset - Entry-Level",
		"candidate_level": "Entry-Level",
		"weights": {"Skill relevance": 40, "Education relevance": 40, "Experience relevance": 10, "Certification relevance": 10},
		"penalties": {"Job Hopping": False, "No Impact": False, "Grammar": True, "Brevity": True},
	},
	{
		"template_name": "ATS Preset - Junior / Mid",
		"candidate_level": "Junior / Mid",
		"weights": {"Skill relevance": 50, "Experience relevance": 30, "Education relevance": 15, "Certification relevance": 5},
		"penalties": {"Job Hopping": True, "No Impact": True, "Grammar": True, "Brevity": True},
	},
	{
		"template_name": "ATS Preset - Senior / Manager",
		"candidate_level": "Senior / Manager",
		"weights": {"Experience relevance": 40, "Skill relevance": 35, "Education relevance": 15, "Certification relevance": 10},
		"penalties": {"Job Hopping": True, "No Impact": True, "Grammar": True, "Brevity": True},
	},
	{
		"template_name": "ATS Preset - C-Level / Researcher",
		"candidate_level": "C-Level / Researcher",
		"weights": {"Experience relevance": 40, "Skill relevance": 25, "Education relevance": 20, "Certification relevance": 15},
		# Journals and portfolios make long CVs normal at this level
		"penalties": {"Job Hopping": True, "No Impact": True, "Grammar": True, "Brevity": False},
	},
]


def fill_default_tier_descriptions():
	"""Tier labels created before they had a description get the default one (never overwrites text)."""
	from sentra_ats.sigi_ats.doctype.resume_screening_template.resume_screening_template import DEFAULT_TIERS

	for _from, _to, label, _indicator, description in DEFAULT_TIERS:
		frappe.db.sql(
			"""UPDATE `tabResume Screening Score Label` SET description = %s
			WHERE label = %s AND (description IS NULL OR description = '')""",
			(description, label),
		)


def setup_screening_presets():
	"""Ship one ready-to-use template per candidate level (created once; HR edits or clones them)."""
	from sentra_ats.sigi_ats.doctype.resume_screening_template.resume_screening_template import (
		ALL_METRICS,
		DEFAULT_PENALTY_RULES,
	)

	if not frappe.db.exists("DocType", "Resume Screening Template"):
		return
	for preset in SCREENING_PRESETS:
		if frappe.db.exists("Resume Screening Template", preset["template_name"]):
			continue
		doc = frappe.new_doc("Resume Screening Template")
		doc.template_name = preset["template_name"]
		doc.candidate_level = preset["candidate_level"]
		doc.enabled = 1
		doc.min_score_to_pass = 80
		doc.allowed_languages = "id,en"
		doc.hide_penalty_points = 1
		for metric in ALL_METRICS:
			weight = preset["weights"].get(metric, 0)
			doc.append("metric_weights", {"metric": metric, "weight": weight, "enabled": 1 if weight else 0})
		for rule, points, threshold, secondary in DEFAULT_PENALTY_RULES:
			doc.append("penalty_rules", {
				"rule": rule,
				"enabled": 1 if preset["penalties"][rule] else 0,
				"points": points,
				"threshold": threshold,
				"secondary_threshold": secondary,
			})
		doc.insert(ignore_permissions=True)


def setup_roles():
	"""Membuat role 'Background Check Officer' jika belum ada."""
	if not frappe.db.exists("Role", "Background Check Officer"):
		role = frappe.new_doc("Role")
		role.role_name = "Background Check Officer"
		role.desk_access = 1
		role.insert(ignore_permissions=True)


DEFAULT_PLATFORMS = [
	{
		"platform_name": "GitHub",
		"category": "Developer",
		"icon": "github",
		"profile_url_template": "https://github.com/{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "GitHub",
		"requires_social_consent": 0,
		"enabled": 1,
	},
	{
		"platform_name": "LinkedIn",
		"category": "Professional",
		"icon": "linkedin",
		"profile_url_template": "https://www.linkedin.com/in/{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "None",
		"requires_social_consent": 1,
		"login_url": "https://www.linkedin.com/login",
		"session_domains": ".linkedin.com\nlinkedin.com",
		"enabled": 1,
	},
	{
		"platform_name": "Twitter/X",
		"category": "Social",
		"icon": "twitter",
		"profile_url_template": "https://x.com/{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "X",
		"requires_social_consent": 1,
		"enabled": 1,
	},
	{
		"platform_name": "Instagram",
		"category": "Social",
		"icon": "instagram",
		"profile_url_template": "https://www.instagram.com/{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "None",
		"requires_social_consent": 1,
		"login_url": "https://www.instagram.com/accounts/login/",
		"session_domains": ".instagram.com\ninstagram.com",
		"enabled": 1,
	},
	{
		"platform_name": "Facebook",
		"category": "Social",
		"icon": "facebook",
		"profile_url_template": "https://www.facebook.com/{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "None",
		"requires_social_consent": 1,
		"login_url": "https://www.facebook.com/login/",
		"session_domains": ".facebook.com\nfacebook.com",
		"enabled": 1,
	},
	{
		"platform_name": "TikTok",
		"category": "Social",
		"icon": "tiktok",
		"profile_url_template": "https://www.tiktok.com/@{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "None",
		"requires_social_consent": 1,
		"login_url": "https://www.tiktok.com/login",
		"session_domains": ".tiktok.com\ntiktok.com",
		"enabled": 1,
	},
	{
		"platform_name": "Threads",
		"category": "Social",
		"icon": "threads",
		"profile_url_template": "https://www.threads.com/@{username}",
		"check_method": "Status code",
		"check_value": "200",
		"post_api": "None",
		"requires_social_consent": 1,
		"login_url": "https://www.threads.com/login",
		"session_domains": ".threads.com\nthreads.com\n.threads.net\nthreads.net\n.instagram.com\ninstagram.com",
		"enabled": 1,
	},
]


def setup_default_platforms():
	"""Membuat katalog platform publik bawaan (WhatsMyName excerpt)."""
	if not frappe.db.exists("DocType", "Background Check Platform"):
		return
	for p in DEFAULT_PLATFORMS:
		if not frappe.db.exists("Background Check Platform", p["platform_name"]):
			doc = frappe.new_doc("Background Check Platform")
			doc.update(p)
			doc.insert(ignore_permissions=True)
		else:
			update_vals = {}
			if p.get("requires_social_consent"):
				val = frappe.db.get_value("Background Check Platform", p["platform_name"], "requires_social_consent")
				if not val:
					update_vals["requires_social_consent"] = 1
			if p.get("login_url"):
				curr_url = frappe.db.get_value("Background Check Platform", p["platform_name"], "login_url")
				if not curr_url:
					update_vals["login_url"] = p["login_url"]
			if p.get("session_domains"):
				curr_doms = frappe.db.get_value("Background Check Platform", p["platform_name"], "session_domains")
				if not curr_doms:
					update_vals["session_domains"] = p["session_domains"]
			if update_vals:
				frappe.db.set_value("Background Check Platform", p["platform_name"], update_vals, update_modified=False)

	# Only the platforms above can be crawled; others stay as records (accounts may refer to them) but cannot be chosen.
	supported = [p["platform_name"] for p in DEFAULT_PLATFORMS]
	for name in frappe.get_all(
		"Background Check Platform", filters={"name": ("not in", supported), "enabled": 1}, pluck="name"
	):
		frappe.db.set_value("Background Check Platform", name, "enabled", 0)


def setup_default_lexicon():
	"""Memuat draf leksikon awal dari fixture."""
	if not frappe.db.exists("DocType", "Background Check Lexicon"):
		return
	fixture_path = frappe.get_app_path("sentra_ats", "fixtures", "background_check_lexicon.json")
	if os.path.exists(fixture_path):
		with open(fixture_path, encoding="utf-8") as f:
			items = json.load(f)
		for item in items:
			if not frappe.db.exists("Background Check Lexicon", {"category": item["category"], "term": item["term"]}):
				doc = frappe.new_doc("Background Check Lexicon")
				doc.update(item)
				doc.insert(ignore_permissions=True)


def setup_default_settings():
	"""Inisialisasi nilai awal Background Check Settings."""
	if not frappe.db.exists("DocType", "Background Check Settings"):
		return
	# Tavily is the only provider offered. Written directly: a full save re-validates the page fetching
	# switches and fails on a site whose risk was never acknowledged, which would abort the migrate.
	if frappe.db.get_single_value("Background Check Settings", "search_provider") != "Tavily":
		frappe.db.set_single_value("Background Check Settings", "search_provider", "Tavily")
	settings = frappe.get_single("Background Check Settings")
	dirty = False
	if not settings.retention_days:
		settings.retention_days = 90
		dirty = True
	if not settings.min_match_confidence:
		settings.min_match_confidence = 50
		dirty = True
	if not settings.max_results_per_source:
		settings.max_results_per_source = 50
		dirty = True
	if not settings.rate_limit_per_minute:
		settings.rate_limit_per_minute = 10
		dirty = True
	if not settings.consent_text_version:
		settings.consent_text_version = "v1.0"
		dirty = True
	if not getattr(settings, "consent_text_id", None):
		settings.consent_text_id = (
			"Saya menyatakan bahwa seluruh informasi dan akun media sosial yang saya berikan "
			"adalah benar. Saya memberikan persetujuan kepada perusahaan untuk melakukan pemeriksaan "
			"latar belakang sesuai ruang lingkup yang saya pilih, sesuai ketentuan UU No. 27 Tahun 2022 "
			"tentang Perlindungan Data Pribadi (UU PDP)."
		)
		dirty = True
	if not getattr(settings, "consent_text_en", None):
		settings.consent_text_en = (
			"I declare that all information and social media accounts provided are accurate and true. "
			"I hereby grant consent to the company to conduct a background check within the selected scope, "
			"in compliance with Law No. 27 of 2022 on Personal Data Protection (PDP Law)."
		)
		dirty = True
	if not getattr(settings, "social_max_posts", None) or settings.social_max_posts < 1:
		settings.social_max_posts = 200
		dirty = True
	if not getattr(settings, "social_max_comments", None) or settings.social_max_comments < 1:
		settings.social_max_comments = 200
		dirty = True
	if getattr(settings, "social_lookback_months", None) is None or settings.social_lookback_months < 0:
		settings.social_lookback_months = 0
		dirty = True
	if not getattr(settings, "export_max_mb", None) or settings.export_max_mb < 1:
		settings.export_max_mb = 100
		dirty = True
	if getattr(settings, "enable_social_media", None) is None or settings.enable_social_media == 0:
		settings.enable_social_media = 1
		dirty = True
	# Hanya diisi bila belum pernah disimpan. Daftar yang sengaja dikosongkan System Manager
	# tidak boleh diisi ulang setiap migrate.
	from sentra_ats.bgc.fetch import DEFAULT_BLOCKED_DOMAINS, blocked_domains_row_exists

	if not blocked_domains_row_exists():
		settings.fetch_blocked_domains = "\n".join(DEFAULT_BLOCKED_DOMAINS)
		dirty = True
	if dirty:
		settings.save(ignore_permissions=True)



def setup_job_applicant_source():
	"""Memastikan Source 'Website' tersedia untuk pelamar dari web."""
	for source in ("Website", "CV Check Page"):
		if not frappe.db.exists("Job Applicant Source", source):
			doc = frappe.new_doc("Job Applicant Source")
			doc.source_name = source
			doc.insert(ignore_permissions=True)


def open_all_for_hr_managers():
	from sentra_ats.employee_account import open_all_for_hr_managers as run

	run()


def setup_branding():
	"""Sigi logo, favicon and name wherever the site still shows the stock Frappe or ERPNext ones; a client's own stay."""
	logo, favicon = "/assets/sentra_ats/images/logo.png", "/assets/sentra_ats/images/favicon.png"
	website = frappe.get_single("Website Settings")
	changed = False
	for field, stock, value in (
		("app_name", ("", "Frappe", "ERPNext", None), "Sigi"),
		("app_logo", ("", None), logo),
		("splash_image", ("", None), logo),  # the desk loading screen, else the Frappe mark
		("favicon", ("", None), favicon),
		("footer_powered", ("", None), "Powered by Sigi"),  # else every public page says "Powered by ERPNext"
	):
		if website.get(field) in stock and website.get(field) != value:
			website.set(field, value)
			changed = True
	if changed:
		website.flags.ignore_permissions = True
		website.save()
	navbar = frappe.get_single("Navbar Settings")
	if not navbar.get("app_logo"):
		navbar.app_logo = logo
		navbar.flags.ignore_permissions = True
		navbar.save()
	system = frappe.get_single("System Settings")
	if system.get("app_name") in ("", "Frappe", "ERPNext", None):
		frappe.db.set_single_value("System Settings", "app_name", "Sigi")


def setup_overtime_access():
	"""The Leave Approver role reaches Overtime Request; sentra_ats.overtime limits it to the approver's own team."""
	from frappe.permissions import add_permission, update_permission_property

	if not frappe.db.exists("DocType", "Overtime Request"):
		return
	add_permission("Overtime Request", "Leave Approver", 0)
	for ptype in ("read", "write"):
		update_permission_property("Overtime Request", "Leave Approver", 0, ptype, 1)


def mute_mail_when_unconfigured():
	"""Without an outgoing Email Account every leave or approval save shows a "set up the Email Account" popup. A site that
	cannot send mail anyway mutes it (a marker lets a later Email Account switch it back on at the next release)."""
	from frappe.installer import update_site_config

	configured = frappe.db.exists("Email Account", {"enable_outgoing": 1, "default_outgoing": 1}) or frappe.conf.get("mail_server")
	if not configured and not frappe.conf.get("mute_emails"):
		update_site_config("mute_emails", 1)
		update_site_config("hris_auto_mute_emails", 1)
	elif configured and frappe.conf.get("hris_auto_mute_emails"):
		update_site_config("mute_emails", 0)
		update_site_config("hris_auto_mute_emails", 0)


def after_install():
	"""A new client site must be complete right away, not only after the next release migrates it."""
	after_migrate()


def setup_approver_label():
	"""Labels only: the Shift Request approver field and the Department table are shown as Shift/Overtime/WFH, and the
	leave section whose one visible field is the colour is named for it."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	for dt in ("Employee", "Department"):
		if frappe.get_meta(dt).has_field("shift_request_approver"):
			make_property_setter(dt, "shift_request_approver", "label", "Shift/Overtime/WFH Request Approver", "Data")
	make_property_setter("Leave Application", "sb_other_details", "label", "Roster Color", "Data")


def limit_languages():
	"""Sigi is offered in English and Indonesian only; the language picker lists enabled Languages."""
	frappe.db.set_value("Language", {"name": ("not in", ("en", "id")), "enabled": 1}, "enabled", 0)
	frappe.db.set_value("Language", {"name": ("in", ("en", "id"))}, "enabled", 1)
	frappe.db.set_value("User", {"language": ("not in", ("", "en", "id"))}, "language", "id")
	frappe.clear_cache()


def after_migrate():
	setup_roles()
	setup_job_applicant_source()
	setup_custom_fields()
	setup_kanban_board()
	clear_missing_kanban_pointers()
	setup_job_application_form()
	setup_number_cards()
	setup_dashboard_charts()
	setup_rekrutmen_workspace()
	setup_screening_presets()
	fill_default_tier_descriptions()
	setup_default_platforms()
	setup_default_lexicon()
	setup_default_settings()
	tidy_emergency_contacts()
	apply_lite_profile()
	setup_hr_compliance()
	setup_overtime_access()
	mute_mail_when_unconfigured()
	setup_employee_form()
	setup_approver_label()
	setup_retirement_on_exit_tab()
	setup_one_exit_summary()
	setup_shift_location_form()
	setup_desk_menu()
	backfill_employee_documents()
	setup_offboarding()
	setup_goal_form()
	setup_offer_terms()
	setup_subscription_access()
	remove_legacy_langganan()
	setup_site_wide_rules()
	setup_branding()
	limit_languages()
	open_all_for_hr_managers()
	from sentra_ats.employee_rights import lock_self_approval, setup_employee_rights
	setup_employee_rights()
	lock_self_approval()
	apply_module_lock()  # last: it must see the permissions set up above



def install_device_list_script():
	from sentra_ats.device_limit import install_list_script

	install_list_script()


def hide_duplicate_employee_name():
	"""A form with an Employee link already shows the person's name there (links show titles), so the read-only
	"Employee Name" under it only repeats it. Print layouts and lists still have the field."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	parents = set(frappe.db.get_all("DocField", filters={"fieldname": "employee_name", "read_only": 1, "parenttype": "DocType"}, pluck="parent"))
	parents |= set(frappe.db.get_all("Custom Field", filters={"fieldname": "employee_name", "read_only": 1}, pluck="dt"))
	for dt in sorted(parents - {"Employee"}):
		if not frappe.db.exists("DocType", dt):
			continue
		link = frappe.get_meta(dt).get_field("employee")
		if link and link.fieldtype == "Link" and link.options == "Employee":
			make_property_setter(dt, "employee_name", "hidden", 1, "Check")


def setup_site_wide_rules():
	"""Every account stays inside the site's company, names replace codes in links, and attendance shows late/early."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	from sentra_ats.company_scope import enforce
	from sentra_ats.heads import setup as setup_heads

	enforce()
	setup_heads()
	default_notifications()
	lock_companies()
	install_device_list_script()
	hide_duplicate_employee_name()
	for field in ("late_entry", "early_exit"):
		make_property_setter("Attendance", field, "in_list_view", 1, "Check")
	# A document code such as HR-EMP-00001 means nothing to people: where a doctype has a title, links show that.
	for name, title in frappe.get_all("DocType", filters={"istable": 0, "issingle": 0, "title_field": ("is", "set"),
			"module": ("in", ("HR", "Assets", "Setup"))}, fields=["name", "title_field"], as_list=True):
		if title != "name":
			make_property_setter(name, None, "show_title_field_in_link", 1, "Check", for_doctype=True)


def lock_companies():
	"""A client site's companies are set up by the platform: nobody there edits, adds or deletes one. Sigi keeps them."""
	from frappe.permissions import update_permission_property

	if frappe.conf.get("hris_control_plane"):
		return
	rows = frappe.get_all("Custom DocPerm", filters={"parent": "Company"}, fields=["role", "permlevel"]) or frappe.get_all(
		"DocPerm", filters={"parent": "Company"}, fields=["role", "permlevel"])
	for row in rows:
		for ptype in ("write", "create", "delete", "import"):
			update_permission_property("Company", row.role, row.permlevel, ptype, 0)


def default_notifications():
	"""Leave notices need HR Settings templates (System Manager only), and emails need an address on the employee."""
	for field, template in (("leave_approval_notification_template", "Leave Approval Notification"),
			("leave_status_notification_template", "Leave Status Notification")):
		if frappe.db.exists("Email Template", template) and not frappe.db.get_single_value("HR Settings", field):
			frappe.db.set_single_value("HR Settings", field, template)
	for name, user in frappe.get_all("Employee", filters={"user_id": ("is", "set"), "prefered_contact_email": ("in", ("", None))},
			fields=["name", "user_id"], as_list=True):
		frappe.db.set_value("Employee", name, {"prefered_contact_email": "User ID", "prefered_email": user}, update_modified=False)


def setup_employee_form():
	from sentra_ats.employee_form import setup

	setup()


def setup_goal_form():
	"""The KRA stays locked until a cycle is chosen, so HRMS never has to answer with its pop-up (E2E 6.1)."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	if frappe.db.exists("DocType", "Goal"):
		make_property_setter("Goal", "kra", "read_only_depends_on", "eval: doc.parent_goal || !doc.appraisal_cycle", "Data")


def setup_offer_terms():
	"""Starting text for a job offer, one record per language; an existing record (edited by HR) is left alone."""
	from sentra_ats.offer_terms import TERMS

	if not frappe.db.exists("DocType", "Terms and Conditions"):
		return
	for title, terms in TERMS.items():
		if not frappe.db.exists("Terms and Conditions", title):
			frappe.get_doc({"doctype": "Terms and Conditions", "title": title, "hr": 1, "selling": 0, "buying": 0,
				"terms": terms}).insert(ignore_permissions=True)


def setup_offboarding():
	from sentra_ats.offboarding import setup

	setup()


def backfill_employee_documents():
	from sentra_ats.employee_document import backfill

	backfill()


def setup_desk_menu():
	from sentra_ats.desk_menu import menu

	menu()


def apply_lite_profile():
	"""HR-focus profile, core on every site (see sentra_ats.lite.profile)."""
	from sentra_ats.lite.profile import apply

	apply()


def tidy_emergency_contacts():
	"""Give the two contact tables their own two-column section under the single emergency contact row."""
	if not frappe.db.exists("Custom Field", {"dt": "Employee", "fieldname": "custom_emergency_contacts"}):
		return
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields({"Employee": [
		# Frappe moves a Section Break that follows a standard field to the end of that section (past the next Tab Break,
		# see Meta.sort_fields); following a custom field keeps it in place, hence the hidden anchor.
		{"fieldname": "custom_contact_anchor", "fieldtype": "Data", "hidden": 1, "insert_after": "relation"},
		{"fieldname": "custom_contact_tables_section", "fieldtype": "Section Break", "insert_after": "custom_contact_anchor"},
		{"fieldname": "custom_contact_tables_column", "fieldtype": "Column Break", "insert_after": "custom_emergency_contacts"},
	]}, update=True)
	for fieldname, after in (
		("custom_emergency_contacts", "custom_contact_tables_section"), ("custom_family_members", "custom_contact_tables_column")
	):
		name = frappe.db.get_value("Custom Field", {"dt": "Employee", "fieldname": fieldname})
		if name:
			frappe.db.set_value("Custom Field", name, "insert_after", after)
	frappe.clear_cache(doctype="Employee")


def apply_module_lock():
	"""Expenses locked by permissions on every site (see sentra_ats.lock)."""
	from sentra_ats.lock import after_migrate

	after_migrate()


def setup_hr_compliance():
	from sentra_ats.hr_compliance import setup_hr_compliance as _setup

	_setup()


def remove_legacy_langganan():
	from sentra_ats.subscription import remove_legacy_langganan as _remove

	_remove()


def setup_subscription_access():
	"""Subscriptions and app updates belong to the control-plane site (sentra); client sites get no access at all."""
	if frappe.conf.get("hris_control_plane"):
		if frappe.db.exists("Sidebar", "HR Setup"):
			from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item

			add_site_sidebar_item(
				"HR Setup",
				{"label": "HRIS Subscription", "type": "Link", "link_type": "DocType",
					"link_to": "HRIS Subscription", "icon": "star", "collapsible": 1},
			)
		return

	from frappe.permissions import rights, update_permission_property

	from sentra_ats.subscription import MANAGED_DOCTYPES

	for dt in MANAGED_DOCTYPES:
		if not frappe.db.exists("DocType", dt):
			continue
		roles = set(frappe.get_all("DocPerm", filters={"parent": dt}, pluck="role")) | set(
			frappe.get_all("Custom DocPerm", filters={"parent": dt}, pluck="role")
		)
		for role in roles - {"Administrator"}:
			for ptype in rights:
				update_permission_property(dt, role, 0, ptype, 0)

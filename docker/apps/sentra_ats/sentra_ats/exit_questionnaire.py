"""The exit questionnaire as a link, like the background check consent: HR copies the link and sends it by any channel
(WhatsApp, chat), so no email account is needed. The link works once and expires."""

import secrets

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, now_datetime

VALID_DAYS = 14
MAX_TEXT = 4000
RECOMMEND = ("Yes", "Maybe", "No")


def problem(row, now):
	"""Why a link cannot be used (None when it can). A used link loses its token, so it reads as invalid."""
	if not row:
		return "invalid"
	if row.get("custom_questionnaire_expires") and row["custom_questionnaire_expires"] < now:
		return "expired"
	return None


def clean(text):
	return (text or "").strip()[:MAX_TEXT]


def feedback(liked, improve, recommend):
	"""The Employee's Feedback field: one labelled line per answer given."""
	lines = [(_("What You Liked"), clean(liked)), (_("What Could Be Improved"), clean(improve)),
		(_("Would You Recommend This Company?"), _(recommend) if recommend else "")]
	return "\n".join(f"{label}: {answer}" for label, answer in lines if answer)


def find(token):
	if not token:
		return None
	return frappe.db.get_value("Exit Interview", {"custom_questionnaire_token": token, "docstatus": ("!=", 2)},
		["name", "employee", "employee_name", "company", "custom_questionnaire_expires"], as_dict=True)


@frappe.whitelist(methods=["POST"])
def create_link(interview: str):
	frappe.has_permission("Exit Interview", "write", interview, throw=True)
	if frappe.db.get_value("Exit Interview", interview, "docstatus") == 2:
		frappe.throw(_("A cancelled interview has no questionnaire."))
	token, expires = secrets.token_urlsafe(32), add_days(now_datetime(), VALID_DAYS)
	frappe.db.set_value("Exit Interview", interview, {"custom_questionnaire_token": token, "custom_questionnaire_expires": expires,
		"custom_questionnaire_answered_on": None})
	# A path, not get_url(): behind the proxy the site only knows its internal name (http://falah.localhost).
	return {"path": f"/exit-feedback?token={token}", "expires": frappe.utils.format_datetime(expires)}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=600)
def submit(token: str = "", reason: str = "", liked: str = "", improve: str = "", recommend: str = ""):
	row = find(token)
	if problem(row, now_datetime()):
		frappe.throw(_("This link is invalid, expired or already used. Please contact the HR team."))
	if recommend and recommend not in RECOMMEND:
		frappe.throw(_("Invalid answer."))
	if not (clean(reason) or clean(liked) or clean(improve)):
		frappe.throw(_("Please answer at least one question."))
	frappe.db.set_value("Exit Interview", row.name, {
		"custom_reason_for_leaving": clean(reason), "custom_liked": clean(liked), "custom_improve": clean(improve),
		"custom_recommend": recommend or None, "custom_questionnaire_answered_on": now_datetime(),
		"custom_questionnaire_token": None, "custom_questionnaire_expires": None}, update_modified=False)
	# The answers also fill the Employee's own exit fields (Exit tab), where HR reads them.
	frappe.db.set_value("Employee", row.employee, {"reason_for_leaving": clean(reason) or None,
		"feedback": feedback(liked, improve, recommend) or None})
	frappe.db.commit()
	return {"ok": 1}


def setup():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	if not frappe.db.exists("DocType", "Exit Interview"):
		return
	own = {"read_only": 1, "no_copy": 1}
	create_custom_fields({"Exit Interview": [
		{"fieldname": "custom_questionnaire_section", "label": "Exit Questionnaire", "fieldtype": "Section Break",
			"insert_after": "interview_summary", "collapsible": 1},
		{"fieldname": "custom_reason_for_leaving", "label": "Reason for Leaving", "fieldtype": "Small Text", **own,
			"insert_after": "custom_questionnaire_section"},
		{"fieldname": "custom_liked", "label": "What You Liked", "fieldtype": "Small Text", **own, "insert_after": "custom_reason_for_leaving"},
		{"fieldname": "custom_improve", "label": "What Could Be Improved", "fieldtype": "Small Text", **own, "insert_after": "custom_liked"},
		{"fieldname": "custom_recommend", "label": "Would You Recommend This Company?", "fieldtype": "Select",
			"options": "\nYes\nMaybe\nNo", **own, "insert_after": "custom_improve"},
		{"fieldname": "custom_questionnaire_answered_on", "label": "Answered On", "fieldtype": "Datetime", **own,
			"insert_after": "custom_recommend"},
		{"fieldname": "custom_questionnaire_token", "label": "Questionnaire Token", "fieldtype": "Data", "hidden": 1, **own,
			"insert_after": "custom_questionnaire_answered_on"},
		{"fieldname": "custom_questionnaire_expires", "label": "Questionnaire Link Expires", "fieldtype": "Datetime",
			"hidden": 1, **own, "insert_after": "custom_questionnaire_token"},
	]}, update=True)

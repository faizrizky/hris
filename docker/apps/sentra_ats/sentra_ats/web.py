"""Fixes for the public website: the HRMS job application form used by guests."""

import json

import frappe
from frappe import _

# Frappe sends a web form only a fixed list of translations; these upload and popup texts are not on it.
POPUP_MESSAGES = (
	'File "{0}" was skipped because only {1} uploads are allowed',
	'File "{0}" was skipped because only {1} uploads are allowed for DocType "{2}"',
	'File "{0}" was skipped because of invalid file type',
	'File "{0}" was skipped because size exceeds {1} MB',
	"File upload failed.",
	"Please enter a valid URL",
	"Please select a file first.",
	"Server error during upload. The file might be corrupted.",
	"Size exceeds the maximum allowed file size.",
	"Upload Failed",
	"Attach",
	"Resume link not valid",
)


def website_context(context):
	if not context.get("translated_messages"):
		return
	messages = json.loads(context["translated_messages"])
	messages.update({text: _(text) for text in POPUP_MESSAGES})
	return {"translated_messages": frappe.as_json(messages)}


@frappe.whitelist(allow_guest=True)
def job_opening_title(filters: str = "", **kwargs):
	"""Title of a published Job Opening, and nothing else, for the guest application form."""
	title = frappe.db.get_value("Job Opening", {"name": filters, "publish": 1}, "job_title")
	return {"job_title": title} if title else None

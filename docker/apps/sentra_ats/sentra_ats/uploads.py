"""A file named .pdf or .docx must open like one. Frappe parses a PDF on upload and answers a damaged one with a bare 500."""

import os

import frappe
from frappe import _

MAGIC = {".pdf": (b"%PDF-",), ".docx": (b"PK\x03\x04",), ".doc": (b"\xd0\xcf\x11\xe0",)}


def starts_like(extension: str, head: bytes) -> bool:
	"""Other extensions are not judged."""
	signatures = MAGIC.get(extension.lower())
	return True if signatures is None else head.startswith(signatures)


def before_validate(doc, method=None):
	"""File before_validate runs ahead of Frappe's own PDF parsing, so a damaged upload gets a clear message."""
	content = doc.get("content")
	if doc.get("is_folder") or not isinstance(content, bytes):
		return
	if not starts_like(os.path.splitext(doc.get("file_name") or "")[1], content[:8]):
		frappe.throw(_("The file is damaged or is not a real PDF or Word document. Please upload it again."), title=_("Invalid file"))

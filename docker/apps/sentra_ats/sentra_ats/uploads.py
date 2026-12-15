"""A file named .pdf or .docx must open like one. Frappe parses a PDF on upload and answers a damaged one with a bare 500."""

import os

import frappe
from frappe import _

MAGIC = {".pdf": (b"%PDF-",), ".docx": (b"PK\x03\x04",), ".doc": (b"\xd0\xcf\x11\xe0",)}


def starts_like(extension: str, head: bytes) -> bool:
	"""Other extensions are not judged."""
	signatures = MAGIC.get(extension.lower())
	return True if signatures is None else head.startswith(signatures)


def check(doc):
	content = doc.get("content")
	if doc.get("is_folder") or not isinstance(content, bytes):
		return
	ext = os.path.splitext(doc.get("file_name") or "")[1].lower()
	ok = starts_like(ext, content[:8])
	if ok and ext == ".pdf":
		try:
			from io import BytesIO

			from pypdf import PdfReader

			PdfReader(BytesIO(content))
		except Exception:
			ok = False
	if not ok:
		frappe.throw(_("The file is damaged or is not a real PDF or Word document. Please upload it again."), title=_("Invalid file"))


from frappe.core.doctype.file.file import File


class SentraFile(File):
	def before_insert(self):
		# Frappe's own before_insert parses the PDF; hooks run after it, so check here first.
		check(self)
		super().before_insert()

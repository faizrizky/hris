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


def is_linked_photo(doc) -> bool:
	"""Saving an Employee copies its photo to the linked account (ERPNext), which only that account's owner or a
	System Manager may attach to. Allow exactly that file, for someone who may edit the employee."""
	if doc.attached_to_doctype != "User" or not doc.file_url:
		return False
	employee = frappe.db.get_value("Employee", {"user_id": doc.attached_to_name, "image": doc.file_url}, "name")
	return bool(employee) and frappe.has_permission("Employee", "write", doc=employee)


from frappe.core.doctype.file.file import File


class SigiFile(File):
	def before_insert(self):
		# Frappe's own before_insert parses the PDF; hooks run after it, so check here first.
		check(self)
		# Judged before Frappe's own before_insert, which may rename the file it saves.
		self.flags.linked_photo = is_linked_photo(self)
		super().before_insert()

	def validate_attachment_references(self):
		if self.flags.linked_photo:
			self.flags.ignore_permissions = True
		super().validate_attachment_references()

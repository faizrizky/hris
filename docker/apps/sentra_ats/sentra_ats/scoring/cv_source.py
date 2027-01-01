# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""The CV given on a new Resume Screening: an uploaded file, or a link the candidate shared. It is stored on the
Job Applicant, where the screening reads it from."""

from __future__ import annotations

import ipaddress
import os
import re
import tempfile
from urllib.parse import urljoin

import frappe
import requests
from frappe import _

from sentra_ats.bgc import url_guard
from sentra_ats.scoring import intake
from sentra_ats.scoring.bulk_upload import file_issue

MAX_REDIRECTS = 5
DEFAULT_MAX_MB = 10
SIGNATURES = ((b"%PDF", ".pdf"), (b"PK\x03\x04", ".docx"))


def direct_link(url: str) -> str:
	"""A Google Drive or Docs sharing page turned into the address that returns the file itself."""
	found = re.match(r"https://drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:.*&)?id=)([\w-]+)", url)
	if found:
		return f"https://drive.google.com/uc?export=download&id={found[1]}"
	found = re.match(r"https://docs\.google\.com/document/d/([\w-]+)", url)
	if found:
		return f"https://docs.google.com/document/d/{found[1]}/export?format=pdf"
	return url


def extension_of(content: bytes) -> str | None:
	return next((ext for head, ext in SIGNATURES if content.startswith(head)), None)


def _check_address(url: str) -> None:
	problem = url_guard.problem(url, https_only=True)
	if problem:
		frappe.throw(_(problem), title=_("CV Link"))


def download(url: str, max_bytes: int) -> bytes:
	"""Fetch a public https file. Every redirect is checked again, and so is the address actually connected to,
	so a link can never reach the server's own network."""
	url = direct_link(url.strip())
	for _hop in range(MAX_REDIRECTS + 1):
		_check_address(url)
		try:
			with requests.get(url, stream=True, timeout=20, allow_redirects=False) as response:
				sock = getattr(getattr(response.raw, "connection", None), "sock", None)
				if sock and url_guard._internal(ipaddress.ip_address(sock.getpeername()[0])):
					frappe.throw(_("Addresses inside the server's own network are not allowed."), title=_("CV Link"))
				if response.is_redirect:
					url = urljoin(url, response.headers["location"])
					continue
				response.raise_for_status()
				content = bytearray()
				for chunk in response.iter_content(65536):
					content += chunk
					if len(content) > max_bytes:
						frappe.throw(_("The file behind the link is larger than {0} MB.").format(max_bytes // (1024 * 1024)), title=_("CV Link"))
				return bytes(content)
		except requests.RequestException:
			break
	frappe.throw(_("The link could not be opened. Make sure it is public, or upload the file instead."), title=_("CV Link"))


def _file_from_link(url: str, applicant: str) -> str:
	max_mb = int(frappe.db.get_single_value("Resume Screening Settings", "max_file_mb") or 0) or DEFAULT_MAX_MB
	content = download(url, max_mb * 1024 * 1024)
	ext = extension_of(content)
	if not ext:
		frappe.throw(_("The link does not give a PDF or Word file. Make sure it is shared with anyone who has the link."), title=_("CV Link"))
	name = f"CV-{applicant.split('@')[0]}{ext}".replace("/", "-")
	with tempfile.NamedTemporaryFile(suffix=ext) as tmp:
		tmp.write(content)
		tmp.flush()
		problem = intake.file_problem(name, content[:8], len(content), max_mb, tmp.name)
	if problem:
		frappe.throw(_(problem), title=_("CV Link"))
	file = frappe.get_doc({
		"doctype": "File", "file_name": name, "is_private": 1, "content": content,
		"attached_to_doctype": "Job Applicant", "attached_to_name": applicant, "attached_to_field": "resume_attachment",
	})
	file.insert(ignore_permissions=True)
	return file.file_url


def attach_given_cv(screening) -> None:
	"""Before a screening is inserted: put the uploaded or linked CV on its applicant."""
	if not (screening.get("cv_upload") or screening.get("resume_url")) or not screening.job_applicant:
		return
	frappe.has_permission("Job Applicant", "write", screening.job_applicant, throw=True)
	if frappe.db.exists("Resume Screening", {"job_applicant": screening.job_applicant}):
		return  # validate() reports the duplicate; the applicant's CV stays as it is
	if screening.cv_upload:
		problem = file_issue(screening.cv_upload)
		if problem:
			frappe.throw(_(problem), title=_("CV required"))
		url = screening.cv_upload
	else:
		url = _file_from_link(screening.resume_url, screening.job_applicant)
	# db write, not save(): saving the applicant would start a second screening of its own
	frappe.db.set_value("Job Applicant", screening.job_applicant, "resume_attachment", url)
	screening.resume_file = url

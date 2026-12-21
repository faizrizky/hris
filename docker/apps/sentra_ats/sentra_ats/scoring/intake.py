# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Gatekeeping for CVs that arrive in bulk: what a file URL may point at, whether the bytes really are a CV,
who the contact is, and when the server is too busy to take the next one. Pure: no frappe import, so the
tests and the CV test page run it anywhere."""

from __future__ import annotations

import os
import re
import zipfile

ALLOWED_EXTENSIONS = (".pdf", ".docx")
MAGIC = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04"}
# Files a user uploaded live here; anything else (site_config.json, another site, ../) is never a CV.
ALLOWED_URL_PREFIXES = ("/private/files/", "/files/")
# One CPU-heavy CV at a time while the 1-minute load per CPU is above this; below it the next one runs.
LOAD_LIMIT_PER_CPU = 0.85
LOAD_PAUSE_SECONDS = 15
LOAD_MAX_WAITS = 20  # shortcut: after 5 minutes of busy server the CV runs anyway so a batch never starves; raise if needed
MAX_PENDING_BATCHES_PER_USER = 3
MAX_QUEUED_ITEMS_PER_SITE = 2000

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+62|62|0)[\s\-]?8[\d\s\-]{7,14}\d")
NAME_LINE_RE = re.compile(r"^[A-Za-z][A-Za-z.'\- ]{2,60}$")
NOT_A_NAME = {"curriculum vitae", "resume", "cv", "daftar riwayat hidup", "riwayat hidup", "profil", "profile"}


def url_problem(file_url: str | None) -> str | None:
	"""Reason a file URL must not be read, or None. The URL comes from the browser, so it is never trusted."""
	url = (file_url or "").strip()
	if not url or "\x00" in url or "\\" in url:
		return "Empty or malformed file address."
	if not url.startswith(ALLOWED_URL_PREFIXES):
		return "Only files uploaded to this site can be used."
	if ".." in url.split("?")[0].split("/") or "%2e" in url.lower() or "%2f" in url.lower():
		return "Malformed file address."
	if os.path.splitext(url.split("?")[0])[1].lower() not in ALLOWED_EXTENSIONS:
		return "Only PDF and DOCX files are accepted."
	return None


def owner_problem(file_owner: str | None, user: str, roles: set[str], is_private: bool) -> str | None:
	"""A user may bulk-import only files they uploaded themselves (a manager may use any private upload of the site)."""
	if file_owner == user or "System Manager" in roles:
		return None
	return "You can only import files that you uploaded yourself."


def file_problem(name: str, head: bytes, size: int, max_mb: int, path: str | None = None) -> str | None:
	"""Reason a file is not a CV, judged on name, first bytes and size (and the archive/page structure when a path is given)."""
	ext = os.path.splitext(name or "")[1].lower()
	if ext not in ALLOWED_EXTENSIONS:
		return "Only PDF and DOCX files are accepted."
	if size <= 0:
		return "The file is empty."
	if max_mb and size > max_mb * 1024 * 1024:
		return f"The file is {size / (1024 * 1024):.1f} MB; CV files may be at most {max_mb} MB."
	if not head.startswith(MAGIC[ext]):
		return "The file is damaged or is not a real PDF or Word document."
	if path:
		return structure_problem(path, ext)
	return None


def structure_problem(path: str, ext: str) -> str | None:
	"""Cheap structural checks that stop zip bombs and page bombs before the real parser opens the file."""
	from sentra_ats.scoring.extract import MAX_DOCX_TOTAL_BYTES, MAX_DOCX_XML_BYTES, MAX_PDF_PAGES

	try:
		if ext == ".docx":
			with zipfile.ZipFile(path) as zf:
				if "word/document.xml" not in zf.namelist():
					return "The file is not a Word document."
				if sum(i.file_size for i in zf.infolist()) > MAX_DOCX_TOTAL_BYTES or zf.getinfo("word/document.xml").file_size > MAX_DOCX_XML_BYTES:
					return "The Word document expands to an unsafe size."
		else:
			from pypdf import PdfReader

			reader = PdfReader(path)
			if reader.is_encrypted:
				return "The PDF is password protected."
			if len(reader.pages) > MAX_PDF_PAGES:
				return f"The CV has {len(reader.pages)} pages; at most {MAX_PDF_PAGES} are accepted."
	except Exception:
		return "The file is damaged or is not a real PDF or Word document."
	return None


def server_busy(load_1min: float, cpus: int, limit: float = LOAD_LIMIT_PER_CPU) -> bool:
	return load_1min / max(cpus, 1) > limit


def extract_contact(text: str, fallback_name: str) -> dict[str, str]:
	"""Email, phone and a best-effort name from the CV text (pure, used before the applicant exists)."""
	email = EMAIL_RE.search(text or "")
	phone = PHONE_RE.search(text or "")
	name = ""
	for line in (text or "").splitlines()[:8]:
		clean = line.strip()
		words = clean.split()
		if 2 <= len(words) <= 5 and all(w[0].isupper() for w in words) and NAME_LINE_RE.match(clean) and clean.lower() not in NOT_A_NAME:
			name = clean.title() if clean.isupper() else clean
			break
	return {
		"email": email.group(0).lower() if email else "",
		"phone": re.sub(r"[\s\-]", "", phone.group(0)) if phone else "",
		"name": name or fallback_name,
	}

# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Ekstraksi teks CV murni (tanpa import frappe).
Mendukung format PDF (via pdfplumber) dan DOCX (via zipfile + xml.etree).
PDF scan (gambar yang nyaris tanpa teks) dibaca lewat OCR Tesseract bila terpasang; bila tidak, ditandai tidak terbaca.
Teks putih di atas latar putih dan teks berukuran sangat kecil (keyword stuffing) dibuang, dan kalimat perintah
untuk AI di dalam CV dicatat sebagai peringatan. Penilaian sendiri berbasis aturan, bukan LLM, jadi CV tidak bisa memerintahnya.
"""

from __future__ import annotations

import os
import re
import shutil
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from typing import Any


# Average characters per page below which a PDF is a picture, not text (real CVs have hundreds)
SCAN_CHARS_PER_PAGE = 50
# Text smaller than this (points) cannot be read by a person
MIN_VISIBLE_PT = 3.0
OCR_MAX_PAGES = 5
# A CV is a few pages. Longer files are books or page bombs and are never opened (they go to manual review).
MAX_PDF_PAGES = 15
# Uncompressed size a DOCX may unpack to; a zip bomb is a few KB that expands to gigabytes.
MAX_DOCX_XML_BYTES = 10 * 1024 * 1024
MAX_DOCX_TOTAL_BYTES = 50 * 1024 * 1024
OCR_DPI = 200
INJECTION_RE = re.compile(
	r"(ignore|disregard|forget)\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?)"
	r"|abaikan\s+(semua\s+)?(instruksi|perintah)"
	r"|(give|assign|beri(kan)?)\s+(this\s+|the\s+)?(candidate|resume|cv|kandidat|pelamar)\s+(a\s+)?(score|skor|nilai)"
	r"|system\s+prompt|as\s+an\s+ai\b|you\s+are\s+(now\s+)?an?\s+(ai|assistant|language model)",
	re.IGNORECASE,
)


@dataclass
class PageData:
	page_number: int
	text: str
	char_count: int
	word_count: int
	is_multi_column: bool = False
	table_count: int = 0


@dataclass
class ExtractionResult:
	raw_text: str
	normalized_text: str
	page_count: int
	pages: list[PageData] = field(default_factory=list)
	is_scan: bool = False
	is_multi_column: bool = False
	table_count: int = 0
	error: str | None = None
	file_type: str = ""
	# Notes for HR (English keys, translated on display): hidden text dropped, OCR used, instructions aimed at an AI
	warnings: list[str] = field(default_factory=list)


def normalize_text(text: str) -> str:
	"""Normalisasi teks untuk pencocokan:
	- Normalisasi Unicode NFKC
	- Ganti spasi non-breaking dan tab dengan spasi biasa
	- Satukan pemisahan kata akibat tanda hubung di akhir baris (e.g., 'organi-\\nzation' -> 'organization')
	- Rapikan spasi berlebih
	"""
	if not text:
		return ""
	normalized = unicodedata.normalize("NFKC", text)
	normalized = normalized.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
	# Satukan tanda hubung di akhir baris
	normalized = re.sub(r"(\w+)-\n(\w+)", r"\1\2", normalized)
	# Satukan baris tapi pertahankan paragraf ganda jika ada
	lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]
	return "\n".join(lines).strip()


def find_injection(text: str) -> list[str]:
	"""A CV that talks to an AI reviewer. Scoring is rule-based and ignores it; HR is told."""
	if INJECTION_RE.search(text or ""):
		return ["The CV contains instructions aimed at an AI reviewer. They were ignored; check this CV by hand."]
	return []


def _is_white(color: Any) -> bool:
	if color is None:
		return False
	vals = list(color) if isinstance(color, (list, tuple)) else [color]
	if not vals:
		return False
	if len(vals) == 4:  # CMYK: no ink at all
		return all(float(v) <= 0.05 for v in vals)
	return all(float(v) >= 0.95 for v in vals)


def _hidden_char(ch: dict[str, Any], rects: list[dict[str, Any]]) -> bool:
	"""Tiny text, or white text that is not sitting on a coloured shape (white on a dark sidebar is normal)."""
	if float(ch.get("size") or 10) < MIN_VISIBLE_PT:
		return True
	if not _is_white(ch.get("non_stroking_color")):
		return False
	cx = (float(ch.get("x0", 0)) + float(ch.get("x1", 0))) / 2
	cy = (float(ch.get("top", 0)) + float(ch.get("bottom", 0))) / 2
	for r in rects:
		if r["x0"] <= cx <= r["x1"] and r["top"] <= cy <= r["bottom"]:
			fill = r.get("non_stroking_color")
			if r.get("fill") and fill is not None and not _is_white(fill):
				return False
	return True


def extract_docx(file_path: str) -> ExtractionResult:
	"""Ekstraksi teks dari file DOCX via zipfile dan XML ElementTree bawaan Python."""
	try:
		with zipfile.ZipFile(file_path, "r") as zf:
			if "word/document.xml" not in zf.namelist():
				return ExtractionResult(
					raw_text="",
					normalized_text="",
					page_count=0,
					error="File DOCX tidak valid (tidak ada word/document.xml).",
					file_type="docx",
				)
			if sum(i.file_size for i in zf.infolist()) > MAX_DOCX_TOTAL_BYTES or zf.getinfo("word/document.xml").file_size > MAX_DOCX_XML_BYTES:
				return ExtractionResult(
					raw_text="", normalized_text="", page_count=0, file_type="docx",
					error="File DOCX terlalu besar setelah dibuka (kemungkinan file berbahaya).",
				)
			xml_content = zf.read("word/document.xml")

		tree = ET.fromstring(xml_content)
		namespaces = {
			"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
		}

		paragraphs: list[str] = []
		table_count = len(tree.findall(".//w:tbl", namespaces))

		w = "{" + namespaces["w"] + "}"
		hidden_runs = 0
		for p in tree.findall(".//w:p", namespaces):
			texts = []
			for run in p.findall(".//w:r", namespaces):
				if _hidden_run(run, w):
					if any(n.text for n in run.findall(".//w:t", namespaces)):
						hidden_runs += 1
					continue
				texts.extend(node.text for node in run.findall(".//w:t", namespaces) if node.text)
			if texts:
				paragraphs.append("".join(texts))

		full_text = "\n".join(paragraphs)
		norm_text = normalize_text(full_text)
		warnings = find_injection(norm_text)
		if hidden_runs:
			warnings.insert(0, "Hidden text (white or tiny) was left out of the score.")

		# DOCX tidak membagi halaman secara tegas; estimasi 1 halaman per ~2000 karakter (min 1)
		est_pages = max(1, (len(norm_text) + 1999) // 2000)
		pages = [PageData(page_number=1, text=norm_text, char_count=len(norm_text), word_count=len(norm_text.split()), table_count=table_count)]

		return ExtractionResult(
			raw_text=full_text,
			normalized_text=norm_text,
			page_count=est_pages,
			pages=pages,
			is_scan=False,
			is_multi_column=False,
			table_count=table_count,
			file_type="docx",
			warnings=warnings,
		)
	except Exception as exc:
		return ExtractionResult(
			raw_text="",
			normalized_text="",
			page_count=0,
			error=f"Gagal membaca file DOCX: {exc}",
			file_type="docx",
		)


def _hidden_run(run: ET.Element, w: str) -> bool:
	"""A Word run that a person cannot read: hidden, white without a shaded background, or under 3 pt."""
	rpr = run.find(w + "rPr")
	if rpr is None:
		return False
	if rpr.find(w + "vanish") is not None:
		return True
	sz = rpr.find(w + "sz")
	if sz is not None and sz.get(w + "val", "").isdigit() and int(sz.get(w + "val")) / 2 < MIN_VISIBLE_PT:
		return True
	color = rpr.find(w + "color")
	if color is not None and (color.get(w + "val") or "").upper() in ("FFFFFF", "FFFFFE", "FEFEFE"):
		shd = rpr.find(w + "shd")
		fill = (shd.get(w + "fill") or "auto").upper() if shd is not None else "AUTO"
		return fill in ("AUTO", "FFFFFF")
	return False


def _detect_multi_column(words: list[dict[str, Any]], page_width: float) -> bool:
	"""Deteksi apakah kata-kata pada halaman mengelompok ke >= 2 kolom terpisah."""
	if not words or page_width <= 0:
		return False

	mid_x = page_width / 2.0
	margin = page_width * 0.08  # 8% gutter sekitar garis tengah
	left_col_words = [w for w in words if w.get("x1", 0) < (mid_x - margin / 2)]
	right_col_words = [w for w in words if w.get("x0", 0) > (mid_x + margin / 2)]

	total_words = len(words)
	if total_words < 30:
		return False

	# Jika kedua sisi tengah masing-masing memuat >= 25% dari total kata
	left_ratio = len(left_col_words) / total_words
	right_ratio = len(right_col_words) / total_words

	return left_ratio >= 0.25 and right_ratio >= 0.25


def _ocr_pdf(file_path: str) -> str:
	"""Text of an image-only PDF through Tesseract (Indonesian + English); empty when OCR is not installed."""
	if not shutil.which("tesseract"):
		return ""
	try:
		import pdfplumber
		import pytesseract

		parts = []
		with pdfplumber.open(file_path) as pdf:
			for page in pdf.pages[:OCR_MAX_PAGES]:
				image = page.to_image(resolution=OCR_DPI).original
				parts.append(pytesseract.image_to_string(image, lang="ind+eng", timeout=60))
		return "\n\n".join(parts)
	except Exception:
		return ""


def extract_pdf(file_path: str) -> ExtractionResult:
	"""Ekstraksi teks dari file PDF via pdfplumber."""
	try:
		import pdfplumber
	except ImportError:
		return ExtractionResult(
			raw_text="",
			normalized_text="",
			page_count=0,
			error="Modul pdfplumber tidak ditemukan.",
			file_type="pdf",
		)

	try:
		pages_data: list[PageData] = []
		all_page_texts: list[str] = []
		total_tables = 0
		multi_column_pages = 0
		hidden_total = 0

		with pdfplumber.open(file_path) as pdf:
			page_count = len(pdf.pages)
			if page_count > MAX_PDF_PAGES:
				return ExtractionResult(
					raw_text="", normalized_text="", page_count=page_count, file_type="pdf",
					error=f"CV terlalu panjang ({page_count} halaman, maksimal {MAX_PDF_PAGES}).",
				)
			if page_count == 0:
				return ExtractionResult(
					raw_text="",
					normalized_text="",
					page_count=0,
					error="File PDF kosong (0 halaman).",
					file_type="pdf",
				)

			for idx, raw_page in enumerate(pdf.pages, start=1):
				rects = [r for r in (raw_page.rects or []) if r.get("fill")]
				hidden = [c for c in raw_page.chars if _hidden_char(c, rects)]
				hidden_total += len(hidden)
				page = raw_page.filter(lambda o, rects=rects: o.get("object_type") != "char" or not _hidden_char(o, rects)) if hidden else raw_page
				page_text = page.extract_text() or ""
				all_page_texts.append(page_text)
				char_count = len(page_text.strip())
				word_count = len(page_text.split())

				# Deteksi tabel
				tables = page.find_tables() or []
				table_count = len(tables)
				total_tables += table_count

				# Deteksi multi-kolom
				words = page.extract_words() or []
				is_multi = _detect_multi_column(words, float(page.width or 0))
				if is_multi:
					multi_column_pages += 1

				pages_data.append(
					PageData(
						page_number=idx,
						text=page_text,
						char_count=char_count,
						word_count=word_count,
						is_multi_column=is_multi,
						table_count=table_count,
					)
				)

		full_text = "\n\n".join(all_page_texts)
		norm_text = normalize_text(full_text)

		# Deteksi scan: gambar hanya menyisakan cap atau nomor halaman; CV seperti itu tidak boleh diberi skor
		is_scan = sum(p.char_count for p in pages_data) / page_count < SCAN_CHARS_PER_PAGE

		# Lebih dari 50% halaman multi-kolom dianggap layout multi-kolom
		is_multi_column = (multi_column_pages / page_count) > 0.5

		err = None
		warnings = []
		if hidden_total:
			warnings.append("Hidden text (white or tiny) was left out of the score.")
		if is_scan:
			ocr_text = _ocr_pdf(file_path)
			if ocr_text and len(ocr_text.strip()) / min(page_count, OCR_MAX_PAGES) >= SCAN_CHARS_PER_PAGE:
				full_text, norm_text, is_scan = ocr_text, normalize_text(ocr_text), False
				warnings.append("This CV is an image and was read with OCR. Check the text for reading mistakes.")
				pages_data = [PageData(page_number=1, text=norm_text, char_count=len(norm_text), word_count=len(norm_text.split()))]
			else:
				err = "CV berupa gambar/scan, tidak ada teks yang bisa dibaca."
		warnings += find_injection(norm_text)

		return ExtractionResult(
			raw_text=full_text,
			normalized_text=norm_text,
			page_count=page_count,
			pages=pages_data,
			is_scan=is_scan,
			is_multi_column=is_multi_column,
			table_count=total_tables,
			error=err,
			file_type="pdf",
			warnings=warnings,
		)
	except Exception as exc:
		return ExtractionResult(
			raw_text="",
			normalized_text="",
			page_count=0,
			error=f"Gagal membaca file PDF: {exc}",
			file_type="pdf",
		)


def extract_cv(file_path: str) -> ExtractionResult:
	"""Fungsi utama untuk mengekstrak CV (PDF atau DOCX)."""
	if not os.path.exists(file_path):
		return ExtractionResult(
			raw_text="",
			normalized_text="",
			page_count=0,
			error=f"Berkas tidak ditemukan: {file_path}",
		)

	ext = os.path.splitext(file_path)[1].lower()
	if ext == ".pdf":
		return extract_pdf(file_path)
	elif ext in (".docx", ".doc"):
		return extract_docx(file_path)
	else:
		return ExtractionResult(
			raw_text="",
			normalized_text="",
			page_count=0,
			error=f"Format berkas tidak didukung: {ext}. Gunakan PDF atau DOCX.",
			file_type=ext.lstrip("."),
		)

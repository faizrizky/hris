# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Public CV check page: what a guest may type, which language they get, and that every text they can see is translated.
Pure (no frappe site)."""

import csv
import os

import pytest

from sentra_ats import cv_check
from sentra_ats.scoring import cvgen

CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "translations", "id.csv")


@pytest.mark.parametrize("raw,ok", [
	("Budi Santoso", True), ("  Siti   Nur Rahma ", True), ("Dewi O'Neil-Putri", True), ("Muhammad Ali, S.Kom.", False), ("Mr. J. Smith", True),
	("<script>alert(1)</script>", False), ("A", False), ("", False), (None, False), ("12345", False), ("Budi\nSantoso", True), ("x" * 61, False),
	("Robert'); DROP TABLE users;--", False), ("Budi 😀", False),
])
def test_names(raw, ok):
	assert bool(cv_check.clean_name(raw)) is ok


def test_name_is_tidied_and_stripped_of_markup():
	assert cv_check.clean_name("  Siti   Nur\n Rahma ") == "Siti Nur Rahma"
	assert cv_check.clean_name("<b>Budi</b> Santoso") == "Budi Santoso"


@pytest.mark.parametrize("raw,expected", [
	("081234567890", "081234567890"), ("0812-3456-7890", "081234567890"), ("+62 812 3456 7890", "+6281234567890"), ("62812345678", "62812345678"),
	("(0812) 3456 789", "0812345678" + "9"), ("12345", None), ("021-5551234", None), ("08123", None), ("0812345678901234567", None), ("abc", None),
	("081234567890; drop", None), (None, None),
])
def test_phones(raw, expected):
	assert cv_check.clean_phone(raw) == expected


@pytest.mark.parametrize("raw,ok", [
	("budi@x.id", True), (" Budi@X.ID ", True), ("a.b+c@sub.example.co.id", True), ("budi@x", False), ("@x.id", False), ("budi@x.id\nBcc: v@x.id", False),
	("budi@x.id, v@x.id", False), ("<a@b.com>", False), ("", False), (None, False), ("a" * 130 + "@x.id", False),
])
def test_emails(raw, ok):
	assert bool(cv_check.clean_email(raw)) is ok


@pytest.mark.parametrize("raw,ok", [("Bandung", True), ("Jakarta Selatan", True), ("Kab. Bandung Barat", True), ("<img src=x>", False), ("B", False), ("", False), ("12", False), ("x" * 61, False)])
def test_cities(raw, ok):
	assert bool(cv_check.clean_city(raw)) is ok


def test_file_names_cannot_climb_directories():
	assert cv_check.safe_file_name("../../etc/passwd.pdf", ".pdf") == "passwd.pdf"
	assert cv_check.safe_file_name("CV Budi (final) .pdf", ".pdf") == "CV_Budi_final.pdf"
	assert cv_check.safe_file_name(None, ".docx") == "cv.docx"
	assert cv_check.safe_file_name("...", ".pdf") == "cv.pdf"
	assert "/" not in cv_check.safe_file_name("a/b\\c.pdf", ".pdf")


@pytest.mark.parametrize("url,accept,expected", [
	("en", "id", "en"), ("id", "en", "id"), ("fr", "en-US,en;q=0.9", "en"), (None, "id-ID,id;q=0.9", "id"), (None, "de,fr", "id"), (None, None, "id"), ("<script>", "", "id"),
])
def test_language_choice(url, accept, expected):
	assert cv_check.pick_lang(url, accept) == expected


def test_every_visible_text_is_translated():
	"""The page shows these texts to guests of both languages; none may fall back to English by accident."""
	with open(CSV_PATH, encoding="utf-8") as fh:
		known = {row[0]: row[1] for row in csv.reader(fh) if len(row) >= 2}
	missing = [t for t in cv_check.GUIDANCE if not known.get(t)]
	assert not missing, missing


def test_the_page_asks_for_everything_the_scorer_reads():
	"""Information completeness weighs name, email, phone, domicile and the CV sections; the form must ask for all of them."""
	page = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "..", "..", "..", "login-web", "src", "app", "check-resume", "page.tsx")
	if not os.path.exists(page):
		pytest.skip("needs the repository checkout; the image ships only the built page")
	html = open(page, encoding="utf-8").read()
	for field in ('name="full_name"', 'name="email"', 'name="phone"', 'name="city"', 'name="cv"', '"consent"'):
		assert field in html, field
	assert html.count("required") >= 5 and 'accept=".pdf"' in html
	assert 'name="website"' in html  # honeypot
	assert any("Experience" in g and "Education" in g for g in cv_check.GUIDANCE)  # the headings the scorer looks for


GOOD_JOB = {"job_title": "QA Engineer", "job_description": "Menyusun test case, menjalankan pengujian manual, mencatat bug, dan menguji API.",
	"required_skills": "Manual Testing, SQL, sql", "preferred_skills": "", "min_education": "D4/S1", "min_years_experience": "2",
	"education_majors": "Teknik Informatika; Sistem Informasi", "relevant_titles": "QA Engineer\nSoftware Tester", "certification_keywords": ""}


def test_job_typed_by_a_guest_is_cleaned():
	job, problem = cv_check.clean_job(GOOD_JOB)
	assert problem is None
	assert job["required_skills"] == "Manual Testing, SQL"  # duplicates dropped, case ignored
	assert job["education_majors"] == "Teknik Informatika, Sistem Informasi" and job["relevant_titles"] == "QA Engineer, Software Tester"
	assert job["min_years_experience"] == 2.0 and job["min_education"] == "D4/S1"


@pytest.mark.parametrize("change", [
	{"job_title": "QA<script>"}, {"job_title": "a"}, {"job_description": "terlalu pendek"}, {"job_description": "kata " * 700},
	{"required_skills": ""}, {"required_skills": "<img src=x onerror=1>"}, {"required_skills": ", ".join(f"skill{i}" for i in range(30))},
	{"preferred_skills": "a" * 70}, {"min_education": "Doktor"}, {"min_years_experience": "-1"}, {"min_years_experience": "abc"}, {"min_years_experience": "99"},
])
def test_odd_job_input_is_refused(change):
	job, problem = cv_check.clean_job({**GOOD_JOB, **change})
	assert job is None and problem


def test_short_note_and_status():
	assert cv_check.short("Matched 3 of 4 required skills; missing: SQL; Matched 1 of 2 preferred skills.") == "Matched 3 of 4 required skills"
	assert cv_check.short("kata " * 60).endswith("…") and len(cv_check.short("kata " * 60)) <= 111
	assert [cv_check.status_of(x, 60) for x in (100, 60, 59, 30, 29, 0)] == ["ok", "ok", "mid", "mid", "bad", "bad"]

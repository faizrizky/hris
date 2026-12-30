import shutil

import pytest

from sentra_ats.scoring import cv_source
from sentra_ats.scoring.extract import ExtractionResult
from sentra_ats.scoring.metrics import grammar

TEXT = "Product designer at PT Nusa. I desgin the dashboard and recieve feedback, budi@mail.com, pengalamn lima tahun " * 2


def evaluate(text, criteria=None):
	return grammar.evaluate(ExtractionResult(raw_text=text, normalized_text=text, page_count=1), {}, criteria)


def test_dictionary_mistakes_lower_the_score(monkeypatch):
	monkeypatch.setattr(grammar, "unknown_words", lambda words: {"desgin", "pengalamn", "recieve"} & set(words))
	result = evaluate(TEXT)
	assert result["typo_count"] == 6  # "recieve" is on the list and must not be counted twice
	assert "desgin" in result["reason"] and result["score"] <= 60


def test_job_opening_words_are_not_mistakes(monkeypatch):
	monkeypatch.setattr(grammar, "unknown_words", lambda words: set(words) & {"figjam"})
	assert evaluate("we sketch every screen in figjam before we build it " * 3, {"required_skills": "FigJam"})["typo_count"] == 0


@pytest.mark.skipif(not shutil.which("hunspell"), reason="hunspell is only in the ATS image")
def test_real_dictionaries_accept_both_languages():
	words = ["design", "feedback", "experience", "pengalaman", "bertanggung", "mengembangkan", "desgin", "pengalamn"]
	assert grammar.unknown_words(words) == {"desgin", "pengalamn"}


def test_drive_links_become_downloads():
	assert cv_source.direct_link("https://drive.google.com/file/d/abc-1_2/view?usp=sharing") == "https://drive.google.com/uc?export=download&id=abc-1_2"
	assert cv_source.direct_link("https://docs.google.com/document/d/xyz/edit").endswith("/xyz/export?format=pdf")
	assert cv_source.direct_link("https://example.com/cv.pdf") == "https://example.com/cv.pdf"
	assert cv_source.extension_of(b"%PDF-1.7") == ".pdf" and cv_source.extension_of(b"<html>") is None


@pytest.mark.parametrize("url", ["http://example.com/cv.pdf", "https://127.0.0.1/cv.pdf", "https://169.254.169.254/x", "https://db.internal/x"])
def test_links_into_the_server_are_refused(url):
	assert cv_source.url_guard.problem(url, https_only=True)

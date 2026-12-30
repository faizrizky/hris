# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Metric 2: Grammar / Writing Quality (0-100)
Mechanical heuristics:
- Adjacent repeated words ("the the", "dan dan", "di di")
- Double punctuation or punctuation spacing
- All-caps word ratio outside standard acronyms
- Spelling: hunspell dictionaries (English and Indonesian) plus a list of common non-standard forms
- Overly long sentences (> 40 words)
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from typing import Any

from sentra_ats.scoring.extract import ExtractionResult

COMMON_TYPOS = {
	# Indonesian
	r"\baktifitas\b": "aktivitas",
	r"\bkwalitas\b": "kualitas",
	r"\bmanagemen\b": "manajemen",
	r"\bbertangung\b": "bertanggung",
	r"\bbertangungjawab\b": "bertanggung jawab",
	r"\bmerubah\b": "mengubah",
	r"\bkarir\b": "karier",
	r"\bpraktek\b": "praktik",
	r"\bantaralain\b": "antara lain",
	r"\bdilinkungan\b": "di lingkungan",
	# English
	r"\bteh\b": "the",
	r"\brecieve\b": "receive",
	r"\bseperate\b": "separate",
	r"\bdefinately\b": "definitely",
	r"\buntill\b": "until",
	r"\bgoverment\b": "government",
	r"\boccured\b": "occurred",
	r"\bsucessful\b": "successful",
}

SAFE_ACRONYMS = {
	"IT", "HR", "ATS", "ERP", "SQL", "CEO", "CTO", "CFO", "COO", "UI", "UX",
	"HTML", "CSS", "JS", "API", "REST", "SDK", "AWS", "GCP", "QA", "S1", "S2",
	"S3", "SMA", "SMK", "D3", "D4", "GPA", "IPK", "TOEFL", "IELTS", "B2B", "B2C",
	"AI", "ML", "ID", "EN", "IDR", "USD", "CV", "PT", "CV.", "PT."
}


# A word is wrong only when no dictionary knows it. Add a language by adding its hunspell package (Dockerfile.ats)
# and its dictionary name here. One run per language: `-d a,b` would apply only the first one's affix rules.
DICTIONARIES = ("en_US", "id_ID")

# CV vocabulary the dictionaries do not have
CV_TERMS = frozenset("""
backend frontend fullstack devops dashboard onboarding offboarding wireframe wireframing mockup prototyping
microservices microservice scrum agile ecommerce fintech edtech startup webinar roadmap workflow chatbot analytics
usability frontliner payroll recruitment stakeholder stakeholders dataset datasets middleware serverless
""".split())


def unknown_words(words: list[str]) -> set[str] | None:
	"""The words no dictionary accepts, or None when hunspell or one of its dictionaries is not installed."""
	if not shutil.which("hunspell"):
		return None
	unknown = list(words)
	for name in DICTIONARIES:
		if not unknown:
			break
		try:
			run = subprocess.run(["hunspell", "-d", name, "-i", "utf-8", "-l"], input="\n".join(unknown),
				capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
		except (OSError, subprocess.SubprocessError):
			return None
		unknown = run.stdout.split()
	return set(unknown)


def spelling_mistakes(text: str, known: set[str]) -> list[str]:
	"""Misspelled words in reading order, repeats included. Only all-lowercase words are judged, so names,
	brands and acronyms are left alone. shortcut: a typo in a capitalised word is missed."""
	plain = re.sub(r"\S+@\S+|(?:https?://|www\.)\S+|\b\S+\.(?:com|id|io|net|org|co|dev|me)\b\S*", " ", text)
	words = [w for w in (t.strip(".,;:!?()[]{}\"'*•|/-–—") for t in plain.split()) if re.fullmatch(r"[a-z]{3,}", w)]
	words = [w for w in words if w not in known and w not in CV_TERMS]
	unknown = unknown_words(sorted(set(words))) or set()
	return [w for w in words if w in unknown]


def evaluate(extraction: ExtractionResult, sections: dict[str, str], criteria: dict[str, Any] | None = None) -> dict[str, Any]:
	text = extraction.normalized_text
	words = text.split()
	word_count = len(words)

	if word_count < 20:
		msg = "Text is too short to evaluate writing quality."
		return {
			"score": 50.0,
			"applicable": True,
			"reason": msg,
			"reason_template": msg,
			"reason_params": "{}",
		}

	penalties = 0.0
	issues_detected: list[str] = []
	template_parts: list[str] = []
	params: dict[str, Any] = {}

	# 1. Repeated words
	repeated_words = re.findall(r"\b([a-zA-Z]{2,})\s+\1\b", text, re.IGNORECASE)
	if repeated_words:
		count = len(repeated_words)
		penalties += count * 4.0
		issues_detected.append(f"Repeated words ('{repeated_words[0]}')")
		template_parts.append("Repeated words ('{repeated_word}')")
		params["repeated_word"] = repeated_words[0]

	# 2. Punctuation
	double_punct = len(re.findall(r"([,\.?!;:])\s*\1+", text))
	space_before_punct = len(re.findall(r"\s+[,;:?!]", text))
	punct_issues = double_punct + space_before_punct
	if punct_issues > 0:
		penalties += min(punct_issues * 2.0, 15.0)
		msg = "Double punctuation or space before punctuation"
		issues_detected.append(msg)
		template_parts.append(msg)

	# 3. ALL CAPS
	caps_words = [w for w in words if w.isupper() and len(w) > 1 and w not in SAFE_ACRONYMS]
	caps_ratio = len(caps_words) / word_count
	if caps_ratio > 0.15:
		penalties += 15.0
		msg = "Excessive capitalization (ALL CAPS)"
		issues_detected.append(msg)
		template_parts.append(msg)

	# 4. Spelling: the listed non-standard forms (which a dictionary may accept), then everything the dictionaries reject
	typo_count = 0
	typo_examples: list[str] = []
	listed: set[str] = set()
	for pattern, fix in COMMON_TYPOS.items():
		found = re.findall(pattern, text, re.IGNORECASE)
		if found:
			typo_count += len(found)
			typo_examples.append(f"{found[0]} -> {fix}")
			listed.update(w.lower() for w in found)
	# The job opening's own skill and title words are correct by definition
	known = listed | {w for value in (criteria or {}).values() if isinstance(value, str) for w in re.findall(r"[a-z]{3,}", value.lower())}
	misspelled = spelling_mistakes(text, known)
	typo_count += len(misspelled)
	typo_examples += list(dict.fromkeys(misspelled))

	spelling_penalty = 0.0
	if typo_count > 0:
		# By share of the text, so a short CV full of mistakes is not scored like a long one with two
		spelling_penalty = min(typo_count * 100.0 / word_count * 5.0, 60.0)
		typos_str = ", ".join(typo_examples[:5])
		issues_detected.append(f"Spelling mistakes ({typo_count}): {typos_str}")
		template_parts.append("Spelling mistakes ({typo_total}): {typos}")
		params["typo_total"] = typo_count
		params["typos"] = typos_str

	# 5. Long sentences
	sentences = re.split(r"[.!?]+(?:\s+|\n+)", text)
	long_sentences = [s for s in sentences if len(s.split()) > 40]
	if len(long_sentences) > 2:
		penalties += 10.0
		issues_detected.append(f"Found {len(long_sentences)} sentences that are too long (> 40 words)")
		template_parts.append("Found {long_sentence_count} sentences that are too long (> 40 words)")
		params["long_sentence_count"] = len(long_sentences)

	norm_factor = 100.0 / max(100, word_count)
	scaled_penalty = penalties * (norm_factor ** 0.5)

	final_score = max(20.0, min(100.0, 100.0 - scaled_penalty - spelling_penalty))

	if not issues_detected:
		final_reason = "Writing quality is very good (clean punctuation, capitalization, and structure)."
		final_template = final_reason
	else:
		final_reason = "; ".join(issues_detected) + "."
		final_template = "; ".join(template_parts) + "."

	return {
		"score": round(final_score, 1),
		"applicable": True,
		"reason": final_reason,
		"reason_template": final_template,
		"reason_params": json.dumps(params) if params else "{}",
		"word_count": word_count,
		"typo_count": typo_count,
		"typo_example": ", ".join(typo_examples[:2]),
	}

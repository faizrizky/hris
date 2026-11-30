# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""Provider pencarian web untuk artikel berita dan dokumen publik (Tavily).
Mati secara default sampai Tavily dan kuncinya diisi di Background Check Settings.
"""

from __future__ import annotations

import json
import os
import re
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlparse

import requests
from frappe import _

from sentra_ats.bgc.analysis.classify import classify_text
from sentra_ats.bgc.analysis.identity import calculate_match_confidence
from sentra_ats.bgc.fetch import DEFAULT_BLOCKED_DOMAINS, is_forbidden_domain
from sentra_ats.bgc.providers.base import BaseProvider, FindingData
from sentra_ats.bgc.providers.mock import MockProvider

TAVILY_URL = "https://api.tavily.com/search"
FILE_TYPES = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx")
# Accounts are only read through the consented social source, never through a name search
SOCIAL_DOMAINS = (*DEFAULT_BLOCKED_DOMAINS, "x.com", "twitter.com")
# Two basic searches per source (1 credit each), so one check costs 4 Tavily credits
RESULTS_PER_QUERY = 10


def search_queries(source: str, name: str, context_terms: list[str]) -> list[str]:
	quoted = f'"{name}"'
	if source == "File":
		return [f"{quoted} pdf", f"{quoted} CV portofolio"]
	return [quoted, f"{quoted} {context_terms[0] if context_terms else 'berita'}"]


def tavily_search(query: str, api_key: str, max_results: int) -> list[dict[str, Any]]:
	"""One basic search. Only the query leaves the server."""
	res = requests.post(
		TAVILY_URL,
		headers={"Authorization": f"Bearer {api_key}"},
		json={"query": query, "search_depth": "basic", "max_results": max_results},
		timeout=30,
	)
	if res.status_code in (432, 433):
		raise RuntimeError(_("Search quota is used up for this month."))
	if res.status_code != 200:
		raise RuntimeError(_("Search request failed (HTTP {0}).").format(res.status_code))
	return res.json().get("results") or []


def _date(value: Any) -> str | None:
	try:
		return parsedate_to_datetime(value).strftime("%Y-%m-%d") if value else None
	except (TypeError, ValueError):
		match = re.match(r"\d{4}-\d{2}-\d{2}", str(value))
		return match.group(0) if match else None


def _terms(value: Any, separator: str) -> list[str]:
	if isinstance(value, str):
		value = value.split(separator)
	return [v.strip() for v in value or [] if v.strip()]


def findings_from_results(
	source: str,
	results: list[dict[str, Any]],
	candidate_data: dict[str, Any],
	blocked_domains: list[str] | tuple[str, ...] = (),
) -> list[FindingData]:
	"""Search results that name the candidate, as findings. Results that do not are dropped."""
	name = candidate_data.get("full_name", "")
	variants = _terms(candidate_data.get("name_variants"), "\n")
	context = _terms(candidate_data.get("context_terms"), ",")
	lexicon = candidate_data.get("lexicon_items") or []
	blocked = (*SOCIAL_DOMAINS, *blocked_domains)

	findings: list[FindingData] = []
	seen: set[str] = set()
	for item in results:
		url = item.get("url") or ""
		title = (item.get("title") or url)[:140]
		content = item.get("content") or ""
		extension = os.path.splitext(urlparse(url).path)[1].lower()
		if not url.startswith(("http://", "https://")) or url in seen or is_forbidden_domain(url, blocked):
			continue
		if (extension in FILE_TYPES) != (source == "File"):
			continue
		confidence, reasons, excerpt = calculate_match_confidence(
			name, variants, context, f"{title} {content}",
			total_hits=len(results), text_source="Cuplikan", return_excerpt=True,
		)
		if not confidence:
			continue
		seen.add(url)
		verdict = classify_text(title, content, lexicon, confidence)
		params: dict[str, Any] = {}
		for reason in reasons:
			params.update(getattr(reason, "params", {}))
		findings.append(FindingData(
			finding_type=source,
			title=title,
			snippet=content[:500],
			url=url,
			detail_url=url,
			source_name=urlparse(url).netloc.removeprefix("www."),
			file_type=extension.lstrip(".").upper() if source == "File" else "",
			published_on=_date(item.get("published_date")),
			match_confidence=confidence,
			match_reasons="; ".join(reasons),
			match_reasons_template="; ".join(getattr(r, "template", str(r)) for r in reasons),
			match_reasons_params=json.dumps(params),
			category=verdict["category"],
			severity=verdict["severity"],
			risk_flags=verdict.get("risk_flags", ""),
			risk_flags_template=verdict.get("risk_flags_template", ""),
			risk_flags_params=verdict.get("risk_flags_params", "{}"),
			text_source="Snippet",
			evidence_excerpt=(excerpt or content)[:600],
		))
	return findings


class WebSearchProvider(BaseProvider):
	name: str = "WebSearchProvider"

	def __init__(
		self, provider_type: str = "Mock", api_key: str | None = None, blocked_domains: list[str] | tuple[str, ...] = ()
	):
		super().__init__(rate_limit_per_minute=20)
		self.provider_type = provider_type
		self.api_key = api_key
		self.blocked_domains = blocked_domains or ()

	def run(
		self,
		candidate_data: dict[str, Any],
		settings: dict[str, Any] | None = None,
	) -> list[FindingData]:
		if self.provider_type == "Mock":
			return MockProvider().run(candidate_data, settings)

		source = candidate_data.get("source") or "Article"
		name = (candidate_data.get("full_name") or "").strip()
		if not name or not self.api_key:
			return []
		limit = min(int((settings or {}).get("max_results_per_source") or RESULTS_PER_QUERY), RESULTS_PER_QUERY)
		results: list[dict[str, Any]] = []
		for query in search_queries(source, name, _terms(candidate_data.get("context_terms"), ",")):
			results += tavily_search(query, self.api_key, limit)
		return findings_from_results(source, results, candidate_data, self.blocked_domains)

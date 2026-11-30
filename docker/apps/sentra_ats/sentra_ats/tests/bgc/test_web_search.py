import pytest

from sentra_ats.bgc.providers import web_search

CANDIDATE = {"full_name": "Budi Santoso", "context_terms": "Jakarta", "source": "Article"}


def result(url, title="Budi Santoso raih penghargaan", content="Budi Santoso dari Jakarta menjadi juara."):
	return {"url": url, "title": title, "content": content, "published_date": "Tue, 11 Mar 2025 17:00:00 GMT"}


def test_only_results_about_the_candidate_on_allowed_sites():
	results = [
		result("https://www.berita.id/a"),
		result("https://www.berita.id/a"),
		result("https://berita.id/lain", title="Cuaca hari ini", content="Hujan deras."),
		result("https://www.instagram.com/budi"),
		result("https://x.com/budi"),
		result("https://situs.id/cv.pdf"),
		result("javascript:alert(1)"),
	]
	articles = web_search.findings_from_results("Article", results, CANDIDATE)
	assert [f.url for f in articles] == ["https://www.berita.id/a"]
	found = articles[0]
	assert found.source_name == "berita.id" and found.published_on == "2025-03-11"
	assert 0 < found.match_confidence <= 70  # a snippet can never be a certain match
	files = web_search.findings_from_results("File", results, CANDIDATE)
	assert [(f.url, f.file_type) for f in files] == [("https://situs.id/cv.pdf", "PDF")]


def test_two_searches_per_source_and_key_only_in_header(monkeypatch):
	calls = []

	class Response:
		status_code = 200

		def json(self):
			return {"results": [result("https://berita.id/a")]}

	def post(url, headers, json, timeout):
		calls.append((headers, json))
		return Response()

	monkeypatch.setattr(web_search.requests, "post", post)
	findings = web_search.WebSearchProvider("Tavily", "tvly-test").run(CANDIDATE)
	assert len(findings) == 1 and len(calls) == 2
	assert all(body["search_depth"] == "basic" and "tvly-test" not in str(body) for _, body in calls)
	assert calls[0][0] == {"Authorization": "Bearer tvly-test"}


def test_quota_error(monkeypatch):
	monkeypatch.setattr(web_search, "_", lambda text: text)
	monkeypatch.setattr(web_search.requests, "post", lambda *a, **k: type("R", (), {"status_code": 432})())
	with pytest.raises(RuntimeError, match="quota"):
		web_search.tavily_search("x", "tvly-test", 5)

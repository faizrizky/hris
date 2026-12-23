from pathlib import Path
from sentra_ats.bgc.consent import attachment_path
from pathlib import Path
from sentra_ats.maps import google_host


def test_attachment_path_stays_inside_file_folders():
	assert attachment_path("/srv/site", "/files/a.pdf") == "/srv/site/public/files/a.pdf"
	assert attachment_path("/srv/site", "/private/files/a.pdf") == "/srv/site/private/files/a.pdf"
	for bad in ("/files/../../site_config.json", "/private/files/../../site_config.json", "site_config.json", "/etc/passwd"):
		assert attachment_path("/srv/site", bad) is None, bad


def test_google_host_rejects_lookalikes():
	for ok in ("https://www.google.com/maps", "https://maps.google.co.id/x", "https://google.de/maps", "https://maps.app.goo.gl/x"):
		assert google_host(ok), ok
	for bad in ("https://google.attacker.com/", "https://maps.google.evil.io/", "http://google.com.evil.id.example/"):
		assert not google_host(bad), bad


def test_guest_modules_keep_type_checks():
	"""With deferred (string) annotations Frappe silently skips argument type checks: wrong types become a 500."""
	for path in Path(__file__).parents[1].rglob("*.py"):
		source = path.read_text()
		if "@frappe.whitelist(allow_guest=True" in source and "tests" not in path.parts:
			assert "\nfrom __future__ import annotations" not in source, path.name

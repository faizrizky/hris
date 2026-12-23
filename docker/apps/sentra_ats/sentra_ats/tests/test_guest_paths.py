from sentra_ats.bgc.consent import attachment_path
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

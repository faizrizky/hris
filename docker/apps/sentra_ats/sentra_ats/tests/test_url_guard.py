from sentra_ats.bgc.url_guard import problem


def test_blocks_internal_and_non_https_addresses():
	assert problem("http://127.0.0.1:8000/api/method/frappe.auth.get_logged_user", https_only=True)
	assert problem("javascript:alert(1)", https_only=True)
	assert problem("https://169.254.169.254/latest/meta-data")
	assert problem("https://localhost/x")
	assert problem("https://10.70.0.30:8743/")
	assert problem("ftp://example.com/x")


def test_allows_a_public_address_and_leaves_unresolvable_hosts_alone():
	assert problem("https://93.184.216.34/profile", https_only=True) is None
	assert problem("https://no-such-host.invalid/profile", https_only=True) is None
	assert problem("http://93.184.216.34/page") is None
	assert problem("http://93.184.216.34/page", https_only=True)


def test_resume_content_must_match_its_extension():
	from sentra_ats.uploads import starts_like

	assert starts_like(".pdf", b"%PDF-1.7")
	assert not starts_like(".pdf", b"<script>")
	assert starts_like(".DOCX", b"PK\x03\x04..")
	assert not starts_like(".docx", b"%PDF-1.4")
	assert starts_like(".txt", b"anything")

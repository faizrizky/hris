from werkzeug.datastructures import Headers

from sentra_ats.security import add_headers, secure_cookie


class Req:
	def __init__(self, proto):
		self.headers = {"X-Forwarded-Proto": proto} if proto else {}
		self.scheme = "http"


class Resp:
	def __init__(self):
		self.headers = Headers()
		self.headers.add("Set-Cookie", "sid=abc; Path=/; HttpOnly")


def test_cookie_gets_secure_and_samesite():
	assert secure_cookie("sid=a; Path=/; HttpOnly") == "sid=a; Path=/; HttpOnly; Secure; SameSite=Lax"
	assert secure_cookie("sid=a; Secure; SameSite=Strict") == "sid=a; Secure; SameSite=Strict"


def test_http_gets_headers_but_no_hsts_or_secure():
	r = Resp()
	add_headers(response=r, request=Req(""))
	assert r.headers["X-Content-Type-Options"] == "nosniff"
	assert "frame-ancestors 'self'" in r.headers["Content-Security-Policy"]
	assert "Strict-Transport-Security" not in r.headers
	assert "Secure" not in r.headers["Set-Cookie"]


def test_https_gets_hsts_and_secure_cookie():
	r = Resp()
	add_headers(response=r, request=Req("https"))
	assert "max-age" in r.headers["Strict-Transport-Security"]
	assert "; Secure" in r.headers["Set-Cookie"]

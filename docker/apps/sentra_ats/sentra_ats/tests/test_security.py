from werkzeug.datastructures import Headers

from types import SimpleNamespace

import frappe

from sentra_ats.security import add_headers


class Req:
	def __init__(self, proto):
		self.headers = {"X-Forwarded-Proto": proto} if proto else {}
		self.scheme = "http"


class Resp:
	def __init__(self):
		self.headers = Headers()
		self.headers.add("Set-Cookie", "sid=abc; Path=/; HttpOnly")


def _cookies():
	frappe.local.cookie_manager = SimpleNamespace(cookies={"sid": {"value": "a", "secure": False}})
	return frappe.local.cookie_manager.cookies


def test_http_gets_headers_but_no_hsts_or_secure():
	r = Resp()
	cookies = _cookies()
	add_headers(response=r, request=Req(""))
	assert r.headers["X-Content-Type-Options"] == "nosniff"
	assert "frame-ancestors 'self'" in r.headers["Content-Security-Policy"]
	assert "Strict-Transport-Security" not in r.headers
	assert not cookies["sid"]["secure"]


def test_https_gets_hsts_and_secure_cookie():
	r = Resp()
	cookies = _cookies()
	add_headers(response=r, request=Req("https"))
	assert "max-age" in r.headers["Strict-Transport-Security"]
	assert cookies["sid"]["secure"]

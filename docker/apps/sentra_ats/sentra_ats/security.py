"""Browser security headers on every response (after_request hook).

Frappe's desk needs inline scripts, so script-src is left alone; what is locked down is who may frame the pages,
what <base>/<object> may load and where forms may post. Strict-Transport-Security and the Secure cookie flag
apply only when the request really came over HTTPS (nginx forwards X-Forwarded-Proto), or login over plain HTTP would break.
"""

import frappe

CSP = "frame-ancestors 'self'; base-uri 'self'; object-src 'none'; form-action 'self'"
HEADERS = {
	"X-Content-Type-Options": "nosniff",
	"Referrer-Policy": "strict-origin-when-cross-origin",
	"Permissions-Policy": "camera=(self), microphone=(), geolocation=(self), payment=()",
}
HSTS = "max-age=31536000; includeSubDomains"


def is_https(request) -> bool:
	return (request.headers.get("X-Forwarded-Proto") or request.scheme or "").split(",")[0].strip().lower() == "https"


def secure_cookie(value: str) -> str:
	low = value.lower()
	if "; secure" not in low:
		value += "; Secure"
	if "samesite" not in low:
		value += "; SameSite=Lax"
	return value


def add_headers(response=None, request=None, **_):
	if response is None or request is None:
		return
	for key, value in HEADERS.items():
		response.headers.setdefault(key, value)
	# Embedding is a site setting (allow_embedding); a policy the app already sent stays
	if "X-Frame-Options" not in response.headers and "Content-Security-Policy" not in response.headers:
		response.headers["Content-Security-Policy"] = CSP
	if is_https(request):
		response.headers.setdefault("Strict-Transport-Security", HSTS)
		cookies = response.headers.getlist("Set-Cookie")
		if cookies:
			response.headers.remove("Set-Cookie")
			for c in cookies:
				response.headers.add("Set-Cookie", secure_cookie(c))

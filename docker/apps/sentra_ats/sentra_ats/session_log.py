"""Temporary diagnosis: record why a request arrived with a dead session (mobile users get signed out on POST)."""

import hashlib

import frappe


def tag(sid):
	return hashlib.sha256(sid.encode()).hexdigest()[:12] if sid else "-"


def write(line):
	frappe.logger("sesi", allow_site=True).warning(line)


def before_request():
	if not frappe.local.response.get("session_expired"):
		return
	request = frappe.local.request
	sid = request.cookies.get("sid") or ""
	row = frappe.db.sql("select user, lastupdate from tabSessions where sid=%s", sid)
	write(
		f"dead sid={tag(sid)} {request.method} {request.path} cookie_user={request.cookies.get('user_id')} "
		f"row={row[0] if row else None} cookies={sorted(request.cookies)}"
	)


def on_session_creation(login_manager=None):
	write(f"new sid={tag(frappe.session.sid)} user={frappe.session.user}")

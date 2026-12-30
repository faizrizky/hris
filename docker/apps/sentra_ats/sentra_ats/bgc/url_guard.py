"""Addresses the crawler may be pointed at: public web pages only, never the server itself or its network."""

import ipaddress
import socket
from urllib.parse import urlparse

INTERNAL_SUFFIXES = (".localhost", ".local", ".internal", ".lan")


def _internal(ip):
	return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified


def problem(url, https_only=False):
	"""Why `url` must not be stored or fetched, else None. A host that does not resolve here is left to the fetch itself."""
	parsed = urlparse((url or "").strip())
	if parsed.scheme not in (("https",) if https_only else ("http", "https")) or not parsed.hostname:
		return "Only public https:// addresses are allowed." if https_only else "Only http:// and https:// addresses are allowed."
	host = parsed.hostname.lower()
	if host == "localhost" or host.endswith(INTERNAL_SUFFIXES):
		return "Addresses inside the server's own network are not allowed."
	try:
		ips = {ipaddress.ip_address(host)}
	except ValueError:
		try:
			ips = {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, None)}
		except OSError:
			return None
	if any(_internal(ip) for ip in ips):
		return "Addresses inside the server's own network are not allowed."
	return None


def handle_from_link(username, template):
	"""The handle in a pasted profile link of this platform; anything else is returned unchanged."""
	value = (username or "").strip()
	if not template or "://" not in template or not value:
		return username
	home = urlparse(template).hostname.removeprefix("www.")
	link = urlparse(value if "://" in value else "https://" + value)
	if (link.hostname or "").removeprefix("www.") != home:
		return username
	parts = [p for p in link.path.split("/") if p]
	if len(parts) > 1 and parts[0] in ("in", "user", "u", "c"):
		parts = parts[1:]
	return parts[0].lstrip("@") if parts else username

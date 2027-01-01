"""Read a coordinate from a pasted Google Maps link, so nobody has to hunt for an address on our own map."""

import math
import re
from urllib.parse import urlparse

import frappe
import requests
from frappe import _

# Patterns in order of precision: the pin itself (!3d..!4d..), then the view centre (@..), then q= / ll= parameters.
PATTERNS = (
	r"!3d(-?\d{1,3}\.\d+)!4d(-?\d{1,3}\.\d+)",
	r"@(-?\d{1,3}\.\d+),(-?\d{1,3}\.\d+)",
	r"[?&](?:q|ll|query|destination)=(-?\d{1,3}\.\d+)(?:,|%2C)\s*(-?\d{1,3}\.\d+)",
)
HOSTS = re.compile(r"^((www|maps)\.)?google\.(com(\.[a-z]{2})?|co\.[a-z]{2}|[a-z]{2})$|^(maps\.app\.)?goo\.gl$|^g\.co$")


# Shared place links often carry no coordinate, only the place id; its first half is the S2 cell the place sits in.
PLACE_ID = r"(?:!1s|[?&]ftid=)0x([0-9a-f]{16})(?::|%3A)"


def cell_centre(cell):
	"""(latitude, longitude) of the centre of an S2 cell id; a place id lands within some tens of metres."""
	face, orientation, i, j = cell >> 61, (cell >> 61) & 1, 0, 0
	level = 30 - ((cell & -cell).bit_length() - 1) // 2
	order = ((0, 1, 3, 2), (0, 2, 3, 1), (3, 2, 0, 1), (3, 1, 0, 2))
	for k in range(1, level + 1):
		position = (cell >> (61 - 2 * k)) & 3
		ij = order[orientation][position]
		i, j = i * 2 + (ij >> 1), j * 2 + (ij & 1)
		orientation ^= (1, 0, 0, 3)[position]
	u, v = (
		(4 * s * s - 1) / 3 if s >= 0.5 else (1 - 4 * (1 - s) ** 2) / 3
		for s in ((i + 0.5) / 2**level, (j + 0.5) / 2**level)
	)
	x, y, z = ((1, u, v), (-u, 1, v), (-u, -v, 1), (-1, -v, -u), (v, -1, -u), (v, u, -1))[face]
	return round(math.degrees(math.atan2(z, math.hypot(x, y))), 6), round(math.degrees(math.atan2(y, x)), 6)


def parse(link):
	"""(latitude, longitude) found in the link text, or None."""
	for pattern in PATTERNS:
		if m := re.search(pattern, link or ""):
			lat, lng = float(m.group(1)), float(m.group(2))
			if -90 <= lat <= 90 and -180 <= lng <= 180:
				return lat, lng
	if (m := re.search(PLACE_ID, link or "")) and int(m.group(1), 16) >> 61 < 6 and int(m.group(1), 16):
		return cell_centre(int(m.group(1), 16))
	return None


def google_host(url):
	return bool(HOSTS.match(urlparse(url).hostname or ""))


@frappe.whitelist()
def resolve(link: str):
	"""Coordinates for a Google Maps link, following short links (maps.app.goo.gl) only through Google's own hosts."""
	link = (link or "").strip()
	if not link.startswith(("http://", "https://")) or not google_host(link):
		frappe.throw(_("Paste a link copied from Google Maps."))
	for _hop in range(6):
		if found := parse(link):
			return {"latitude": found[0], "longitude": found[1]}
		response = requests.get(link, allow_redirects=False, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
		target = response.headers.get("Location")
		if not target:
			if found := parse(response.url) or parse(re.sub(PLACE_ID, "", response.text[:200000])):
				return {"latitude": found[0], "longitude": found[1]}
			break
		link = requests.compat.urljoin(link, target)
		if not google_host(link):
			break
	frappe.throw(_("No location found in this link. Open the place in Google Maps and copy the link again."))

import json
import os

from sentra_ats.sentra_ats.doctype.background_check_platform.background_check_platform import preset
from sentra_ats.setup import DEFAULT_PLATFORMS

DOCTYPE = os.path.join(
	os.path.dirname(os.path.dirname(__file__)),
	"sentra_ats/doctype/background_check_platform/background_check_platform.json",
)


def test_dropdown_matches_presets():
	with open(DOCTYPE) as f:
		fields = {row["fieldname"]: row for row in json.load(f)["fields"]}
	options = fields["platform_name"]["options"].split("\n")
	assert sorted(options) == sorted(p["platform_name"] for p in DEFAULT_PLATFORMS)
	assert all("{username}" in preset(name)["profile_url_template"] for name in options)
	assert preset("Behance") is None

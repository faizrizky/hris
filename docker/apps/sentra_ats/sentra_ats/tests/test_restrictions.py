from sentra_ats.menu import hide_templates
from sentra_ats.offer_terms import TERMS
from sentra_ats.roster import with_style


def _boot():
	items = [{"label": n, "link_to": n, "type": "Link"} for n in
		("Job Offer", "Job Offer Term Template", "Resume Screening Template")]
	return {"module_sidebars": {"Recruitment": {"items": items}}}


def _links(boot):
	return [i["link_to"] for i in boot["module_sidebars"]["Recruitment"]["items"]]


def test_templates_are_hidden_from_everyone_but_administrator():
	boot = _boot()
	hide_templates(boot, "hr@example.com")
	assert _links(boot) == ["Job Offer", "Resume Screening Template"]
	boot = _boot()
	hide_templates(boot, "Administrator")
	assert len(_links(boot)) == 3


def test_roster_page_gets_the_style_once():
	html = with_style("<html><head></head><body></body></html>")
	assert html.count("<style>") == 1 and "</style></head>" in html


def test_offer_terms_exist_in_both_languages():
	assert len(TERMS) == 2
	assert all("{{ company }}" in body for body in TERMS.values())


def test_roster_hook_is_registered():
	from sentra_ats import hooks

	assert "sentra_ats.roster.after_request" in hooks.after_request

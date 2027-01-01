from sentra_ats.bgc.url_guard import handle_from_link


def test_pasted_profile_link_becomes_the_handle():
	github = "https://github.com/{username}"
	assert handle_from_link("https://github.com/armansyah", github) == "armansyah"
	assert handle_from_link("github.com/armansyah/", github) == "armansyah"
	assert handle_from_link("armansyah", github) == "armansyah"
	assert handle_from_link("https://www.reddit.com/user/budi", "https://reddit.com/user/{username}") == "budi"
	assert handle_from_link("https://budi.dev/blog", github) == "https://budi.dev/blog"

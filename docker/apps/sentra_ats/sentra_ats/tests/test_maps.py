from sentra_ats import maps


def test_pin_and_query_coordinates_are_read_as_written():
	assert maps.parse("https://www.google.com/maps/place/X/@1.5,2.5,17z/data=!3d-6.175!4d106.827") == (-6.175, 106.827)
	assert maps.parse("https://maps.google.com/?q=-6.1754,106.8272") == (-6.1754, 106.8272)


def test_place_link_without_coordinates_uses_the_place_id():
	# Monumen Nasional is at -6.17539, 106.82715
	for link in ("https://www.google.com/maps/place/Monas/data=!4m2!3m1!1s0x2e69f5d2e764b12d:0x3d2ad6e1e0e9bcc8",
				 "https://maps.google.com/?q=Monas&ftid=0x2e69f5d2e764b12d%3A0x3d2ad6e1e0e9bcc8"):
		lat, lng = maps.parse(link)
		assert abs(lat + 6.17539) < 0.001 and abs(lng - 106.82715) < 0.001


def test_a_link_with_no_location_gives_nothing():
	assert maps.parse("https://www.google.com/maps/place/Monumen+Nasional") is None

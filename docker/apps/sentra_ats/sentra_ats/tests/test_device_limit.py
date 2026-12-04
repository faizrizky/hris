from sentra_ats.device_limit import exceeds


def test_approval_stops_at_the_maximum_unless_replacing():
	assert not exceeds(0, 1, 0)
	assert exceeds(1, 1, 0)
	assert not exceeds(1, 2, 0)
	assert not exceeds(3, 1, 1)

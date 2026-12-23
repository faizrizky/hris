# pytest runs the plain tests only; the FrappeTestCase modules need `bench --site ats-test.localhost run-tests`.
# With ATS_TEST_SITE set the tests that ask for the `site` fixture run too.
import os
from pathlib import Path

import pytest

collect_ignore = [p.name for p in Path(__file__).parent.glob("test_*.py") if "(FrappeTestCase)" in p.read_text()]



@pytest.fixture
def site():
	"""Connect to ATS_TEST_SITE for one test only; the plain tests expect no site. Run from the bench's sites folder."""
	name = os.environ.get("ATS_TEST_SITE", "")
	if not name:
		pytest.skip("needs ATS_TEST_SITE")
	assert name.startswith("ats-test"), "ATS_TEST_SITE must be a throwaway ats-test* site"
	import frappe

	frappe.init(site=name, sites_path=".")
	frappe.connect()
	yield name
	frappe.destroy()

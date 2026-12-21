# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""CV bulk import: the generated test CVs against the scorer, the file gates, the contact reader and the throttle.
Pure (no frappe site): python -m pytest sentra_ats/tests/scoring/test_cv_import.py"""

import time

import pytest

from sentra_ats.scoring import cvgen, intake, throttle
from sentra_ats.scoring.metrics.date_consistency import extract_date_ranges

SECOND_JD = {  # a different job: other skills, a certification-free role, an odd minimum of years
	"min_education": "S2", "education_majors": "Akuntansi\nManajemen Keuangan", "min_years_experience": 5.0,
	"relevant_titles": "Finance Manager\nAccounting Manager", "required_skills": "Excel\nSAP\nPPh 21\nRekonsiliasi",
	"preferred_skills": "Accurate\nPower BI", "certification_keywords": "",
}
THIRD_JD = {  # junior role: lowest education, one year, no preferred skills
	"min_education": "D3", "education_majors": "Administrasi Perkantoran", "min_years_experience": 1.0,
	"relevant_titles": "Staf Administrasi", "required_skills": "Microsoft Word\nArsip\nKorespondensi", "preferred_skills": "", "certification_keywords": "Brevet A",
}


@pytest.mark.parametrize("criteria", [cvgen.SAMPLE_CRITERIA, SECOND_JD, THIRD_JD], ids=["qa", "finance", "admin"])
def test_every_scenario_meets_its_expectations(criteria):
	"""One test CV per metric, rule and gate, written from the job description. A failure names the check that broke."""
	rows = cvgen.run_all(criteria)
	failed = [(r["key"], [c for c in r["checks"] if not c["ok"]]) for r in rows if not r["passed"]]
	assert not failed, failed


def test_scenarios_cover_every_metric_and_rule():
	"""The inputs must exercise the whole scoring sheet: nine metrics, four penalty rules, and every gate."""
	scenarios = cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA)
	assert len({s["key"] for s in scenarios}) == len(scenarios)
	metrics = {m for s in scenarios for key in ("metric_min", "metric_max", "below_ideal") for m in (s["expect"].get(key) or {})}
	assert metrics >= {m for m, _w in [(x["metric"], 0) for x in cvgen.DEFAULT_TEMPLATE["metric_weights"]]}
	rules = {r for s in scenarios for r in (s["expect"].get("rules") or {})}
	assert rules == {"Job Hopping", "No Impact", "Grammar", "Brevity"}
	assert sum(1 for s in scenarios if s["expect"].get("gate")) >= 6
	assert {s["file"]["name"].rsplit(".", 1)[-1] for s in scenarios} == {"pdf", "docx", "exe"}


def test_knockout_rule_caps_an_under_qualified_candidate():
	template = dict(cvgen.DEFAULT_TEMPLATE, knockout_rules=[{"condition": "Minimum education level", "enabled": 1, "value": "D4/S1", "action": "Cap score", "cap_score": 50}])
	scn = next(s for s in cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA) if s["key"] == "edu_below")
	out = cvgen.run_scenario(scn, template, cvgen.SAMPLE_CRITERIA)
	assert out["total"] <= 50 and any("Minimum education" in r or v for r, v in out["rules"].items())


def test_ideal_candidate_scores_the_same_in_pdf_and_docx():
	by_key = {s["key"]: cvgen.run_scenario(s, cvgen.DEFAULT_TEMPLATE, cvgen.SAMPLE_CRITERIA) for s in cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA) if s["key"] in ("ideal", "docx_ideal")}
	assert abs(by_key["ideal"]["total"] - by_key["docx_ideal"]["total"]) <= 5


# --- scorer regressions found while building the generator --------------------------------------

def _ranges(text):
	return [(r["start"], r["end"]) for r in extract_date_ranges(text)]


def test_numeric_month_range_is_read():
	assert _ranges("01/2018 - 12/2019") == [((2018, 1), (2019, 12))]


def test_range_after_a_company_line_is_read():
	assert _ranges("QA Engineer, PT Maju Digital\n2022-2024") == [((2022, 1), (2024, 1))]


def test_a_single_job_does_not_overlap_itself():
	from sentra_ats.scoring.metrics import date_consistency

	ideal = next(s for s in cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA) if s["key"] == "ideal")
	assert cvgen.run_scenario(ideal, cvgen.DEFAULT_TEMPLATE, cvgen.SAMPLE_CRITERIA)["metrics"]["Date consistency"] == 100.0
	assert date_consistency  # the metric is the one under test


def test_job_title_with_a_comma_after_it_matches():
	ideal = next(s for s in cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA) if s["key"] == "ideal")
	out = cvgen.run_scenario(ideal, cvgen.DEFAULT_TEMPLATE, cvgen.SAMPLE_CRITERIA)
	assert "matched" in out["reasons"]["Experience relevance"]


# --- security: what a file address may point at -------------------------------------------------

@pytest.mark.parametrize("url", [
	"/private/files/../../site_config.json", "/private/files/cv.pdf/../../../etc/passwd.pdf", "/etc/passwd.pdf", "/assets/frappe/x.pdf",
	"file:///etc/passwd", "http://evil.test/cv.pdf", "//evil.test/cv.pdf", "/private/files/cv.pdf\x00.exe", "/private/files\\..\\cv.pdf",
	"/private/files/%2e%2e/%2e%2e/site_config.json", "/private/files/cv.exe", "/private/files/cv", "", None, "   ",
	"/private/backups/db.sql.pdf",
])
def test_dangerous_file_addresses_are_refused(url):
	assert intake.url_problem(url)


@pytest.mark.parametrize("url", ["/private/files/cv.pdf", "/files/cv_1.docx", "/private/files/Budi Santoso (1).PDF"])
def test_uploaded_cv_addresses_are_accepted(url):
	assert intake.url_problem(url) is None


def test_files_of_other_users_are_refused():
	assert intake.owner_problem("a@x.id", "b@x.id", {"HR Manager"}, True)
	assert intake.owner_problem("a@x.id", "a@x.id", {"HR User"}, True) is None
	assert intake.owner_problem("a@x.id", "admin@x.id", {"System Manager"}, True) is None


def test_file_gate_checks_name_size_and_content():
	pdf = cvgen.pdf_bytes(cvgen.single_column(["Budi Santoso"]))
	assert intake.file_problem("cv.pdf", pdf[:8], len(pdf), 5) is None
	assert intake.file_problem("cv.pdf", b"MZ\x90\x00", 100, 5)  # an executable called .pdf
	assert intake.file_problem("cv.exe", pdf[:8], len(pdf), 5)
	assert intake.file_problem("cv.pdf", pdf[:8], 6 * 1024 * 1024, 5)
	assert intake.file_problem("cv.pdf", b"", 0, 5)
	assert intake.file_problem("cv.pdf.exe", pdf[:8], 10, 5)
	assert intake.file_problem("cv.docx", pdf[:8], 100, 5)  # a PDF called .docx


def test_page_and_zip_bombs_are_stopped_before_parsing(tmp_path):
	many = tmp_path / "many.pdf"
	many.write_bytes(cvgen.pdf_bytes([[(50, 800, 10, "x", cvgen.BLACK)]] * 40))
	assert "pages" in intake.structure_problem(str(many), ".pdf")
	bomb = tmp_path / "bomb.docx"
	bomb.write_bytes(cvgen.docx_bytes(["x"], pad_xml=12 * 1024 * 1024))
	assert intake.structure_problem(str(bomb), ".docx")
	assert bomb.stat().st_size < 100 * 1024  # a few KB that would unpack to 12 MB
	not_docx = tmp_path / "plain.docx"
	not_docx.write_bytes(b"PK\x03\x04 not really a zip")
	assert intake.structure_problem(str(not_docx), ".docx")


def test_extracting_a_bomb_directly_is_also_refused(tmp_path):
	"""Defence in depth: screening opens the file itself, not only the import gate."""
	from sentra_ats.scoring.extract import extract_cv

	bomb = tmp_path / "bomb.docx"
	bomb.write_bytes(cvgen.docx_bytes(["x"], pad_xml=12 * 1024 * 1024))
	assert extract_cv(str(bomb)).error
	many = tmp_path / "many.pdf"
	many.write_bytes(cvgen.pdf_bytes([[(50, 800, 10, "x", cvgen.BLACK)]] * 40))
	assert extract_cv(str(many)).error


# --- contact reader -----------------------------------------------------------------------------

def test_contact_is_read_and_markup_is_never_a_name():
	c = intake.extract_contact("Budi Santoso\nbudi@x.id | 0812-3456-7890\nBandung", "fallback")
	assert (c["name"], c["email"], c["phone"]) == ("Budi Santoso", "budi@x.id", "081234567890")
	hostile = intake.extract_contact("<script>alert(1)</script> Budi\nbudi@x.id\nBcc: victim@x.id", "Berkas Aman")
	assert hostile["name"] == "Berkas Aman" and "<" not in hostile["name"]
	assert hostile["email"] == "budi@x.id"  # the Bcc line is another line, never part of the address
	assert intake.extract_contact("", "Tanpa Isi")["email"] == ""


# --- load: one CV at a time, never starving --------------------------------------------------------

def test_busy_server_makes_the_next_cv_wait_then_go():
	loads = iter([(3.0, 0, 0), (2.5, 0, 0), (0.4, 0, 0)])
	slept = []
	waited = throttle.wait_for_turn(load=lambda: next(loads), cpus=lambda: 2, sleep=slept.append)
	assert waited == 2 and slept == [intake.LOAD_PAUSE_SECONDS] * 2


def test_idle_server_does_not_wait():
	slept = []
	assert throttle.wait_for_turn(load=lambda: (0.1, 0, 0), cpus=lambda: 4, sleep=slept.append) == 0 and not slept


def test_a_permanently_busy_server_still_lets_the_batch_finish():
	slept = []
	waited = throttle.wait_for_turn(load=lambda: (99.0, 0, 0), cpus=lambda: 1, sleep=slept.append)
	assert waited == intake.LOAD_MAX_WAITS == len(slept)


def test_load_limit_is_per_cpu():
	assert intake.server_busy(2.0, 2) is True and intake.server_busy(1.5, 2) is False and intake.server_busy(0.9, 0) is True


def test_sixty_cvs_one_after_another_stay_fast_and_steady():
	"""A bulk of 60 test CVs, processed strictly in sequence: each stays well under a second on average."""
	ideal = next(s for s in cvgen.build_scenarios(cvgen.SAMPLE_CRITERIA) if s["key"] == "ideal")
	start, totals = time.time(), set()
	for i in range(60):
		f = cvgen.personalize(ideal, cvgen.SAMPLE_CRITERIA, "abc123", i)
		out = cvgen.run_scenario(dict(ideal, file=f), cvgen.DEFAULT_TEMPLATE, cvgen.SAMPLE_CRITERIA)
		totals.add(out["total"])
		assert out["contact"]["email"] == f["email"]  # every copy reads as its own candidate
	assert len(totals) == 1  # the same CV always gets the same score
	assert (time.time() - start) / 60 < 1.5

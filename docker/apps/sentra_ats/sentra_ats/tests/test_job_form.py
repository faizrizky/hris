"""The job form page: what it saves, and what it refuses. Pure (no frappe site)."""

from types import SimpleNamespace

import pytest

from sentra_ats import job_form

FORM = {"job_title": "QA Engineer", "job_description": "Menguji aplikasi web dan mobile\nserta menulis laporan bug <b>harian</b> untuk tim",
	"required_skills": "SQL, Manual Testing", "min_education": "D4/S1", "min_years_experience": "2", "screening_template": "Umum", "company": "PT A"}


@pytest.fixture
def saved(monkeypatch):
	docs = []

	class Doc(dict):
		name, job_title = "HR-OPN-1", "QA Engineer"

		def insert(self, **kwargs):
			docs.append((dict(self), kwargs))

	fake = SimpleNamespace(form_dict=dict(FORM), new_doc=lambda doctype: Doc())
	monkeypatch.setattr(job_form, "frappe", fake)
	monkeypatch.setattr(job_form, "_", lambda text: text)
	monkeypatch.setattr(job_form, "_start", lambda lang: None)
	monkeypatch.setattr(job_form, "_templates", lambda: ["Umum"])
	monkeypatch.setattr(job_form, "_companies", lambda: ["PT A"])
	monkeypatch.setattr(job_form, "designation_for", lambda title: title)
	monkeypatch.setattr(job_form, "clean_job", lambda form: ({"job_title": form["job_title"], "description": form["job_description"], "required_skills": "SQL"}, None))
	monkeypatch.setattr(job_form, "description_html", lambda text: f"<p>{text}</p>")
	return SimpleNamespace(docs=docs, form=fake.form_dict)


def test_saves_an_open_job_opening_with_the_users_own_rights(saved):
	assert job_form.save() == {"ok": True, "name": "HR-OPN-1", "title": "QA Engineer"}
	(values, how), = saved.docs
	assert how == {}  # never ignore_permissions
	assert values["status"] == "Open" and values["company"] == "PT A" and values["screening_template"] == "Umum"
	assert values["designation"] == "QA Engineer" and values["description"].startswith("<p>")


@pytest.mark.parametrize("field", ["screening_template", "company"])
def test_refuses_a_template_or_company_the_user_cannot_see(saved, field):
	saved.form[field] = "Milik orang lain"
	assert job_form.save()["ok"] is False
	assert saved.docs == []

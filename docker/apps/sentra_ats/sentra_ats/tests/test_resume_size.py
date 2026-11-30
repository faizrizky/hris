from types import SimpleNamespace

import pytest

from sentra_ats.scoring import workflow


class TooBig(Exception):
	pass


def fake(limit, size):
	def throw(message):
		raise TooBig(message)

	row = SimpleNamespace(file_name="cv.pdf", file_size=size)
	db = SimpleNamespace(get_single_value=lambda *a: limit, get_value=lambda *a, **k: row)
	return SimpleNamespace(db=db, throw=throw)


@pytest.mark.parametrize("limit,size,rejected", [(5, 5 * 1024 * 1024, False), (5, 5 * 1024 * 1024 + 1, True), (0, 10**9, False)])
def test_resume_size(monkeypatch, limit, size, rejected):
	monkeypatch.setattr(workflow, "frappe", fake(limit, size))
	monkeypatch.setattr(workflow, "_", lambda text: text)
	if rejected:
		with pytest.raises(TooBig, match="5.1 MB"):
			workflow.check_resume_size("/private/files/cv.pdf")
	else:
		workflow.check_resume_size("/private/files/cv.pdf")

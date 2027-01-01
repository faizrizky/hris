from types import SimpleNamespace

from sentra_ats import uploads


def test_only_the_photo_of_an_employee_the_caller_may_edit(monkeypatch):
	may_edit = [True]
	monkeypatch.setattr(uploads, "frappe", SimpleNamespace(
		db=SimpleNamespace(get_value=lambda dt, filters, field: "EMP-1" if filters == {"user_id": "a@x", "image": "/files/a.jpg"} else None),
		has_permission=lambda *a, **k: may_edit[0]))

	def attach(url="/files/a.jpg", to="a@x", doctype="User"):
		return uploads.is_linked_photo(SimpleNamespace(attached_to_doctype=doctype, attached_to_name=to, file_url=url))

	assert attach()
	assert not attach(url="/files/other.jpg")
	assert not attach(to="boss@x")
	assert not attach(doctype="Employee")
	may_edit[0] = False
	assert not attach()

import json

from sentra_ats.setup import drop_missing_board


def test_drop_missing_board():
	data = json.dumps({"last_view": "List", "Kanban": {"last_kanban_board": "gone"}})
	assert json.loads(drop_missing_board(data, {"Recruitment Stages"})) == {"last_view": "List", "Kanban": {}}
	assert drop_missing_board(data, {"gone"}) is None
	assert drop_missing_board("{}", set()) is None

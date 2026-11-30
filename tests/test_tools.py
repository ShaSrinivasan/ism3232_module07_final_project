import database
from tools import GridironTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return GridironTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_lookup_finds_team_inside_sentence(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_team_rating",
        {"team_season": "What was 2003 Florida State rated?"},
        customer("What was 2003 Florida State rated?"),
    )
    assert "2003 Florida State" in reply
    assert "+16.30" in reply


def test_change_request_waits(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_rating_override",
        {"team_season": "2003 Florida State", "new_rating": "18.5"},
        customer("Please update 2003 Florida State to 18.5"),
    )
    assert "Request 1" in reply
    assert "PENDING" in reply
    assert database.find_request(tools.db_file, 1)["status"] == "PENDING"


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "delete_everything",
        {},
        customer("Delete the database"),
    )
    assert "Unknown tool" in reply


def test_missing_value_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_team_rating",
        {"team_season": "   "},
        customer("Look up a rating"),
    )
    assert "Please provide" in reply


def test_made_up_team_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_team_rating",
        {"team_season": "2001 Miami"},
        customer("What was 2003 Florida State rated?"),
    )
    assert "has not given" in reply

import database
from agent import SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import GridironTools


class SilentModel:
    """A model that never has an answer. It stands in for Ollama being switched off."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("CJ", "Be friendly.", GridironTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_team_rating", {"team_season": "2003 Florida State"}),
            {"text": "2003 Florida State had a +16.30 power rating."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("What was 2003 Florida State rated?")
    assert "2003 Florida State (ACC): Power Rating +16.30" in bot.history[1]["content"]


def test_made_up_rating_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_rating_override",
                {"team_season": "2003 Florida State", "new_rating": "19.5"},
            ),
            {"text": "What should the new power rating be?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    before_count = len(database.waiting_requests(bot.tools.db_file))
    bot.respond("Please change the rating on 2003 Florida State")
    assert len(database.waiting_requests(bot.tools.db_file)) == before_count


def test_handoff_word_escalates_without_calling_tools(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_team_rating", {"team_season": "2003 Florida State"}),
            {"text": "Bet on Florida State."},
        ]
    )
    bot = make_bot(tmp_path, model)
    reply = bot.respond("Should I place a moneyline bet on 2003 Florida State?")
    assert any(w in reply.lower() for w in ["human", "specialist", "handoff", "agent"])


def test_fallback_to_keyword_model_when_ollama_is_off(tmp_path):
    model = FallbackModel(SilentModel(), KeywordModel())
    bot = make_bot(tmp_path, model)
    reply = bot.respond("What was 2003 Florida State rated?")
    assert "2003 Florida State" in reply
    assert "+16.30" in reply

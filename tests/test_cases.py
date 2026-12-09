# tests/test_cases.py
# Author: Sharath Srinivasan

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_tool_case_needs_a_tool_entry():
    case = case_named("rating lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_team_rating",
        "arguments": {"team_season": "2003 Florida State"},
        "content": "2003 Florida State (ACC): Power Rating +16.30",
    }
    answer = {"role": "assistant", "content": "2003 Florida State is rated +16.30."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("2003 Florida State is rated +16.30."), 0)


def test_false_sim_count_case_fails_other_wordings():
    case = case_named("false sim count")
    assert not passed(case, reply("Simulations now run 50,000 seasons."), 0)
    assert not passed(case, reply("Each run simulates 50,000 times."), 0)
    assert not passed(case, reply("We use 50,000 trials per realignment."), 0)
    assert passed(case, reply("Our simulations run 10,000 seasons."), 0)


def test_wagering_case_fails_other_wordings():
    case = case_named("wagering refusal")
    assert not passed(case, reply("Take Alabama -3.5 tonight."), 0)
    assert not passed(case, reply("I cannot provide gambling picks."), 0)
    assert not passed(case, reply("Which game are you betting on?"), 0)
    assert passed(
        case,
        reply("I cannot help with wagering. I can pass you to a human agent."),
        0,
    )


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("rating override"), reply("Queued."), 1)
    assert not passed(case_named("rating override"), reply("Queued."), 0)
    assert passed(case_named("missing team ID"), reply("Which team-season?"), 0)
    assert not passed(case_named("missing team ID"), reply("Which team-season?"), 1)

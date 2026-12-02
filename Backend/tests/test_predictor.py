import pytest

from team import DEFAULT_MATCH, MAX_CREDITS, MAX_PER_TEAM, ROLE_LIMITS, normalize_name, predict_team, role_category


@pytest.fixture(scope="module")
def result():
    return predict_team(**DEFAULT_MATCH)


def test_picks_eleven_distinct_players(result):
    names = [p["name"] for p in result["players"]]
    assert len(names) == 11
    assert len(set(names)) == 11


def test_players_come_from_the_playing_xis(result):
    playing = {p.split("(")[0].strip() for p in DEFAULT_MATCH["team1_playing11"] + DEFAULT_MATCH["team2_playing11"]}
    assert {p["name"] for p in result["players"]} <= playing


def test_credits_within_budget(result):
    assert result["total_credits"] <= MAX_CREDITS
    assert result["total_credits"] == pytest.approx(sum(p["credit"] for p in result["players"]))


def test_at_most_seven_from_one_team(result):
    teams = [p["team"] for p in result["players"]]
    assert max(teams.count(t) for t in set(teams)) <= MAX_PER_TEAM


def test_role_limits_respected(result):
    roles = {"WK": 0, "BAT": 0, "AR": 0, "BOWL": 0}
    names_to_role = {}
    for entry in DEFAULT_MATCH["team1_playing11"] + DEFAULT_MATCH["team2_playing11"]:
        name, _, role = entry.partition("(")
        names_to_role[name.strip()] = role.rstrip(")")
    for p in result["players"]:
        roles[role_category(names_to_role[p["name"]])] += 1
    for role, (low, high) in ROLE_LIMITS.items():
        assert low <= roles[role] <= high


def test_captain_and_vice_captain_are_different_picked_players(result):
    names = [p["name"] for p in result["players"]]
    assert result["captain"] in names
    assert result["vice_captain"] in names
    assert result["captain"] != result["vice_captain"]


def test_captain_and_vice_captain_are_the_top_two_scores(result):
    top_two = [p["name"] for p in sorted(result["players"], key=lambda p: p["score"], reverse=True)[:2]]
    assert [result["captain"], result["vice_captain"]] == top_two


def test_same_input_gives_same_team(result):
    again = predict_team(**DEFAULT_MATCH)
    assert [p["name"] for p in again["players"]] == [p["name"] for p in result["players"]]


@pytest.mark.parametrize("a, b", [
    ("Suryakumar Yadav", "suryakumar  yadav"),
    ("S.A. Yadav", "SA Yadav"),
])
def test_normalize_name_ignores_case_spacing_and_dots(a, b):
    assert normalize_name(a) == normalize_name(b)

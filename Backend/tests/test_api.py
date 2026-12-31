import pytest

from app import app
from team import DEFAULT_MATCH
from update_data import points_table


@pytest.fixture
def client():
    return app.test_client()


def test_predict_returns_a_team(client):
    response = client.post("/api/predict", json=DEFAULT_MATCH)
    assert response.status_code == 200
    body = response.get_json()
    assert len(body["players"]) == 11
    assert body["total_credits"] <= 100


def test_predict_requires_teams_and_venue(client):
    payload = {**DEFAULT_MATCH}
    del payload["venue"]
    assert client.post("/api/predict", json=payload).status_code == 400


@pytest.mark.parametrize("bad_xi", [[], ["Only One"], ["A"] * 10, ["A"] * 12, ["A"] * 10 + [""], "not a list", None])
def test_predict_rejects_a_playing_xi_that_is_not_eleven_names(client, bad_xi):
    payload = {**DEFAULT_MATCH, "team1_playing11": bad_xi}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_predict_rejects_a_non_json_body(client):
    assert client.post("/api/predict", data="nope").status_code == 400


def test_players_include_those_outside_the_current_squads(client):
    players = {p["fullName"]: p for p in client.get("/api/players").get_json()["players"]}
    assert players["MS Dhoni"]["batted"]
    assert players["SL Malinga"]["bowled"]
    assert players["JJ Bumrah"]["name"] == "Jasprit Bumrah"


def test_analyze_requires_both_names(client):
    assert client.post("/analyze", json={"batter": "V Kohli"}).status_code == 400


def test_analyze_unknown_pair_is_404(client):
    response = client.post("/analyze", json={"batter": "Nobody Here", "bowler": "Also Nobody"})
    assert response.status_code == 404


def test_analyze_known_pair(client):
    response = client.post("/analyze", json={"batter": "V Kohli", "bowler": "JJ Bumrah"})
    assert response.status_code == 200
    assert response.get_json()


def test_points_table_falls_back_to_saved_file(client, monkeypatch):
    def down(*args, **kwargs):
        raise ConnectionError("live feed is down")

    monkeypatch.setattr("app.requests.get", down)
    points = client.get("/points_table").get_json()["points"]
    assert len(points) == 10
    assert all("team_name" in team for team in points)


def test_points_table_counts_wins_abandoned_matches_and_run_rate():
    def innings(team, runs):
        return {"team": team, "overs": [{"deliveries": [{"runs": {"total": runs}}] * 6}]}

    won = {"info": {"teams": ["A", "B"], "outcome": {"winner": "A"}}, "innings": [innings("A", 2), innings("B", 1)]}
    washed_out = {"info": {"teams": ["A", "B"], "outcome": {"result": "no result"}}}
    first, second = points_table([won, washed_out])
    assert (first["team_name"], first["played"], first["points"], first["nrr"]) == ("A", 2, "3", "6.000")
    assert (second["team_name"], second["points"], second["no_result"]) == ("B", "1", 1)


def test_deliveries_csv_is_not_served(client):
    assert client.get("/static/deliveries.csv").status_code == 404

import json
import os

import pandas as pd
import pytest

from app import analyze_batter_vs_bowler
from build_stats import BASE_DIR, CACHE_PATH, build, squad_ids
from stats import DATA_DIR, load_deliveries
from team import Dream11Predictor, normalize_name


@pytest.fixture(scope="module")
def deliveries():
    return load_deliveries()


@pytest.fixture(scope="module")
def cache():
    with open(CACHE_PATH, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def predictor():
    return Dream11Predictor(CACHE_PATH, os.path.join(BASE_DIR, "Teams"))


def test_saved_cache_matches_the_data(deliveries, cache):
    """Fails when deliveries.csv or a squad changed and build_stats.py was not run again"""
    matches = pd.read_csv(f"{DATA_DIR}/matches.csv")
    assert json.loads(json.dumps(build(deliveries, matches, squad_ids()))) == cache


def test_head_to_head_is_the_same_in_the_cache_and_the_api(deliveries, cache):
    api = analyze_batter_vs_bowler(deliveries, "V Kohli", "JJ Bumrah")
    cached = cache["batters"]["V Kohli"]["h2h"]["JJ Bumrah"]
    assert (cached["balls"], cached["runs"], cached["dismissals"]) == \
        (api["Balls Faced"], api["Total Runs"], api["Dismissals"])


def test_leg_byes_are_balls_faced_but_wides_are_not(deliveries):
    pair = deliveries[(deliveries["batter"] == "V Kohli") & (deliveries["bowler"] == "JJ Bumrah")]
    result = analyze_batter_vs_bowler(deliveries, "V Kohli", "JJ Bumrah")
    assert result["Balls Faced"] == (pair["extras_type"] != "wides").sum()


def test_swapped_dismissal_columns_are_repaired(deliveries):
    kinds = {"bowled", "caught", "caught and bowled", "hit wicket", "lbw", "stumped",
             "run out", "retired hurt", "retired out", "obstructing the field"}
    assert set(deliveries["dismissal_kind"].dropna()) <= kinds


def test_rohit_does_not_get_mohit_sharmas_bowling(predictor):
    assert predictor.player_id("Rohit Sharma") == "RG Sharma"
    assert predictor.player_id("Rohit Sharma") != predictor.player_id("Mohit Sharma")
    assert predictor.find_squad_info("Mohit Sharma") is None


def test_every_squad_player_has_a_unique_id(predictor):
    ids = [info["scorecard"] for info in predictor.squad_index.values()]
    assert len(ids) == len(set(ids))
    assert all(normalize_name(i) for i in ids)

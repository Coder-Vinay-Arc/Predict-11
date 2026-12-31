"""Build Static/data/stats_cache.json from the ball-by-ball data.

Run it after deliveries.csv or a squad file changes:  python build_stats.py

deliveries.csv has no dates or venues, so those come from Static/data/matches.csv
(match_id, date, venue; taken from the Cricsheet IPL match files, https://cricsheet.org).

Players are identified by their scorecard name: the "Full Name" column of the squad CSVs.
"""
import csv
import glob
import json
import os

import pandas as pd

from stats import DATA_DIR, NOT_OUT, fantasy_points, load_deliveries

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_PATH = os.path.join(DATA_DIR, 'stats_cache.json')
FORM_MATCHES = 5
POINTS_MATCHES = 10
FORM_YEARS = 2      # matches older than this (counted back from the newest one) are not "recent form"

# One name per ground (the part after the first comma is dropped first)
VENUE_ALIASES = {
    'Feroz Shah Kotla': 'Arun Jaitley Stadium',
    'Sardar Patel Stadium': 'Narendra Modi Stadium',
    'M Chinnaswamy Stadium': 'M Chinnaswamy Stadium',
    'Punjab Cricket Association Stadium': 'Punjab Cricket Association IS Bindra Stadium',
}


def venue_name(raw):
    name = str(raw).split(',')[0].strip()
    return VENUE_ALIASES.get(name, name)


def squad_ids():
    ids = set()
    for path in glob.glob(os.path.join(BASE_DIR, 'Teams', '*_squad.csv')):
        with open(path, encoding='utf-8-sig') as f:
            ids.update(row['Full Name'].strip() for row in csv.DictReader(f))
    return ids


def build(deliveries, matches, players, points=None):
    """{'batters': {...}, 'bowlers': {...}, 'points': {...}} for the given scorecard names.

    points (from fantasy_points) can be passed in when it has already been worked out.
    """
    matches = matches.assign(venue=matches['venue'].map(venue_name))
    missing = set(deliveries['match_id']) - set(matches['match_id'])
    if missing:
        raise ValueError(f'matches.csv has no date/venue for {len(missing)} matches, e.g. {min(missing)}')
    since = (pd.to_datetime(matches.loc[matches['match_id'].isin(deliveries['match_id']), 'date']).max()
             - pd.DateOffset(years=FORM_YEARS)).strftime('%Y-%m-%d')

    # One row per batter per match; "out" also covers being run out without facing a ball
    batting = deliveries.groupby(['batter', 'match_id']).agg(runs=('batsman_runs', 'sum'), balls=('faced', 'sum'))
    batting.index.names = ['player', 'match_id']
    gone = deliveries[deliveries['player_dismissed'].notna() & ~deliveries['dismissal_kind'].isin(NOT_OUT)]
    outs = gone.groupby(['player_dismissed', 'match_id']).size().rename('outs')
    outs.index.names = ['player', 'match_id']
    batting = batting.join(outs, how='outer').fillna(0).reset_index().merge(matches, on='match_id')

    bowling = deliveries.groupby(['bowler', 'match_id']).agg(
        balls=('legal', 'sum'), runs=('conceded', 'sum'), wickets=('wicket', 'sum'))
    bowling.index.names = ['player', 'match_id']
    bowling = bowling.reset_index().merge(matches, on='match_id')

    pairs = deliveries[deliveries['batter'].isin(players) & deliveries['bowler'].isin(players)]
    pairs = pairs.assign(out=pairs['wicket'] & (pairs['player_dismissed'] == pairs['batter']))
    pairs = pairs.groupby(['batter', 'bowler']).agg(
        faced=('faced', 'sum'), legal=('legal', 'sum'), runs=('batsman_runs', 'sum'), conceded=('conceded', 'sum'),
        fours=('four', 'sum'), sixes=('six', 'sum'), dismissals=('out', 'sum')).reset_index()

    cache = {'batters': {}, 'bowlers': {}, 'points': {}}

    def entry(kind, player):
        return cache[kind].setdefault(player, {'h2h': {}, 'venue': {}, 'form': []})

    for row in pairs.itertuples():
        entry('batters', row.batter)['h2h'][row.bowler] = {
            'balls': int(row.faced), 'runs': int(row.runs), 'fours': int(row.fours),
            'sixes': int(row.sixes), 'dismissals': int(row.dismissals)}
        entry('bowlers', row.bowler)['h2h'][row.batter] = {
            'balls': int(row.legal), 'runs': int(row.conceded), 'wickets': int(row.dismissals)}

    for kind, table, columns in (('batters', batting, ('runs', 'balls', 'outs')),
                                 ('bowlers', bowling, ('balls', 'runs', 'wickets'))):
        table = table[table['player'].isin(players)].sort_values(['date', 'match_id'])
        for (player, venue), games in table.groupby(['player', 'venue']):
            entry(kind, player)['venue'][venue] = {'innings': len(games), **{c: int(games[c].sum()) for c in columns}}
        for player, games in table[(table['date'] >= since) & (table['balls'] > 0)].groupby('player'):
            entry(kind, player)['form'] = [
                {'date': g.date, **{c: int(getattr(g, c)) for c in columns}}
                for g in games.tail(FORM_MATCHES).itertuples()]

    # Dream11 points of each player's latest matches
    if points is None:
        points = fantasy_points(deliveries)
    points = points[points['player'].isin(players)].merge(matches, on='match_id').sort_values(['date', 'match_id'])
    for player, games in points[points['date'] >= since].groupby('player'):
        cache['points'][player] = [int(value) for value in games['points'].tail(POINTS_MATCHES)]
    return cache


def main():
    cache = build(load_deliveries(), pd.read_csv(os.path.join(DATA_DIR, 'matches.csv')), squad_ids())
    with open(CACHE_PATH, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cache, f, separators=(',', ':'), sort_keys=True)
    print(f"{len(cache['batters'])} batters, {len(cache['bowlers'])} bowlers -> {CACHE_PATH}")


if __name__ == '__main__':
    main()

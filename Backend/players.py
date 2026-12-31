"""Every player in the ball-by-ball data, for the head-to-head search.

This is separate from the squad files used for predictions: retired and released players are included.
"""
import csv
import glob
import os

import pandas as pd

from stats import DATA_DIR

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def squad_players():
    """scorecard name -> display name, team and role of the players in the current squads"""
    players = {}
    for path in glob.glob(os.path.join(BASE_DIR, 'Teams', '*_squad.csv')):
        team = os.path.basename(path).replace('_squad.csv', '').replace('-', ' ').title()
        with open(path, encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                players[row['Full Name'].strip()] = {'name': row['Name'].strip(), 'team': team, 'role': row['Role']}
    return players


def all_players():
    df = pd.read_csv(os.path.join(DATA_DIR, 'deliveries.csv'),
                     usecols=['match_id', 'batter', 'bowler', 'batting_team', 'bowling_team'])
    dates = pd.read_csv(os.path.join(DATA_DIR, 'matches.csv'), usecols=['match_id', 'date'])

    # One row per player per match, batting or bowling
    batted = df[['match_id', 'batter', 'batting_team']].set_axis(['match_id', 'player', 'team'], axis=1)
    bowled = df[['match_id', 'bowler', 'bowling_team']].set_axis(['match_id', 'player', 'team'], axis=1)
    games = pd.concat([batted, bowled]).drop_duplicates(['match_id', 'player']).merge(dates, on='match_id')
    latest = games.sort_values(['date', 'match_id']).groupby('player').last()
    count = games.groupby('player').size()

    batters, bowlers = set(df['batter']), set(df['bowler'])
    squads = squad_players()
    players = []
    for player, row in latest.iterrows():
        squad = squads.get(player)
        players.append({
            'name': squad['name'] if squad else player,
            'fullName': player,                 # the name /analyze expects
            'team': squad['team'] if squad else row['team'],
            'role': squad['role'] if squad else None,
            'lastSeason': int(row['date'][:4]),
            'matches': int(count[player]),
            'batted': player in batters,
            'bowled': player in bowlers,
        })
    return players

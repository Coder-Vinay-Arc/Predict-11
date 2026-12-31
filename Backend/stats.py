"""Ball-by-ball data and the cricket definitions shared by the API and the stats cache builder."""
import os
from collections import defaultdict

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Static', 'data')

# Dismissals that count as the bowler's wicket (a run out, for example, does not)
BOWLER_WICKETS = ('bowled', 'caught', 'caught and bowled', 'hit wicket', 'lbw', 'stumped')
NOT_OUT = ('retired hurt',)


def load_deliveries(path=os.path.join(DATA_DIR, 'deliveries.csv')):
    """The ball-by-ball file, cleaned, with one flag column for each thing that gets counted"""
    df = pd.read_csv(path, usecols=['match_id', 'inning', 'over', 'batter', 'bowler', 'non_striker', 'batsman_runs',
                                    'extra_runs', 'extras_type', 'player_dismissed', 'dismissal_kind', 'fielder'])
    # Super overs do not count towards career numbers
    df = df[df['inning'] <= 2].copy()

    # Some matches have the last two columns the wrong way round (a player's name under dismissal_kind)
    swapped = df['player_dismissed'].isin(BOWLER_WICKETS + NOT_OUT + ('run out', 'retired out', 'obstructing the field'))
    df.loc[swapped, ['player_dismissed', 'dismissal_kind']] = \
        df.loc[swapped, ['dismissal_kind', 'player_dismissed']].to_numpy()

    wide = df['extras_type'].eq('wides')
    no_ball = df['extras_type'].eq('noballs')
    df['faced'] = ~wide                        # a batter faces no-balls, byes and leg byes, but not wides
    df['legal'] = ~(wide | no_ball)            # balls that count towards a bowler's over
    df['conceded'] = df['batsman_runs'] + df['extra_runs'].where(wide | no_ball, 0)
    df['wicket'] = df['dismissal_kind'].isin(BOWLER_WICKETS)
    df['four'] = df['batsman_runs'].eq(4)
    df['six'] = df['batsman_runs'].eq(6)
    return df


def fantasy_points(df):
    """Dream11 T20 points of every player in every match: columns player, match_id, points.

    A player is counted for a match when the data shows them batting, bowling or fielding in it.
    Roles are not in the data, so the duck and strike-rate points apply to everyone, and a run out
    with only one fielder recorded gives that fielder all 12 points.
    """
    keys = ['player', 'match_id']
    parts = []

    def add(players, matches, values):
        parts.append(pd.DataFrame({'player': list(players), 'match_id': list(matches), 'points': list(values)}))

    # Batting: runs, boundary bonuses, milestones, duck and strike rate
    bat = df.groupby(['batter', 'match_id']).agg(
        runs=('batsman_runs', 'sum'), balls=('faced', 'sum'), fours=('four', 'sum'), sixes=('six', 'sum'))
    bat.index.names = keys
    out = df[df['player_dismissed'].notna() & ~df['dismissal_kind'].isin(NOT_OUT)]
    out = out.groupby(['player_dismissed', 'match_id']).size()
    out.index.names = keys
    bat = bat.join(out.rename('outs'), how='outer').fillna(0).reset_index()
    rate = bat['runs'] / bat['balls'].where(bat['balls'] > 0) * 100
    milestone = sum((bat['runs'] >= at) * step for at, step in ((25, 4), (50, 4), (75, 4), (100, 4)))
    speed = ((rate > 170) * 6 + ((rate > 150) & (rate <= 170)) * 4 + ((rate >= 130) & (rate <= 150)) * 2
             - (rate < 50) * 6 - ((rate >= 50) & (rate < 60)) * 4 - ((rate >= 60) & (rate <= 70)) * 2)
    duck = -2 * ((bat['runs'] == 0) & (bat['outs'] > 0))
    add(bat['player'], bat['match_id'], bat['runs'] + 4 * bat['fours'] + 6 * bat['sixes'] + milestone
        + duck + speed.where(bat['balls'] >= 10, 0))

    # Bowling: dots, wickets, hauls, economy and maidens
    balls = df.assign(dot=df['legal'] & df['conceded'].eq(0),
                      clean=df['dismissal_kind'].isin(('bowled', 'lbw')))
    bowl = balls.groupby(['bowler', 'match_id']).agg(
        balls=('legal', 'sum'), runs=('conceded', 'sum'), wickets=('wicket', 'sum'),
        clean=('clean', 'sum'), dots=('dot', 'sum')).reset_index()
    economy = bowl['runs'] / bowl['balls'].where(bowl['balls'] > 0) * 6
    rates = ((economy < 5) * 6 + ((economy >= 5) & (economy < 6)) * 4 + ((economy >= 6) & (economy <= 7)) * 2
             - ((economy >= 10) & (economy <= 11)) * 2 - ((economy > 11) & (economy <= 12)) * 4
             - (economy > 12) * 6)
    haul = (bowl['wickets'] == 3) * 4 + (bowl['wickets'] == 4) * 8 + (bowl['wickets'] >= 5) * 12
    add(bowl['bowler'], bowl['match_id'],
        bowl['dots'] + 30 * bowl['wickets'] + 8 * bowl['clean'] + haul + rates.where(bowl['balls'] >= 12, 0))
    overs = df.groupby(['bowler', 'match_id', 'inning', 'over'])[['legal', 'conceded']].sum()
    maidens = overs[(overs['legal'] == 6) & (overs['conceded'] == 0)].reset_index()
    add(maidens['bowler'], maidens['match_id'], [12] * len(maidens))

    # Fielding: catches (8, plus 4 for three in a match), stumpings (12), run outs (12 direct, else 6 each)
    wickets = df[df['dismissal_kind'].isin(('caught', 'caught and bowled', 'stumped', 'run out'))]
    fielded = defaultdict(float)
    catches = defaultdict(int)
    for match, kind, bowler, fielder in zip(wickets['match_id'], wickets['dismissal_kind'],
                                            wickets['bowler'], wickets['fielder']):
        names = fielder.split(', ') if isinstance(fielder, str) else []
        if kind in ('caught', 'caught and bowled'):
            for name in names or [bowler]:
                fielded[name, match] += 8
                catches[name, match] += 1
        else:
            for name in names:
                fielded[name, match] += 12 if kind == 'stumped' or len(names) == 1 else 6
    for key, count in catches.items():
        if count >= 3:
            fielded[key] += 4
    add([k[0] for k in fielded], [k[1] for k in fielded], fielded.values())

    # 4 points for playing
    seen = [bat[keys], bowl.rename(columns={'bowler': 'player'})[keys],
            df[['non_striker', 'match_id']].set_axis(keys, axis=1),
            pd.DataFrame([k for k in fielded], columns=keys)]
    seen = pd.concat(seen).drop_duplicates()
    add(seen['player'], seen['match_id'], [4] * len(seen))

    return pd.concat(parts).groupby(keys, as_index=False)['points'].sum()

"""Ball-by-ball data and the cricket definitions shared by the API and the stats cache builder."""
import os

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Static', 'data')

# Dismissals that count as the bowler's wicket (a run out, for example, does not)
BOWLER_WICKETS = ('bowled', 'caught', 'caught and bowled', 'hit wicket', 'lbw', 'stumped')
NOT_OUT = ('retired hurt',)


def load_deliveries(path=os.path.join(DATA_DIR, 'deliveries.csv')):
    """The ball-by-ball file, cleaned, with one flag column for each thing that gets counted"""
    df = pd.read_csv(path, usecols=['match_id', 'inning', 'batter', 'bowler', 'batsman_runs', 'extra_runs',
                                    'extras_type', 'player_dismissed', 'dismissal_kind'])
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

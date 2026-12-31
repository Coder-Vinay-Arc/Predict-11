"""Add the IPL matches that deliveries.csv does not have yet, from Cricsheet.

Download https://cricsheet.org/downloads/ipl_json.zip and run:

    python update_data.py path/to/ipl_json.zip
    python build_stats.py

Matches already in deliveries.csv are left as they are.
"""
import csv
import json
import os
import sys
import zipfile

import pandas as pd

from stats import DATA_DIR

DELIVERIES_PATH = os.path.join(DATA_DIR, 'deliveries.csv')
MATCHES_PATH = os.path.join(DATA_DIR, 'matches.csv')
COLUMNS = ['match_id', 'inning', 'batting_team', 'bowling_team', 'over', 'ball', 'batter', 'bowler', 'non_striker',
           'batsman_runs', 'extra_runs', 'total_runs', 'extras_type', 'is_wicket', 'player_dismissed',
           'dismissal_kind', 'fielder']
# When a ball has more than one kind of extra, the first of these is recorded
EXTRAS = ('wides', 'noballs', 'byes', 'legbyes', 'penalty')


def match_rows(match_id, match):
    """One row per ball of a Cricsheet match, in the columns of deliveries.csv"""
    teams = match['info']['teams']
    for inning, innings in enumerate(match.get('innings', []), start=1):
        batting = innings['team']
        bowling = next(t for t in teams if t != batting)
        for over in innings.get('overs', []):
            for ball, delivery in enumerate(over['deliveries'], start=1):
                extras = delivery.get('extras', {})
                wicket = (delivery.get('wickets') or [{}])[0]
                yield [match_id, inning, batting, bowling, over['over'], ball, delivery['batter'], delivery['bowler'],
                       delivery['non_striker'], delivery['runs']['batter'], delivery['runs']['extras'],
                       delivery['runs']['total'], next((e for e in EXTRAS if e in extras), None),
                       int(bool(wicket)), wicket.get('player_out'), wicket.get('kind'),
                       ', '.join(f['name'] for f in wicket.get('fielders', []) if 'name' in f) or None]


def main(zip_path):
    have = set(pd.read_csv(DELIVERIES_PATH, usecols=['match_id'])['match_id'])
    rows, matches = [], []
    with zipfile.ZipFile(zip_path) as archive:
        names = sorted((n for n in archive.namelist() if n.endswith('.json')), key=lambda n: int(n[:-5]))
        for name in names:
            match_id = int(name[:-5])
            if match_id in have:
                continue
            match = json.loads(archive.read(name))
            balls = list(match_rows(match_id, match))
            if balls:       # abandoned matches have none
                rows.extend(balls)
                matches.append([match_id, match['info']['dates'][0], match['info']['venue']])

    if not rows:
        print('deliveries.csv is already up to date')
        return

    with open(DELIVERIES_PATH, 'rb') as f:
        f.seek(-2, os.SEEK_END)
        tail = f.read()
    newline = '\r\n' if tail.endswith(b'\r\n') else '\n'
    for path, new_rows in ((DELIVERIES_PATH, rows), (MATCHES_PATH, matches)):
        with open(path, 'a', encoding='utf-8', newline='') as f:
            if path == DELIVERIES_PATH and not tail.endswith(b'\n'):
                f.write(newline)
            csv.writer(f, lineterminator=newline).writerows(new_rows)
    print(f'Added {len(matches)} matches ({len(rows)} balls), up to {max(m[1] for m in matches)}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

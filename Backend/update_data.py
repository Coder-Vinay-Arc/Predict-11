"""Add the IPL matches that deliveries.csv does not have yet, from Cricsheet, and save the latest results and table.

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
RESULTS_PATH = os.path.join(DATA_DIR, 'results.json')
RECENT_RESULTS = 6
POINTS_PATH = os.path.join(DATA_DIR, 'points_table.json')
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


def innings_score(innings):
    """'178/6 (20)' for one innings"""
    balls = [ball for over in innings.get('overs', []) for ball in over['deliveries']]
    runs = sum(ball['runs']['total'] for ball in balls)
    wickets = sum(1 for ball in balls for w in ball.get('wickets', []) if w['kind'] != 'retired hurt')
    legal = sum(1 for ball in balls if not {'wides', 'noballs'} & set(ball.get('extras', {})))
    overs = f'{legal // 6}.{legal % 6}' if legal % 6 else f'{legal // 6}'
    return f'{runs}/{wickets} ({overs})'


def result_text(outcome):
    if 'winner' in outcome:
        (unit, margin), = outcome.get('by', {'runs': None}).items()
        if margin is None:
            return f"{outcome['winner']} won"
        unit = unit if margin != 1 else unit[:-1]
        return f"{outcome['winner']} won by {margin} {unit}"
    if 'eliminator' in outcome:
        return f"Tied, {outcome['eliminator']} won the super over"
    return 'No result' if outcome.get('result') == 'no result' else 'Match tied'


def match_result(match_id, match):
    """One finished match, in the shape the Matches page reads"""
    info = match['info']
    event = info.get('event', {})
    name = event.get('stage') or f"Match {event.get('match_number', '')}".strip()
    scores = {}
    for innings in match.get('innings', [])[:2]:
        scores[innings['team']] = innings_score(innings)
    return {
        'game_id': match_id,
        'match_full_name': f"{name}, IPL {info['dates'][0][:4]}",
        'game_date_time': info['dates'][0],
        'venue': info['venue'],
        'teams': [{'team_name': team, 'score': scores.get(team)} for team in info['teams']],
        'result': result_text(info.get('outcome', {})),
    }


def save_results(archive, names):
    matches = [(int(n[:-5]), json.loads(archive.read(n))) for n in names]
    matches.sort(key=lambda m: (m[1]['info']['dates'][0], m[0]), reverse=True)
    with open(RESULTS_PATH, 'w', encoding='utf-8', newline='\n') as f:
        json.dump([match_result(*m) for m in matches[:RECENT_RESULTS]], f, indent=2)


def points_table(matches):
    """League standings from one season's matches (playoffs are ignored).

    Net run rate: runs per over scored minus conceded. A side bowled out is charged all its overs,
    a rain-affected match uses the revised target, and matches without a result are left out.
    """
    table = {}
    for match in matches:
        info, outcome = match['info'], match['info']['outcome']
        if 'stage' in info.get('event', {}):
            continue
        rows = [table.setdefault(team, dict(played=0, won=0, lost=0, tied=0, no_result=0, points=0,
                                            scored=0, faced=0, conceded=0, bowled=0))
                for team in info['teams']]
        for row in rows:
            row['played'] += 1
        winner = outcome.get('winner') or outcome.get('eliminator')
        if not winner:                                  # abandoned: a point each
            for row in rows:
                row['no_result'] += 1
                row['points'] += 1
            continue
        for team, row in zip(info['teams'], rows):
            row['won' if team == winner else 'lost'] += 1
            row['points'] += 2 if team == winner else 0

        first, second = match['innings'][:2]
        target = second.get('target', {})
        quota = info.get('overs', 20) * 6
        for innings, other in ((first, second), (second, first)):
            balls = [ball for over in innings['overs'] for ball in over['deliveries']]
            runs = sum(ball['runs']['total'] for ball in balls)
            legal = sum(1 for ball in balls if not {'wides', 'noballs'} & set(ball.get('extras', {})))
            wickets = sum(1 for ball in balls for w in ball.get('wickets', []) if w['kind'] != 'retired hurt')
            overs = int(float(target.get('overs', quota / 6))) * 6      # overs the chase was allowed
            if outcome.get('method') and innings is first:
                runs, legal = target['runs'] - 1, overs
            elif wickets >= 10:
                legal = overs if innings is second else quota
            batting = table[innings['team']]
            bowling = table[other['team']]
            batting['scored'] += runs
            batting['faced'] += legal
            bowling['conceded'] += runs
            bowling['bowled'] += legal

    for row in table.values():
        row['nrr'] = (row['scored'] / row['faced'] - row['conceded'] / row['bowled']) * 6 if row['faced'] else 0
    order = sorted(table, key=lambda t: (-table[t]['points'], -table[t]['nrr']))
    return [{'team_name': team, 'position': str(position),
             **{key: table[team][key] for key in ('played', 'won', 'lost', 'tied', 'no_result')},
             'points': str(table[team]['points']), 'nrr': f"{table[team]['nrr']:.3f}"}
            for position, team in enumerate(order, start=1)]


def save_points_table(archive, names):
    matches = [json.loads(archive.read(n)) for n in names]
    season = max(m['info']['dates'][0] for m in matches)[:4]
    rows = points_table([m for m in matches if m['info']['dates'][0].startswith(season)])
    if rows:
        # The nesting is the one the live points-table feed uses
        with open(POINTS_PATH, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'season': season, 'table': [{'table': [{'group': rows}]}]}, f, indent=2)


def main(zip_path):
    have = set(pd.read_csv(DELIVERIES_PATH, usecols=['match_id'])['match_id'])
    rows, matches = [], []
    with zipfile.ZipFile(zip_path) as archive:
        names = sorted((n for n in archive.namelist() if n.endswith('.json')), key=lambda n: int(n[:-5]))
        save_results(archive, names[-30:])     # ids grow with time, so the latest are among these
        save_points_table(archive, names[-150:])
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

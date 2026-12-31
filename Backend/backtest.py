"""Replay past IPL matches and score the predicted elevens with Dream11 points.

    python backtest.py path/to/ipl_json.zip        (https://cricsheet.org/downloads/ipl_json.zip)
    python backtest.py path/to/ipl_json.zip 100    tune on 100 matches and test on the latest 100

For every match the ratings use only matches played on earlier days, and the scoring code is the one in team.py.

What differs from the live app:
- Credit values for past seasons are not known, so every player gets the same one (no credit prior or budget).
- The players to choose from are the ones Cricsheet lists for the match (including impact players).
- Roles are worked out from each player's earlier matches.
"""
import json
import sys
import zipfile
from collections import defaultdict
from itertools import groupby

import numpy as np
import pandas as pd

import team
from build_stats import build, venue_name
from stats import BOWLER_WICKETS, DATA_DIR, load_deliveries
from stats import fantasy_points as data_points

TUNE_SEASONS = ('2023', '2024')     # weights are chosen on these...
TEST_SEASONS = ('2025', '2026')     # ...and every method is compared on these
RECENT = 10


def fantasy_points(match, roles):
    """Dream11 T20 points of everyone listed for the match"""
    points = {p: 4.0 for squad in match['info']['players'].values() for p in squad}
    bat = defaultdict(lambda: [0, 0, False])        # runs, balls, out
    bowl = defaultdict(lambda: [0, 0, 0])           # legal balls, runs, wickets
    catches = defaultdict(int)

    def add(player, value):
        if player in points:        # substitute fielders are not part of the eleven
            points[player] += value

    for innings in match.get('innings', [])[:2]:
        for over in innings.get('overs', []):
            legal, conceded = defaultdict(int), defaultdict(int)
            for ball in over['deliveries']:
                batter, bowler, extras = ball['batter'], ball['bowler'], ball.get('extras', {})
                runs = ball['runs']['batter']
                against = runs + extras.get('wides', 0) + extras.get('noballs', 0)
                bat[batter][0] += runs
                bat[batter][1] += 'wides' not in extras
                add(batter, runs + (4 if runs == 4 else 6 if runs == 6 else 0))
                bowl[bowler][1] += against
                conceded[bowler] += against
                if 'wides' not in extras and 'noballs' not in extras:
                    bowl[bowler][0] += 1
                    legal[bowler] += 1
                    add(bowler, 1 if against == 0 else 0)
                for wicket in ball.get('wickets', []):
                    kind, out = wicket['kind'], wicket['player_out']
                    fielders = [f['name'] for f in wicket.get('fielders', []) if 'name' in f]
                    if kind != 'retired hurt':
                        bat[out][2] = True
                    if kind in BOWLER_WICKETS:
                        bowl[bowler][2] += 1
                        add(bowler, 30 + (8 if kind in ('bowled', 'lbw') else 0))
                    if kind in ('caught', 'caught and bowled'):
                        for name in fielders or [bowler]:
                            add(name, 8)
                            catches[name] += 1
                    elif kind == 'stumped':
                        for name in fielders:
                            add(name, 12)
                    elif kind == 'run out':
                        for name in fielders:
                            add(name, 12 if len(fielders) == 1 else 6)
            for bowler, balls in legal.items():
                if balls == 6 and conceded[bowler] == 0:
                    add(bowler, 12)

    for player, (runs, balls, out) in bat.items():
        add(player, next((bonus for at, bonus in ((100, 16), (75, 12), (50, 8), (25, 4)) if runs >= at), 0))
        if roles.get(player) != 'Bowler':
            if runs == 0 and out:
                add(player, -2)
            if balls >= 10:
                rate = runs / balls * 100
                add(player, 6 if rate > 170 else 4 if rate > 150 else 2 if rate >= 130 else
                    -6 if rate < 50 else -4 if rate < 60 else -2 if rate <= 70 else 0)
    for player, (balls, runs, wickets) in bowl.items():
        add(player, {0: 0, 1: 0, 2: 0, 3: 4, 4: 8}.get(wickets, 12))
        if balls >= 12:
            economy = runs / balls * 6
            add(player, 6 if economy < 5 else 4 if economy < 6 else 2 if economy <= 7 else
                -6 if economy > 12 else -4 if economy > 11 else -2 if economy >= 10 else 0)
    for player, count in catches.items():
        if count >= 3:
            add(player, 4)
    return points


class History:
    """What was known about each player before the day being predicted"""

    def __init__(self):
        self.matches = defaultdict(int)
        self.faced = defaultdict(int)
        self.bowled_in = defaultdict(int)
        self.keepers = set()
        self.points = defaultdict(list)

    def role(self, player):
        if player in self.keepers:
            return 'WK-Batter'
        played = self.matches.get(player, 0)
        if played and self.bowled_in.get(player, 0) / played >= 0.5:
            return 'All-Rounder' if self.faced.get(player, 0) / played >= 8 else 'Bowler'
        return 'Batter'

    def add(self, match, points):
        for player, value in points.items():
            self.matches[player] += 1
            self.points[player].append(value)
        bowlers = set()
        for innings in match.get('innings', [])[:2]:
            for over in innings.get('overs', []):
                for ball in over['deliveries']:
                    bowlers.add(ball['bowler'])
                    self.faced[ball['batter']] += 'wides' not in ball.get('extras', {})
                    for wicket in ball.get('wickets', []):
                        if wicket['kind'] == 'stumped':
                            self.keepers.update(f['name'] for f in wicket.get('fielders', []) if 'name' in f)
        for player in bowlers:
            self.bowled_in[player] += 1


def valid_elevens(names, roles, sides):
    """Every eleven that follows the role and team limits, relaxed the same way team.py relaxes them"""
    combos = team.combination_indexes(len(names), team.TEAM_SIZE)
    for role_limits, max_per_team in ((team.ROLE_LIMITS, team.MAX_PER_TEAM),
                                      ({}, team.MAX_PER_TEAM), ({}, team.TEAM_SIZE)):
        valid = np.ones(len(combos), dtype=bool)
        for role, (low, high) in role_limits.items():
            count = team.sum_per_combination([team.role_category(roles[n]) == role for n in names], combos)
            valid &= (count >= low) & (count <= high)
        for side in set(sides.values()):
            valid &= team.sum_per_combination([sides[n] == side for n in names], combos) <= max_per_team
        if valid.any():
            return combos[valid]


def pick(scores, names, elevens):
    """The highest rated eleven, best first (so the first two are captain and vice-captain)"""
    values = np.array([scores[n] for n in names])
    chosen = elevens[int(team.sum_per_combination(values, elevens).argmax())]
    return [names[i] for i in sorted(chosen, key=lambda i: -values[i])]


def team_points(eleven, actual):
    return sum(actual[p] for p in eleven) + actual[eleven[0]] + 0.5 * actual[eleven[1]]


def point_in_time_predictor(players, day, deliveries, matches, points):
    """A team.py predictor that has only seen the matches before the given day"""
    earlier = matches[matches['date'] < day]
    rows = deliveries[deliveries['match_id'].isin(earlier['match_id'])]
    rows = rows[rows['batter'].isin(players) | rows['bowler'].isin(players)
                | rows['player_dismissed'].isin(players)]
    cache = build(rows, earlier, set(players), points)
    predictor = team.Dream11Predictor.__new__(team.Dream11Predictor)
    predictor.batter_data, predictor.bowler_data = cache['batters'], cache['bowlers']
    predictor.points_data = cache['points']
    predictor.squad_index = {}      # the names used here already are scorecard names
    predictor.reset()
    return predictor


def weight_grid(step=4):
    return [{'h2h': h / step, 'venue': v / step, 'form': f / step, 'points': (step - h - v - f) / step, 'credits': 0.5}
            for h in range(step + 1) for v in range(step + 1 - h) for f in range(step + 1 - h - v)]


def label(weights):
    return ' / '.join(f"{part} {weights[part]:.2f}" for part in ('h2h', 'venue', 'form', 'points') if weights[part])


def rate_all(predictor, names, variants, elevens):
    """The picked eleven (best first) for every set of weights, checking all the elevens at once"""
    scores = np.empty((len(names), len(variants)), dtype=np.float32)
    for column, weights in enumerate(variants.values()):
        team.WEIGHTS.update(weights)
        predictor.compute_ratings(names)
        scores[:, column] = [predictor.player_scores[n] for n in names]
    member = np.zeros((len(elevens), len(names)), dtype=np.float32)
    member[np.arange(len(elevens))[:, None], elevens] = 1
    best = (member @ scores).argmax(axis=0)
    return {name: [names[i] for i in sorted(elevens[row], key=lambda i: -scores[i, column])]
            for column, (name, row) in enumerate(zip(variants, best))}


def main(zip_path, latest=None):
    deliveries = load_deliveries()
    matches = pd.read_csv(f'{DATA_DIR}/matches.csv')
    with zipfile.ZipFile(zip_path) as archive:
        games = [(int(n[:-5]), json.loads(archive.read(n))) for n in archive.namelist() if n.endswith('.json')]
    games.sort(key=lambda g: (g[1]['info']['dates'][0], g[0]))

    current = dict(team.WEIGHTS)
    single = [{'h2h': h, 'venue': v, 'form': f, 'points': p, 'credits': 0.5}
              for h, v, f, p in ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))]
    variants = {label(w): w for w in single + weight_grid()}
    old = {'h2h': 0.3, 'venue': 0.3, 'form': 0.4, 'points': 0, 'credits': 0.5}
    variants[label(old)] = old

    def playable(seasons):
        ids = [match_id for match_id, match in games
               if len(match.get('innings', [])) >= 2 and match['info']['dates'][0][:4] in seasons]
        return ids[-latest:] if latest else ids

    tune_ids, test_ids = set(playable(TUNE_SEASONS)), playable(TEST_SEASONS)
    chosen = tune_ids | set(test_ids)
    points = data_points(deliveries)
    results = []
    history = History()
    for day, todays in groupby(games, key=lambda g: g[1]['info']['dates'][0]):
        todays = list(todays)
        scored = []
        for match_id, match in todays:
            info = match['info']
            listed = [p for squad in info['players'].values() for p in squad]
            roles = {p: history.role(p) for p in listed}
            actual = fantasy_points(match, roles)
            scored.append((match, actual))
            if match_id not in chosen:
                continue

            sides = {p: side for side, squad in info['players'].items() for p in squad}
            predictor = point_in_time_predictor(listed, day, deliveries, matches, points)
            entries = [f'{p}({roles[p]})' for p in listed]
            first, second = info['teams']
            team.WEIGHTS.update(current)
            app_team = predictor.predict_dream11(
                first, second, venue_name(info['venue']),
                [e for e, p in zip(entries, listed) if sides[p] == first],
                [e for e, p in zip(entries, listed) if sides[p] == second])[0]

            elevens = valid_elevens(listed, roles, sides)
            row = {'id': match_id, 'app': team_points([p for p, _ in app_team], actual)}
            for name, eleven in rate_all(predictor, listed, variants, elevens).items():
                row[name] = team_points(eleven, actual)
            team.WEIGHTS.update(current)

            recent = {p: float(np.mean(history.points[p][-RECENT:])) if history.points.get(p) else 0.0
                      for p in listed}
            row['recent'] = team_points(pick(recent, listed, elevens), actual)
            values = np.array([actual[p] for p in listed])
            sums = team.sum_per_combination(values, elevens)
            row['random'] = sums.mean() * (1 + 1.5 / team.TEAM_SIZE)
            row['best'] = team_points(pick(actual, listed, elevens), actual)
            results.append(row)
            if len(results) % 10 == 0:
                print(f'{len(results)}/{len(chosen)} matches done', flush=True)
        for match, actual in scored:
            history.add(match, actual)

    table = pd.DataFrame(results)
    tune, test = table[table['id'].isin(tune_ids)], table[table['id'].isin(test_ids)]
    tuned = max((label(w) for w in weight_grid()), key=lambda name: tune[name].mean())
    print(f'\n{len(tune)} matches to tune on {TUNE_SEASONS}, {len(test)} to test on {TEST_SEASONS}')
    print('Best weights on the tuning matches:')
    for name in sorted((label(w) for w in weight_grid()), key=lambda n: -tune[n].mean())[:5]:
        print(f'  {tune[name].mean():6.0f}  {name}')
    print()
    print(f"{'on the test matches':58}{'points':>7}{'% of best':>11}{'vs recent average (95% range)':>33}")
    rows = [('Random valid eleven', 'random'), (f'Best recent fantasy average (last {RECENT})', 'recent'),
            (f'This app: {label(current)}', 'app'), (f'Old weights: {label(old)}', label(old)),
            (f'Best on tuning matches: {tuned}', tuned),
            ('Only head-to-head', label(single[0])), ('Only venue', label(single[1])),
            ('Only form', label(single[2])), ('Only recent points', label(single[3])),
            ('Best possible eleven (hindsight)', 'best')]
    for title, column in rows:
        gap = test[column] - test['recent']
        margin = 1.96 * gap.std() / np.sqrt(len(gap))
        print(f'{title:58}{test[column].mean():7.0f}{(test[column] / test["best"]).mean():11.1%}'
              f'{gap.mean():+16.1f} ({gap.mean() - margin:+.1f} to {gap.mean() + margin:+.1f})')


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) == 3 else None)

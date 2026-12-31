import json
import pandas as pd
import numpy as np
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'Static', 'data')
from collections import defaultdict
import argparse
import itertools
import math
import re
from functools import lru_cache

# Dream11 team rules
MAX_CREDITS = 100
TEAM_SIZE = 11
MAX_PER_TEAM = 7
ROLE_LIMITS = {'WK': (1, 4), 'BAT': (3, 6), 'AR': (1, 4), 'BOWL': (3, 6)}

# How much each part of the analysis counts in a player's rating
# Chosen with backtest.py on IPL 2023-24. Head-to-head and venue did not improve the picked teams there,
# so they are worked out but currently carry no weight.
WEIGHTS = {'h2h': 0.0, 'venue': 0.0, 'form': 0.25, 'points': 0.75, 'credits': 0.5}

MIN_H2H_BALLS = 6   # ignore head-to-head records with fewer balls than this
MIN_VENUE_INNINGS = 2
MIN_SAMPLE = 4      # a part of the analysis is only used when at least this many players have it


def normalize_name(name):
    """Letters only, so 'N. Tilak Varma' and 'Tilak Varma' can be compared"""
    return re.sub(r'[^a-z]', '', str(name).lower())


def role_category(role):
    role = str(role)
    if 'WK' in role:
        return 'WK'
    if 'Bowler' in role:
        return 'BOWL'
    if 'round' in role.lower():
        return 'AR'
    return 'BAT'


@lru_cache(maxsize=None)
def combination_indexes(n, k):
    """Every way to pick k of n players, one row each (built once, then reused)"""
    flat = np.fromiter(itertools.chain.from_iterable(itertools.combinations(range(n), k)),
                       dtype=np.uint8, count=math.comb(n, k) * k)
    return flat.reshape(-1, k)


def sum_per_combination(values, combos):
    """For every row of combos, the sum of values over the players in that row"""
    values = np.asarray(values, dtype=float)
    total = np.zeros(len(combos))
    for column in range(combos.shape[1]):
        total += values[combos[:, column]]
    return total


class Dream11Predictor:
    # Data read from disk never changes while the server runs, so it is loaded once and shared
    _static_cache = {}
    _STATIC_FIELDS = ('batter_data', 'bowler_data', 'points_data', 'teams_data', 'squad_index')

    def __init__(self, stats_path, teams_folder_path):
        cache_key = (stats_path, teams_folder_path)
        if cache_key not in Dream11Predictor._static_cache:
            self.load_static_data(stats_path, teams_folder_path)
            Dream11Predictor._static_cache[cache_key] = {f: getattr(self, f) for f in self._STATIC_FIELDS}
        else:
            for field, value in Dream11Predictor._static_cache[cache_key].items():
                setattr(self, field, value)

        self.reset()

    def load_static_data(self, stats_path, teams_folder_path):
        with open(stats_path, 'r', encoding='utf-8') as f:
            stats = json.load(f)
        self.batter_data, self.bowler_data = stats['batters'], stats['bowlers']
        self.points_data = stats['points']

        self.teams_data = {}
        self.load_teams_data(teams_folder_path)
        self.squad_index = self.build_squad_index()

    def reset(self):
        self.player_scores = {}
        self.selected_team = []
        self.player_roles = {}
        self.player_credits = {}
        self.player_is_foreign = {}
        self.player_team = {}
        self.parts = defaultdict(dict)    # player -> {analysis part: value}
        self.pairs = defaultdict(list)    # (player, 'bat' / 'bowl') -> head-to-head scores

    def load_teams_data(self, teams_folder_path):
        """Load all team data from CSV files in the Teams folder"""
        for filename in os.listdir(teams_folder_path):
            if filename.endswith('_squad.csv'):
                team_name = filename.replace('_squad.csv', '').replace('-', ' ').title()
                file_path = os.path.join(teams_folder_path, filename)
                try:
                    team_df = pd.read_csv(file_path)
                    self.teams_data[team_name] = team_df
                except Exception as e:
                    print(f"Error loading {filename}: {e}")

    def build_squad_index(self):
        """normalized player name -> role, credits, foreign flag, team and scorecard name from the squad CSVs"""
        index = {}
        for team_name, team_df in self.teams_data.items():
            for _, row in team_df.iterrows():
                credit_value = 7.0
                for credit_col in ['Credit Points', 'Credits', 'credits', 'Credit']:
                    if credit_col in row and pd.notna(pd.to_numeric(row[credit_col], errors='coerce')):
                        credit_value = float(row[credit_col])
                        break
                full_name = row.get('Full Name')
                index[normalize_name(row['Name'])] = {
                    'role': row['Role'],
                    'credits': credit_value,
                    'foreign': row.get('Foreign Player', False) == True,
                    'team': team_name,
                    'scorecard': None if pd.isna(full_name) else str(full_name).strip(),
                }
        return index

    def find_squad_info(self, player_name):
        return self.squad_index.get(normalize_name(player_name))

    def player_id(self, player_name):
        """The scorecard name the stats are stored under, e.g. 'Surya Kumar Yadav' -> 'SA Yadav'.

        Only exact names are used: a near match can be a different player (Rohit and Mohit Sharma).
        """
        info = self.find_squad_info(player_name)
        return info['scorecard'] if info and info['scorecard'] else player_name

    def set_player_roles(self, players_with_roles):
        """Set roles, credits and foreign status. Entries look like "Player Name(Role)"."""
        for player_info in players_with_roles:
            player_name, _, role_part = player_info.strip().partition('(')
            player_name = player_name.strip()
            role = role_part.strip().rstrip(')').strip() or 'Unknown'

            info = self.find_squad_info(player_name)
            if role == 'Unknown' and info:
                role = info['role']

            self.player_roles[player_name] = role
            self.player_credits[player_name] = info['credits'] if info else 7.0
            self.player_is_foreign[player_name] = info['foreign'] if info else False

    def set_part(self, player, part, value):
        if pd.notna(value) and np.isfinite(value):
            self.parts[player][part] = float(value)

    def analyze_head_to_head(self, batting_side, bowling_side):
        """Batters of one side against the bowlers of the other, and those bowlers against the batters"""
        for batter in batting_side:
            records = self.batter_data.get(self.player_id(batter), {}).get('h2h', {})
            for bowler in bowling_side:
                record = records.get(self.player_id(bowler))
                if record is None or record['balls'] < MIN_H2H_BALLS:
                    continue
                strike_rate = record['runs'] / record['balls'] * 100
                average = record['runs'] / record['dismissals'] if record['dismissals'] else record['runs']
                boundary_pct = (record['fours'] + record['sixes']) / record['balls'] * 100
                # Higher score for better performance against this bowler
                self.pairs[(batter, 'bat')].append(
                    (strike_rate / 100) * 2 + (average / 10) + (boundary_pct / 10) - (record['dismissals'] * 2))

        for bowler in bowling_side:
            records = self.bowler_data.get(self.player_id(bowler), {}).get('h2h', {})
            for batter in batting_side:
                record = records.get(self.player_id(batter))
                if record is None or record['balls'] < MIN_H2H_BALLS:
                    continue
                economy = record['runs'] / record['balls'] * 6
                # Higher score for more wickets and lower economy
                self.pairs[(bowler, 'bowl')].append(record['wickets'] * 5 + (10 - min(economy, 10)))

    @staticmethod
    def venue_totals(stats, venue):
        """A player's numbers at the grounds whose name contains the venue (None if never played there)"""
        wanted = str(venue).split(',')[0].strip().lower()
        rows = [row for name, row in stats.get('venue', {}).items() if wanted and wanted in name.lower()]
        return {key: sum(row[key] for row in rows) for key in rows[0]} if rows else None

    def analyze_venue_performance(self, venue, players):
        """Analyze players' performance at the given venue (a part of the venue name is enough)"""
        for player in players:
            player_id = self.player_id(player)
            row = self.venue_totals(self.batter_data.get(player_id, {}), venue)
            if row and row['innings'] >= MIN_VENUE_INNINGS and row['balls']:
                strike_rate = row['runs'] / row['balls'] * 100
                average = row['runs'] / row['outs'] if row['outs'] else row['runs']
                self.set_part(player, 'venue_bat', strike_rate / 100 + average / 20)

            row = self.venue_totals(self.bowler_data.get(player_id, {}), venue)
            if row and row['innings'] >= MIN_VENUE_INNINGS and row['balls']:
                wickets_per_innings = row['wickets'] / row['innings']
                self.set_part(player, 'venue_bowl',
                              wickets_per_innings * 5 + (10 - min(row['runs'] / row['balls'] * 6, 10)))

    def analyze_recent_form(self, players):
        """Analyze players' recent form based on last 5 matches"""
        for player in players:
            player_id = self.player_id(player)
            games = self.batter_data.get(player_id, {}).get('form')
            if games:
                runs = np.mean([g['runs'] for g in games])
                strike_rate = np.mean([g['runs'] / g['balls'] * 100 for g in games])
                self.set_part(player, 'form_bat', runs / 10 + strike_rate / 100)

            games = self.bowler_data.get(player_id, {}).get('form')
            if games:
                wickets = np.mean([g['wickets'] for g in games])
                economy = np.mean([g['runs'] / g['balls'] * 6 for g in games])
                self.set_part(player, 'form_bowl', wickets * 5 + (10 - min(economy, 10)))

    def analyze_recent_points(self, players):
        """Average Dream11 points of each player's latest matches"""
        for player in players:
            points = self.points_data.get(self.player_id(player))
            if points:
                self.set_part(player, 'points', np.mean(points))

    @staticmethod
    def z_scores(values):
        """How far each value is from the average, in standard deviations (0 when there is too little data)"""
        series = pd.Series(values, dtype=float)
        std = series.std(ddof=0)
        if len(series) < MIN_SAMPLE or not np.isfinite(std) or std == 0:
            return {p: 0.0 for p in values}
        return ((series - series.mean()) / std).to_dict()

    def compute_ratings(self, players):
        """Put every part of the analysis on the same scale, then add them up with their weights.

        Batting and bowling numbers use different formulas, so each part is first turned into a
        z-score across the players. Players with no data for a part get 0 (average) for it.
        """
        for (player, kind), scores in self.pairs.items():
            self.set_part(player, f'h2h_{kind}', sum(scores) / len(scores))

        total = {p: 0.0 for p in players}
        parts = {part for p in players for part in self.parts[p]}
        for part in parts:
            values = {p: self.parts[p][part] for p in players if part in self.parts[p]}
            for player, z in self.z_scores(values).items():
                total[player] += WEIGHTS[part.split('_')[0]] * z

        # Credits stand in for how good the player is expected to be, so players without data still get a fair rating
        credits = {p: self.player_credits.get(p, 7.0) for p in players}
        for player, z in self.z_scores(credits).items():
            total[player] += WEIGHTS['credits'] * z

        self.player_scores = {p: round(50 + 10 * t, 2) for p, t in total.items()}

    def best_combination(self, players, role_limits, max_per_team):
        """The highest scoring 11 within the credit, role and team limits (None if there is no valid team).

        Every possible 11 (about 700,000 for 22 players) is checked at once with numpy.
        """
        if len(players) < TEAM_SIZE:
            return None
        combos = combination_indexes(len(players), TEAM_SIZE)

        valid = sum_per_combination([p['credit'] for p in players], combos) <= MAX_CREDITS
        for role, (low, high) in role_limits.items():
            count = sum_per_combination([p['role'] == role for p in players], combos)
            valid &= (count >= low) & (count <= high)
        for team in {p['team'] for p in players}:
            count = sum_per_combination([p['team'] == team for p in players], combos)
            valid &= count <= max_per_team
        if not valid.any():
            return None

        totals = np.where(valid, sum_per_combination([p['score'] for p in players], combos), -np.inf)
        return [players[i] for i in combos[int(totals.argmax())]]

    def select_dream11_team(self):
        """Select the highest scoring Dream11 team: 11 players, max 100 credits, max 7 from one team, role limits"""
        players = sorted(
            ({'name': name, 'score': score,
              'credit': self.player_credits.get(name, 7.0),
              'team': self.player_team.get(name),
              'role': role_category(self.player_roles.get(name, 'Unknown'))}
             for name, score in self.player_scores.items()),
            key=lambda p: p['score'], reverse=True)

        # If the playing XIs can't satisfy the role limits, relax them rather than return no team
        relaxed = {role: (0, TEAM_SIZE) for role in ROLE_LIMITS}
        picked = None
        for role_limits, max_per_team in ((ROLE_LIMITS, MAX_PER_TEAM), (relaxed, MAX_PER_TEAM), (relaxed, TEAM_SIZE)):
            picked = self.best_combination(players, role_limits, max_per_team)
            if picked:
                break
        if not picked:
            picked = players[:TEAM_SIZE]

        picked.sort(key=lambda p: p['score'], reverse=True)
        self.selected_team = [(p['name'], p['score']) for p in picked]
        total_credits = sum(p['credit'] for p in picked)
        foreign_count = sum(1 for p in picked if self.player_is_foreign.get(p['name'], False))

        # Captain and vice-captain are the two highest scoring players
        captain = picked[0]['name'] if len(picked) >= 1 else None
        vice_captain = picked[1]['name'] if len(picked) >= 2 else None
        return self.selected_team, captain, vice_captain, total_credits, foreign_count

    def predict_dream11(self, team1, team2, venue, team1_playing11, team2_playing11):
        """Main function to predict Dream11 team for a match with specific playing XI"""
        self.reset()

        # Set player roles from the provided playing 11
        self.set_player_roles(team1_playing11 + team2_playing11)

        # Extract player names without roles, and remember which team each belongs to
        team1_players = [p.split('(')[0].strip() for p in team1_playing11]
        team2_players = [p.split('(')[0].strip() for p in team2_playing11]
        for player in team1_players:
            self.player_team[player] = team1
        for player in team2_players:
            self.player_team[player] = team2
        all_players = team1_players + team2_players

        # Analyze different aspects
        self.analyze_head_to_head(team1_players, team2_players)
        self.analyze_head_to_head(team2_players, team1_players)  # Analyze in reverse too
        self.analyze_venue_performance(venue, all_players)
        self.analyze_recent_form(all_players)
        self.analyze_recent_points(all_players)
        self.compute_ratings(all_players)

        # Select the best team
        team, captain, vice_captain, total_credits, foreign_count = self.select_dream11_team()

        return team, captain, vice_captain, team1, team2, venue, total_credits, foreign_count

    def display_team(self, team, captain, vice_captain, team1, team2, venue, total_credits, foreign_count):
        """Display the selected Dream11 team"""
        print(f"\n===== DREAM 11 TEAM =====\n")
        print(f"Match: {team1} vs {team2}")
        print(f"Venue: {venue}\n")
        print(f"Total Credits: {total_credits:.1f}/100.0")
        print(f"Foreign Players: {foreign_count}\n")
        
        # Categorize selected players
        wk = []
        bat = []
        ar = []
        bowl = []
        
        for player, score in team:
            role = self.player_roles.get(player, "Unknown")
            credits = self.player_credits.get(player, 7.0)
            is_foreign = self.player_is_foreign.get(player, False)
            
            if "WK" in role:
                wk.append((player, score, "WK", credits, is_foreign))
            elif "Bowler" in role:
                bowl.append((player, score, "BOWL", credits, is_foreign))
            elif "All-Rounder" in role or "Allrounder" in role or "All-rounder" in role or "All Rounder" in role:
                ar.append((player, score, "ALL", credits, is_foreign))
            elif "Batter" in role or "Batsman" in role:
                bat.append((player, score, "BAT", credits, is_foreign))
            else:
                bat.append((player, score, "BAT", credits, is_foreign))
        
        # Display by category
        print("WICKET-KEEPERS:")
        for player, score, _, credits, is_foreign in wk:
            captain_mark = " (C)" if player == captain else " (VC)" if player == vice_captain else ""
            foreign_mark = " [FOREIGN]" if is_foreign else ""
            print(f"  {player}{captain_mark} - {score:.2f} points - {credits} credits{foreign_mark}")
        
        print("\nBATSMEN:")
        for player, score, _, credits, is_foreign in bat:
            captain_mark = " (C)" if player == captain else " (VC)" if player == vice_captain else ""
            foreign_mark = " [FOREIGN]" if is_foreign else ""
            print(f"  {player}{captain_mark} - {score:.2f} points - {credits} credits{foreign_mark}")
        
        print("\nALL-ROUNDERS:")
        for player, score, _, credits, is_foreign in ar:
            captain_mark = " (C)" if player == captain else " (VC)" if player == vice_captain else ""
            foreign_mark = " [FOREIGN]" if is_foreign else ""
            print(f"  {player}{captain_mark} - {score:.2f} points - {credits} credits{foreign_mark}")
        
        print("\nBOWLERS:")
        for player, score, _, credits, is_foreign in bowl:
            captain_mark = " (C)" if player == captain else " (VC)" if player == vice_captain else ""
            foreign_mark = " [FOREIGN]" if is_foreign else ""
            print(f"  {player}{captain_mark} - {score:.2f} points - {credits} credits{foreign_mark}")
        
        print("\nCAPTAIN: " + (captain if captain else "None"))
        print("VICE-CAPTAIN: " + (vice_captain if vice_captain else "None"))

TEAM_ABBR = {
    "Sunrisers": "SRH", "Delhi": "DC", "Chennai": "CSK", "Mumbai": "MI", "Kolkata": "KKR",
    "Punjab": "PBKS", "Rajasthan": "RR", "Bangalore": "RCB", "Bengaluru": "RCB",
    "Gujarat": "GT", "Lucknow": "LSG",
}

def team_abbreviation(team_name):
    for key, abbr in TEAM_ABBR.items():
        if key in team_name:
            return abbr
    return team_name[:2]

def display_role(role):
    """Simplify role for web display"""
    if "WK" in role:
        return "Wicketkeeper"
    if "Bowler" in role:
        return "Bowler"
    if "All-Rounder" in role or "Allrounder" in role:
        return "All-Rounder"
    return "Batsman"

def predict_team(team1, team2, venue, team1_playing11, team2_playing11, verbose=False):
    """Predict the Dream11 team for one match and return it as a JSON-friendly dict.

    Playing XI entries look like "Player Name(Role)", e.g. "Rohit Sharma(Batter)".
    """
    predictor = Dream11Predictor(
        os.path.join(DATA_DIR, 'stats_cache.json'),
        os.path.join(BASE_DIR, 'Teams'),
    )
    team, captain, vice_captain, team1, team2, venue, total_credits, foreign_count = predictor.predict_dream11(
        team1, team2, venue, team1_playing11, team2_playing11
    )
    if verbose:
        predictor.display_team(team, captain, vice_captain, team1, team2, venue, total_credits, foreign_count)

    team1_names = {p.split('(')[0].strip() for p in team1_playing11}
    players = []
    for player, score in team:
        role = predictor.player_roles.get(player, "Unknown")
        players.append({
            "name": player,
            "team": team_abbreviation(team1 if player in team1_names else team2),
            "role": display_role(role),
            "credit": float(predictor.player_credits.get(player, 7.0)),
            "score": round(float(score), 2),
        })

    return {
        "players": players,
        "total_credits": float(total_credits),
        "foreign_count": foreign_count,
        "match": f"{team1} vs {team2}",
        "venue": venue,
        "captain": captain,
        "vice_captain": vice_captain,
    }

# Sample match used when running this file directly or calling /api/fantasy_team
DEFAULT_MATCH = {
    "team1": "Mumbai Indians",
    "team2": "Gujarat Titans",
    "venue": "Wankhede Stadium, Mumbai",
    "team1_playing11": [
        "Quinton de Kock(WK-Batter)",
        "Rohit Sharma(Batter)",
        "Will Jacks(All-Rounder)",
        "Surya Kumar Yadav(Batter)",
        "N. Tilak Varma(Batter)",
        "Naman Dhir(All-Rounder)",
        "Shardul Thakur(All-Rounder)",
        "Mitchell Santner(All-Rounder)",
        "Arshdeep Singh(Bowler)",
        "Jasprit Bumrah(Bowler)",
        "Matheesha Pathirana(Bowler)",
    ],
    "team2_playing11": [
        "Sai Sudharsan(Batter)",
        "Shubman Gill(Batter)",
        "Jos Buttler(WK-Batter)",
        "Washington Sundar(All-Rounder)",
        "Rahul Tewatia(All-Rounder)",
        "Jason Holder(All-Rounder)",
        "Rashid Khan(Bowler)",
        "Sai Kishore(Bowler)",
        "Kagiso Rabada(Bowler)",
        "Mohammed Siraj(Bowler)",
        "Prasidh Krishna(Bowler)",
    ],
}

def main():
    result = predict_team(**DEFAULT_MATCH, verbose=True)
    with open(os.path.join(DATA_DIR, 'fantasy_team.json'), 'w') as f:
        json.dump(result, f, indent=2)
    print("\nTeam data saved to fantasy_team.json")
    return result

if __name__ == "__main__":
    main()

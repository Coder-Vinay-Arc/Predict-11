from flask import Flask, jsonify, request, send_from_directory, abort
from werkzeug.exceptions import NotFound
import requests
from flask_cors import CORS
import numpy as np
import json
import os
from functools import lru_cache
from stats import load_deliveries as read_deliveries
from players import all_players

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'Static', 'data')

# static_folder=None so only the /static route below handles these URLs
app = Flask(__name__, static_folder=None)
# Set ALLOWED_ORIGINS (comma separated) to the frontend's address once it is deployed
CORS(app, resources={r"/*": {"origins": os.environ.get('ALLOWED_ORIGINS', '*').split(',')}})

# Route to serve static files from the public folder
# /static/<file> is looked up in Static/data, then Static (flags).
# Teams/ and team_logos/ live in the Backend folder, so each is its own root.
STATIC_ROOTS = [DATA_DIR, os.path.join(BASE_DIR, 'Static')]
SHARED_DIRS = ('Teams', 'team_logos')
# Too big to send as a response (Vercel caps those at 4.5 MB); head-to-head numbers come from /analyze
BLOCKED_STATIC = {'deliveries.csv'}

@app.route('/static/<path:filename>')
def serve_static(filename):
    if filename in BLOCKED_STATIC:
        abort(404)
    for root in STATIC_ROOTS:
        try:
            return send_from_directory(root, filename)
        except NotFound:
            continue
    folder, _, rest = filename.partition('/')
    if folder in SHARED_DIRS and rest:
        return send_from_directory(os.path.join(BASE_DIR, folder), rest)
    abort(404)

@app.route('/api/fantasy_team')
def fantasy_team():
    """Prediction for the sample match defined in team.py"""
    from team import predict_team, DEFAULT_MATCH
    return jsonify(predict_team(**DEFAULT_MATCH))

@app.route('/api/predict', methods=['POST'])
def predict():
    """Predict a Dream11 team for any match.

    Body: {"team1", "team2", "venue", "team1_playing11": [11 x "Name(Role)"], "team2_playing11": [11 x ...]}
    """
    from team import predict_team
    data = request.get_json(silent=True) or {}
    team1, team2, venue = data.get('team1'), data.get('team2'), data.get('venue')
    xi1, xi2 = data.get('team1_playing11'), data.get('team2_playing11')

    if not (team1 and team2 and venue):
        return jsonify({'error': 'team1, team2 and venue are required'}), 400
    for xi in (xi1, xi2):
        if not isinstance(xi, list) or len(xi) != 11 or not all(isinstance(p, str) and p.strip() for p in xi):
            return jsonify({'error': 'team1_playing11 and team2_playing11 must each be a list of exactly 11 player names'}), 400

    try:
        return jsonify(predict_team(team1, team2, venue, xi1, xi2))
    except Exception:
        app.logger.exception('Prediction failed')
        return jsonify({'error': 'Could not predict a team for this match'}), 500

@app.route('/api/test')
def serve():
    return jsonify({'message': 'Hello, world!'})

@app.route('/api/ipl_matches')
def serve_match():
    with open(os.path.join(DATA_DIR, 'ipl_matches_2025.json')) as f:
        data = json.load(f)
    return jsonify(data)

API_URL = 'https://livescoreapi.thehindu.com/api/cricket/grouped/fixtures/3634'

@app.route('/api/live-matches')
def live_matches():
    try:
        # First try to fetch from external API
        try:
            resp = requests.get(API_URL, timeout=5)  # Add timeout
            if resp.status_code == 200:
                return jsonify(resp.json())
            else:
                raise Exception(f"API returned status code {resp.status_code}")
        except Exception as e:
            print(f"External API error: {str(e)}")

        # Fallback to local JSON file if external API fails
        with open(os.path.join(DATA_DIR, 'ipl_matches_2025.json'), 'r') as f:
            data = json.load(f)
        return jsonify(data)

    except Exception:
        app.logger.exception('Could not load match data')
        return jsonify({'message': 'Unable to load match data'}), 500


def flatten_points(data):
    """Team rows from the points-table JSON (the same shape from the upstream API and the saved file)"""
    points = []
    if data.get('table') and 'table' in data['table'][0]:
        for team in data['table'][0]['table']:
            if 'group' in team:
                points.extend(team['group'])
            else:
                points.append(team)
    return points

@app.route('/points_table')
def points_table():
    api_url = 'https://cf-gotham.sportskeeda.com/cricket/ipl/points-table'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'application/json',
        'Referer': 'https://www.sportskeeda.com/'
    }
    points = []
    try:
        response = requests.get(api_url, headers=headers, timeout=5)
        response.raise_for_status()
        points = flatten_points(response.json())
    except Exception:
        app.logger.exception('Could not fetch the live points table')

    if not points:
        # Live feed is down or empty, so use the saved table
        try:
            with open(os.path.join(DATA_DIR, 'points_table.json'), 'r', encoding='utf-8') as f:
                points = flatten_points(json.load(f))
        except Exception:
            app.logger.exception('Could not load the saved points table')

    return jsonify({'points': points})

@lru_cache(maxsize=1)
def load_deliveries():
    """Ball-by-ball data, read once and kept in memory"""
    return read_deliveries()

@lru_cache(maxsize=1)
def load_players():
    return all_players()

@app.route('/api/players')
def players():
    """Everyone who has batted or bowled in the IPL, for the head-to-head search"""
    return jsonify({'players': load_players()})

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json(silent=True) or {}
    batter_name = data.get('batter')
    bowler_name = data.get('bowler')

    if not batter_name or not bowler_name:
        return jsonify({'error': 'Both batsman and bowler names are required'}), 400

    try:
        result = analyze_batter_vs_bowler(load_deliveries(), batter_name, bowler_name)
    except Exception:
        app.logger.exception('Head-to-head analysis failed')
        return jsonify({'error': 'Could not analyse this batter and bowler'}), 500

    if result is None:
        return jsonify({'error': f'No head-to-head data found between {batter_name} and {bowler_name}.'}), 404
    return jsonify(result)

def analyze_batter_vs_bowler(df, batter_name, bowler_name):
    # The balls this batter faced from this bowler (wides are not faced)
    head_to_head = df[(df['batter'] == batter_name) & (df['bowler'] == bowler_name) & df['faced']]

    if head_to_head.empty:
        return None

    total_balls = len(head_to_head)
    dot_balls = len(head_to_head[head_to_head['batsman_runs'] == 0])
    runs = head_to_head['batsman_runs'].sum()
    run_breakdown = head_to_head['batsman_runs'].value_counts().to_dict()
    dismissals = (head_to_head['wicket'] & head_to_head['player_dismissed'].eq(batter_name)).sum()

    strike_rate = (runs / total_balls) * 100 if total_balls else 0
    average = (runs / dismissals) if dismissals else runs
    boundary_pct = (run_breakdown.get(4, 0) + run_breakdown.get(6, 0)) / total_balls * 100 if total_balls else 0

    summary = {
        'Batter': batter_name,
        'Bowler': bowler_name,
        'Balls Faced': total_balls,
        'Dot Balls': dot_balls,
        'Total Runs': runs,
        '1s': run_breakdown.get(1, 0),
        '2s': run_breakdown.get(2, 0),
        '3s': run_breakdown.get(3, 0),
        '4s': run_breakdown.get(4, 0),
        '6s': run_breakdown.get(6, 0),
        'Dismissals': dismissals,
        'Strike Rate': round(strike_rate, 2),
        'Average': round(average, 2),
        'Boundary %': round(boundary_pct, 2)
    }
    # Convert all values to native Python types
    summary = {k: (int(v) if isinstance(v, (np.integer, int)) else float(v) if isinstance(v, (np.floating, float)) else v) for k, v in summary.items()}
    return summary
@app.route('/player_images.json')
def serve_player_images():
    return send_from_directory(os.path.join(BASE_DIR, 'Static', 'data'), 'player_images.json')
if __name__ == '__main__':
    app.run(debug=True, host="127.0.0.1", port=5000)
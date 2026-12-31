# Predict-11 Backend

Flask API that predicts a Dream11 team for an IPL match, using ball-by-ball history (recent form and recent Dream11 points).

## Run locally

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

The API runs at `http://localhost:5000`.

## API

| Endpoint | What it does |
|---|---|
| `GET /api/test` | Health check |
| `POST /api/predict` | Predict a team. Body: `team1`, `team2`, `venue`, `team1_playing11`, `team2_playing11` (11 entries each, like `"Rohit Sharma(Batter)"`) |
| `GET /api/fantasy_team` | Prediction for the sample match in `team.py` |
| `POST /analyze` | Batter vs bowler stats. Body: `batter`, `bowler` (scorecard names, e.g. `V Kohli`, `JJ Bumrah`) |
| `GET /api/ipl_matches` | 2025 schedule |
| `GET /api/live-matches` | Live fixtures, falls back to the saved schedule |
| `GET /points_table` | Points table |
| `GET /static/<file>` | Data files, flags (`flags/`), team logos (`team_logos/`) and squads (`Teams/`) |

## Dream11 rules used

11 players, max 100 credits, max 7 from one team, role limits per `ROLE_LIMITS` in `team.py`. The captain and vice-captain are the two highest rated players.

## Deploy (Vercel)

Import the repo on Vercel with **Root Directory** set to `Backend`. Optional environment variable: `ALLOWED_ORIGINS` (comma separated) to allow only the frontend's address.

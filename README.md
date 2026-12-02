# Predict-11

**An IPL fantasy team predictor.** Pick two teams, a venue and the playing XIs, and Predict-11 builds the best Dream11 team for the match: 11 players within the credit budget, plus a captain and a vice-captain. The ratings come from real ball-by-ball IPL history.

![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)
![Pandas](https://img.shields.io/badge/pandas-NumPy-150458?logo=pandas&logoColor=white)
![Vercel](https://img.shields.io/badge/Deployed_on-Vercel-000000?logo=vercel&logoColor=white)

**Live demo:** https://predict-11-app.vercel.app &nbsp;|&nbsp; **API:** https://predict-11.vercel.app/api/test

![Home page](docs/screenshots/home.jpg)

## What it does

| Page | What you get |
|---|---|
| **Fantasy Team** | Choose two teams, a venue and 11 players per side. The backend returns the best 11, the captain and vice-captain, total credits and a rating for each player. |
| **Head to Head** | Search any batter and bowler to see their record against each other: balls, dots, runs, 1s to 6s, dismissals, strike rate, average and boundary %. |
| **Matches** | Live and upcoming fixtures. Falls back to the saved schedule when the live feed has nothing. |
| **Squads** | All 10 squads with role filters, nationality and Dream11 credit values. |
| **Points Table** | Current standings with the top four highlighted. |

<p>
  <img src="docs/screenshots/fantasy.jpg" alt="Fantasy team prediction" width="49%" />
  <img src="docs/screenshots/head-to-head.jpg" alt="Head to head analysis" width="49%" />
</p>

## How the prediction works

For every player in the two playing XIs the backend collects three signals from historical data:

1. **Head-to-head**: how each batter has fared against the opposition's bowlers (strike rate, average, boundary %, dismissals), and how each bowler has fared against their batters (wickets, economy). Records with fewer than 6 balls are ignored.
2. **Venue**: runs and strike rate per innings at the chosen ground for batters, wickets per innings and economy for bowlers.
3. **Recent form**: the last five matches.

Batting and bowling numbers use different formulas, so each signal is converted to a z-score across the 22 players before they are combined (head-to-head 0.3, venue 0.3, form 0.4). A player's Dream11 credit value acts as a prior, so players with little data still get a sensible rating instead of zero. Names are matched across the squad files, the stats caches and the scorecard names (`SA Yadav` and `Suryakumar Yadav` are the same player).

The team is then chosen by checking every possible 11 (about 700,000 combinations, done with NumPy in well under a second) and keeping the highest-rated one that satisfies the Dream11 rules:

- 11 players, at most **100 credits**
- at most **7 players** from one team
- role limits: 1-4 wicketkeepers, 3-6 batters, 1-4 all-rounders, 3-6 bowlers

The two highest-rated players become the captain and vice-captain.

## Architecture

```
React app (Vite, Tailwind)  ──►  Flask API  ──►  pandas / NumPy on CSV + JSON data
   Vercel project 1                Vercel project 2
```

```
Predict-11/
├── Backend/
│   ├── app.py              Flask routes: predict, analyze, matches, points table, static files
│   ├── team.py             The predictor: name matching, scoring, team selection
│   ├── tests/              pytest tests for the predictor rules and the API
│   ├── Static/data/        Ball-by-ball CSV, player stats caches, schedule, points table, squads
│   ├── Static/flags/       Team flag images
│   ├── Teams/              One squad CSV per team (role, credits, overseas flag, scorecard name)
│   └── team_logos/
├── Frontend/
│   ├── src/pages/          Home, Matches, Squads, PointsTable, Fantasy, HeadToHead
│   ├── src/components/     Navbar, layout, player and match cards, pickers
│   ├── src/data/           Team metadata and venue list
│   └── vercel.json         Routes every path to index.html
└── docs/screenshots/
```

## API

| Endpoint | Description |
|---|---|
| `POST /api/predict` | Body: `team1`, `team2`, `venue`, `team1_playing11`, `team2_playing11` (11 entries each, like `"Rohit Sharma(Batter)"`). Returns the team, captain, vice-captain and credits. |
| `POST /analyze` | Body: `batter`, `bowler` (scorecard names such as `V Kohli`, `JJ Bumrah`). Returns the head-to-head record. |
| `GET /api/live-matches` | Live fixtures, with the saved schedule as a fallback |
| `GET /api/ipl_matches` | Saved schedule |
| `GET /points_table` | Points table from the upstream API |
| `GET /api/fantasy_team` | Prediction for a built-in sample match |
| `GET /static/<file>` | Data files, flags, team logos and squad CSVs |

Example:

```bash
curl -X POST https://predict-11.vercel.app/analyze \
  -H "Content-Type: application/json" \
  -d '{"batter": "V Kohli", "bowler": "JJ Bumrah"}'
```

## Run locally

You need Python 3.11+ and Node 20.19+ (or 22+).

```bash
# Backend, http://localhost:5000
cd Backend
python -m venv venv
venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```

```bash
# Frontend, http://localhost:5173
cd Frontend
npm install
npm run dev
```

To run the backend tests:

```bash
cd Backend
pip install -r requirements-dev.txt
python -m pytest
```

In development the frontend calls `http://localhost:5000`. Set `VITE_API_URL` (for example in `Frontend/.env.local`) to point it at another backend.

## Deploy

Both halves are separate Vercel projects imported from this repository:

| Project | Root Directory | Notes |
|---|---|---|
| Backend | `Backend` | Detected as Flask. Optional: set `ALLOWED_ORIGINS` to the frontend's URL to restrict CORS. |
| Frontend | `Frontend` | Detected as Vite. `vercel.json` handles client-side routes. |

## Data and limitations

- The ball-by-ball file covers IPL 2008 to 2025 (about 271,000 deliveries). The squads, schedule and points table are from the **2025 season**.
- The venue and recent-form caches cover about 100 batters and 120 bowlers. Players outside them are rated mostly on their credit value.
- The weights above are hand-picked and have not been backtested against real Dream11 scores.
- Dream11's rules and credit values change between seasons, so check them against the app before relying on a team.

## Roadmap

- Refresh the schedule, squads and points table for the current season
- Rebuild the stats caches from raw data so every squad player is covered
- Backtest the ratings against past matches and tune the weights
- Add tests for the frontend and for the head-to-head numbers

## Credits

Ball-by-ball data is from public IPL datasets. Player photos load from the official IPL website, and team names and logos belong to their respective franchises. This is a learning project and is not affiliated with the IPL or Dream11.

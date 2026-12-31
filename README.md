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
| **Head to Head** | Search any batter and bowler who has played in the IPL, retired ones included, to see their record against each other: balls, dots, runs, 1s to 6s, dismissals, strike rate, average and boundary %. |
| **Matches** | Live and upcoming fixtures from the live feed, and the latest finished matches with scores. |
| **Squads** | All 10 squads with role filters, nationality and Dream11 credit values. |
| **Points Table** | Final league standings of the latest season, with the top four highlighted. |

<p>
  <img src="docs/screenshots/fantasy.jpg" alt="Fantasy team prediction" width="49%" />
  <img src="docs/screenshots/head-to-head.jpg" alt="Head to head analysis" width="49%" />
</p>
<p>
  <img src="docs/screenshots/squads.jpg" alt="Squads" width="49%" />
  <img src="docs/screenshots/points-table.jpg" alt="Points table" width="49%" />
</p>

## Highlights

- **Data-driven ratings.** Player stats are built from about 296,000 IPL deliveries (2008 to 2026), not guesses.
- **Rule-aware team builder.** The result always obeys the Dream11 limits: 100 credits, at most 7 players from one team and the role limits.
- **Works with sparse data.** Players with little history fall back on their credit value instead of getting a zero rating.
- **Exact player IDs.** Each squad file maps a player to their scorecard name (`Surya Kumar Yadav` is `SA Yadav`), so two similar names are never mixed up.
- **Resilient.** The points table and fixtures fall back to saved data when the live feed is down.
- **Fast.** Static data is loaded once per server process, and every request gets its own fresh predictor state.
- **Tested.** pytest tests cover the Dream11 rules, input validation and the fallbacks.

## How the prediction works

For every player in the two playing XIs the backend works out these signals from historical data:

1. **Head-to-head**: how each batter has fared against the opposition's bowlers (strike rate, average, boundary %, dismissals), and how each bowler has fared against their batters (wickets, economy). Records with fewer than 6 balls are ignored.
2. **Venue**: runs and strike rate per innings at the chosen ground for batters, wickets per innings and economy for bowlers.
3. **Recent form**: the last five matches, counting only the last two years of the data.
4. **Recent Dream11 points**: the average over the last ten matches.

Each signal is converted to a z-score across the 22 players before they are combined: recent Dream11 points 0.75 and recent form 0.25. Head-to-head and venue are weighted 0 because they did not improve the picked teams in the backtest, so the chosen venue does not change the result at present. A player's Dream11 credit value acts as a prior, so players with little data still get a sensible rating instead of zero.

The team is then chosen by checking every possible 11 (about 700,000 combinations, done with NumPy in well under a second) and keeping the highest-rated one that satisfies the Dream11 rules:

- 11 players, at most **100 credits**
- at most **7 players** from one team
- role limits: 1-4 wicketkeepers, 3-6 batters, 1-4 all-rounders, 3-6 bowlers

The two highest-rated players become the captain and vice-captain.

### Design choices

- **Z-scores.** The signals are on different scales, so each one is standardised across the 22 players before the weights are applied.
- **Brute force over a knapsack solver.** With 22 players there are about 700,000 possible elevens. Checking all of them with NumPy takes well under a second and handles the credit, team and role limits together, so the answer is exactly the best valid team.
- **Credits as a prior.** A player's credit value reflects how good Dream11 expects them to be, so it keeps thin-data players sensible.
- **Relaxed rules as a last resort.** If the chosen XIs cannot satisfy the role limits, the limits are relaxed instead of returning no team.

## Architecture

```
React app (Vite, Tailwind)  ──►  Flask API  ──►  pandas / NumPy on CSV + JSON data
   Vercel project 1                Vercel project 2
```

```
Predict-11/
├── Backend/
│   ├── app.py              Flask routes: predict, analyze, matches, points table, static files
│   ├── team.py             The predictor: scoring and team selection
│   ├── stats.py            Loads and cleans the ball-by-ball data
│   ├── update_data.py      Adds new matches from Cricsheet
│   ├── build_stats.py      Builds the player stats cache from that data
│   ├── backtest.py         Scores past predictions with Dream11 points
│   ├── tests/              pytest tests for the predictor rules and the API
│   ├── Static/data/        Ball-by-ball CSV, match dates and venues, stats cache, schedule, points table, squads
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
| `GET /api/players` | Every player in the ball-by-ball data, for the head-to-head search |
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

After changing `deliveries.csv` or a squad file, rebuild the player stats:

```bash
cd Backend
python build_stats.py
```

To measure the predictions on past matches, run `python backtest.py path/to/ipl_json.zip 100`.

To add newly played matches first, download [ipl_json.zip](https://cricsheet.org/downloads/ipl_json.zip) from Cricsheet and run `python update_data.py path/to/ipl_json.zip`.

In development the frontend calls `http://localhost:5000`. Set `VITE_API_URL` (for example in `Frontend/.env.local`) to point it at another backend.

## Deploy

Both halves are separate Vercel projects imported from this repository:

| Project | Root Directory | Notes |
|---|---|---|
| Backend | `Backend` | Detected as Flask. Optional: set `ALLOWED_ORIGINS` to the frontend's URL to restrict CORS. |
| Frontend | `Frontend` | Detected as Vite. `vercel.json` handles client-side routes. |

## Data and limitations

- The ball-by-ball file covers IPL 2008 to 2026 (about 296,000 deliveries). The squads are for **IPL 2027** (retentions and the December 2026 auction); the latest results and points table are from **IPL 2026**. Players who are new to the data have a placeholder credit value of 6.5, because Dream11 credits are not known yet.
- 204 of the 252 squad players appear in the ball-by-ball data. The rest are rated on their credit value.
- Match dates and venues come from [Cricsheet](https://cricsheet.org)'s IPL files.
- On the latest 100 matches the rating (without credits) scored 776 Dream11 points a match on average, against 779 for simply picking the best recent fantasy average, 741 for the earlier hand-picked weights and 672 for a random valid team. The best possible eleven averaged 1231. The credit prior has not been backtested, because credit values of past seasons are not known.
- Dream11's rules and credit values change between seasons, so check them against the app before relying on a team.

## Roadmap

- Check the squads against the official IPL pages, and refresh the schedule and points table once IPL 2027 begins
- Find signals that beat the recent fantasy average (batting order, opposition, pitch, toss), or try a learned model
- Add pitch, toss and weather as extra signals
- Add tests for the frontend and for the head-to-head numbers

## Credits

Ball-by-ball data is from public IPL datasets. Player photos load from the official IPL website, and team names and logos belong to their respective franchises. This is a learning project and is not affiliated with the IPL or Dream11.

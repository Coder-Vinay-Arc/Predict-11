# Predict-11 — IPL Fantasy Team Predictor

An IPL Fantasy Team Predictor that uses historical
ball-by-ball data to automatically suggest the best
Dream11 XI for an upcoming match.

## Tech Stack
- Backend: Python, Flask, Pandas, NumPy
- Frontend: React, Vite, Tailwind CSS, React Router
- Deployment: Vercel (backend and frontend as two projects)

## Features
- Picks the best 11 players for any two teams, venue and playing XIs, based on:
  - Head-to-head player stats
  - Venue performance
  - Recent form
- Dream11 rules: 100 credits, max 7 players from one team, role limits, captain and vice-captain
- IPL matches and points table
- Team squads
- Batter vs Bowler analysis

## Run locally
Backend (port 5000):
```
cd Backend
pip install -r requirements.txt
python app.py
```
Frontend (port 5173):
```
cd Frontend
npm install
npm run dev
```
The frontend talks to `http://localhost:5000` in development. Set `VITE_API_URL` to use a different backend.

## Live Demo
- App: https://predict-11-app.vercel.app
- API: https://predict-11.vercel.app

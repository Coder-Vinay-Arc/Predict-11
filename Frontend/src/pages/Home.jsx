import { Link } from 'react-router-dom'
import { TEAMS, logoUrl } from '../data/teams.js'

export default function Home() {
  return (
    <div className="flex min-h-[calc(100vh-15rem)] flex-col items-center justify-center gap-12 py-8 text-center">
      <section>
        <h1 className="text-4xl font-extrabold uppercase tracking-wider drop-shadow-[0_0_15px_rgba(255,204,0,0.6)] sm:text-6xl">
          IPL Fantasy Team Predictor
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg font-semibold text-white/90 drop-shadow">
          Predict the best Dream11 XI for any IPL match, using head-to-head records, venue history and recent form.
        </p>
        <Link to="/fantasy" className="btn mt-10 border-2 border-white text-lg uppercase tracking-widest">
          Create Your Team
        </Link>
        <p className="mt-6 text-xs font-semibold uppercase tracking-[0.25em] text-white/70">
          10 teams · 270K+ balls analysed · 18 seasons
        </p>
      </section>

      <section className="flex flex-wrap items-center justify-center gap-x-8 gap-y-4">
        {TEAMS.map((team) => (
          <Link key={team.code} to="/squads" title={team.name} className="transition hover:scale-110">
            <img
              src={logoUrl(team)}
              alt={team.name}
              loading="lazy"
              className="h-14 w-14 object-contain drop-shadow-lg sm:h-16 sm:w-16"
            />
          </Link>
        ))}
      </section>
    </div>
  )
}

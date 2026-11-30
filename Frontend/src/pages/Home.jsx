import { Link } from 'react-router-dom'
import { ArrowLeftRight, CalendarDays, Table2, Trophy, Users } from 'lucide-react'
import { TEAMS, logoUrl } from '../data/teams.js'

const FEATURES = [
  { to: '/fantasy', title: 'Fantasy Team', text: 'Pick two teams and get the best Dream11 XI.', icon: Trophy },
  { to: '/head-to-head', title: 'Head to Head', text: 'Batter vs bowler numbers from every IPL ball.', icon: ArrowLeftRight },
  { to: '/matches', title: 'Matches', text: 'Fixtures and results.', icon: CalendarDays },
  { to: '/squads', title: 'Squads', text: 'Every player, role and credit value.', icon: Users },
  { to: '/points-table', title: 'Points Table', text: 'Where each team stands.', icon: Table2 },
]

export default function Home() {
  return (
    <div className="space-y-16">
      <section className="py-12 text-center">
        <h1 className="text-4xl font-extrabold uppercase tracking-wider drop-shadow-[0_0_15px_rgba(255,204,0,0.6)] sm:text-6xl">
          IPL Fantasy Team Predictor
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg font-semibold text-white/90 drop-shadow">
          Predict the best Dream11 XI for any IPL match, using head-to-head records, venue history and recent form.
        </p>
        <Link to="/fantasy" className="btn mt-10 border-2 border-white text-lg uppercase tracking-widest">
          Create Your Team
        </Link>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(({ to, title, text, icon: Icon }) => (
          <Link key={to} to={to} className="card transition hover:-translate-y-1 hover:border-highlight/60">
            <Icon className="mb-3 text-highlight" />
            <h2 className="text-lg font-bold">{title}</h2>
            <p className="mt-1 text-sm text-muted">{text}</p>
          </Link>
        ))}
      </section>

      <section className="flex flex-wrap items-center justify-center gap-6">
        {TEAMS.map((team) => (
          <img
            key={team.code}
            src={logoUrl(team)}
            alt={team.name}
            title={team.name}
            loading="lazy"
            className="h-16 w-16 object-contain drop-shadow-lg"
          />
        ))}
      </section>
    </div>
  )
}

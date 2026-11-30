import { Link, NavLink } from 'react-router-dom'
import { ArrowLeftRight, CalendarDays, Table2, Trophy, Users } from 'lucide-react'

const LINKS = [
  { to: '/matches', label: 'Matches', icon: CalendarDays },
  { to: '/squads', label: 'Squads', icon: Users },
  { to: '/points-table', label: 'Points Table', icon: Table2 },
  { to: '/fantasy', label: 'Fantasy Team', icon: Trophy },
  { to: '/head-to-head', label: 'Head to Head', icon: ArrowLeftRight },
]

export default function Navbar() {
  return (
    <header className="sticky top-0 z-20 border-b border-white/10 bg-primary/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
        <Link to="/" className="flex shrink-0 items-center gap-2 font-extrabold tracking-wide" aria-label="Predict-11 home">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-highlight text-sm font-extrabold text-primary">
            11
          </span>
          <span className="hidden sm:inline">Predict-11</span>
        </Link>

        <nav className="flex flex-1 items-center gap-1 overflow-x-auto sm:justify-end">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold transition ${
                  isActive ? 'bg-highlight text-black' : 'text-white/80 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon size={16} aria-hidden="true" />
                  <span className={isActive ? '' : 'hidden md:inline'}>{label}</span>
                </>
              )}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}

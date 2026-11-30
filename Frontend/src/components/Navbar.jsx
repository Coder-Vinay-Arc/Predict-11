import { NavLink } from 'react-router-dom'
import { ArrowLeftRight, CalendarDays, House, Table2, Trophy, Users } from 'lucide-react'

const LINKS = [
  { to: '/', label: 'Home', icon: House },
  { to: '/matches', label: 'Matches', icon: CalendarDays },
  { to: '/squads', label: 'Squads', icon: Users },
  { to: '/points-table', label: 'Points Table', icon: Table2 },
  { to: '/fantasy', label: 'Fantasy Team', icon: Trophy },
  { to: '/head-to-head', label: 'Head to Head', icon: ArrowLeftRight },
]

export default function Navbar() {
  return (
    <header className="sticky top-0 z-20 border-b border-white/10 bg-primary/80 backdrop-blur">
      <nav className="mx-auto flex max-w-6xl items-center gap-1 overflow-x-auto px-4 py-3">
        {LINKS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold transition ${
                isActive ? 'bg-highlight text-black' : 'text-white/80 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}
      </nav>
    </header>
  )
}

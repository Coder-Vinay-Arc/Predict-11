import { useState } from 'react'
import { ArrowLeft } from 'lucide-react'
import { getStatic } from '../api.js'
import useAsync from '../hooks/useAsync.js'
import { findTeam, flagUrl } from '../data/teams.js'
import Loading from '../components/Loading.jsx'
import ErrorMessage from '../components/ErrorMessage.jsx'
import SquadTeamCard from '../components/SquadTeamCard.jsx'
import PlayerRow from '../components/PlayerRow.jsx'

const ROLES = ['All', 'WK-Batter', 'Batter', 'All-Rounder', 'Bowler']

export default function Squads() {
  const { data, error, loading } = useAsync(() => getStatic('squads.json'))
  const [teamName, setTeamName] = useState(null)
  const [role, setRole] = useState('All')

  if (loading) return <Loading text="Loading squads..." />
  if (error) return <ErrorMessage error={error} />

  const squads = (data && data.squads) || []
  const selected = squads.find((s) => s.team_name === teamName)

  const select = (squad) => {
    setTeamName(squad.team_name)
    setRole('All')
  }

  if (!selected) {
    return (
      <section className="space-y-6">
        <h1 className="text-center text-3xl font-bold text-highlight">Squads</h1>
        {squads.length === 0 ? (
          <div className="card text-center text-muted">No squads data available.</div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {squads.map((squad) => (
              <SquadTeamCard key={squad.team_name} squad={squad} onSelect={select} />
            ))}
          </div>
        )}
      </section>
    )
  }

  const team = findTeam(selected.team_name)
  const players = selected.players.filter((p) => role === 'All' || p.role === role)

  return (
    <section className="space-y-6">
      <button type="button" className="btn" onClick={() => setTeamName(null)}>
        <ArrowLeft size={18} aria-hidden="true" /> All teams
      </button>

      <div className="flex items-center gap-4">
        {team && (
          <img
            src={flagUrl(team)}
            alt={`${team.name} flag`}
            className="h-16 w-16 rounded-full border-2 object-cover"
            style={{ borderColor: team.color }}
          />
        )}
        <div>
          <h1 className="text-2xl font-bold">{selected.team_name}</h1>
          <p className="text-muted">{selected.players.length} players</p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {ROLES.map((r) => (
          <button
            key={r}
            type="button"
            onClick={() => setRole(r)}
            aria-pressed={role === r}
            className={`rounded-full border px-4 py-1.5 text-sm transition ${
              role === r
                ? 'border-highlight bg-highlight text-primary'
                : 'border-white/20 text-muted hover:border-white/50'
            }`}
          >
            {r}
          </button>
        ))}
      </div>

      {players.length === 0 ? (
        <div className="card text-center text-muted">No players for this role.</div>
      ) : (
        <ul className="grid gap-3 md:grid-cols-2">
          {players.map((player) => (
            <PlayerRow key={player.name} player={player} />
          ))}
        </ul>
      )}
    </section>
  )
}

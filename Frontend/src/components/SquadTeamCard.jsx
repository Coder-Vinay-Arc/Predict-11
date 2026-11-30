import { Users } from 'lucide-react'
import { findTeam, flagUrl } from '../data/teams.js'

export default function SquadTeamCard({ squad, onSelect }) {
  const team = findTeam(squad.team_name)

  return (
    <button
      type="button"
      onClick={() => onSelect(squad)}
      className="relative flex h-40 cursor-pointer items-end overflow-hidden rounded-xl border-b-4 bg-secondary bg-cover bg-center text-left transition hover:-translate-y-1"
      style={{
        borderColor: team ? team.color : 'transparent',
        backgroundImage: team ? `url('${flagUrl(team)}')` : undefined,
      }}
    >
      <span className="absolute right-2 top-2 flex items-center gap-1 rounded-full bg-black/60 px-2 py-1 text-xs">
        <Users size={14} aria-hidden="true" />
        {squad.players.length}
      </span>
      <span className="w-full bg-black/60 px-3 py-2 font-semibold">{squad.team_name}</span>
    </button>
  )
}

import { useState } from 'react'
import { findTeam } from '../data/teams.js'

const ROLE_LABEL = {
  Wicketkeeper: 'Wicket Keeper',
  Batsman: 'Batter',
  'All-Rounder': 'All Rounder',
  Bowler: 'Bowler',
}

function initials(name) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase()
}

export default function FantasyPlayerCard({ player, image, badge, large = false }) {
  const [failed, setFailed] = useState(false)
  const team = findTeam(player.team)
  const color = team ? team.color : '#b0b3d6'
  const size = large ? 'h-20 w-20' : 'h-16 w-16'

  return (
    <div
      className="flex items-center gap-4 rounded-xl bg-white/5 p-3 transition hover:-translate-y-1 hover:shadow-xl"
      style={{ borderLeft: `5px solid ${color}` }}
    >
      <div className={`relative shrink-0 ${size}`}>
        {image && !failed ? (
          <img
            src={image}
            alt={player.name}
            loading="lazy"
            onError={() => setFailed(true)}
            className="h-full w-full rounded-full border-2 border-white/20 bg-primary object-cover object-top"
          />
        ) : (
          <div
            role="img"
            aria-label={player.name}
            className="flex h-full w-full items-center justify-center rounded-full border-2 border-white/20 bg-primary font-bold text-muted"
          >
            {initials(player.name)}
          </div>
        )}
        {badge && (
          <span
            className={`absolute -bottom-1 -right-1 flex h-7 min-w-7 items-center justify-center rounded-full px-1 text-xs font-bold text-black shadow ${
              badge === 'C' ? 'bg-highlight' : 'bg-gray-300'
            }`}
          >
            {badge}
          </span>
        )}
      </div>

      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold">{player.name}</p>
        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs">
          <span
            className="rounded-full px-2 py-0.5 font-bold"
            style={{ backgroundColor: color, color: '#000' }}
          >
            {player.team}
          </span>
          <span className="text-muted">{ROLE_LABEL[player.role] || player.role}</span>
        </div>
        <p className="mt-1 text-sm">
          <span className="font-semibold text-highlight">{player.credit} cr</span>
          {player.score != null && (
            <span className="ml-2 text-xs text-muted">rating {Math.round(player.score)}</span>
          )}
        </p>
      </div>
    </div>
  )
}

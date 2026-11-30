import { useState } from 'react'

const ROLE_STYLES = {
  'WK-Batter': 'bg-purple-500/30 text-purple-200',
  Batter: 'bg-blue-500/30 text-blue-200',
  'All-Rounder': 'bg-green-500/30 text-green-200',
  Bowler: 'bg-red-500/30 text-red-200',
}

function initials(name = '') {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

export default function PlayerRow({ player }) {
  const [broken, setBroken] = useState(false)

  return (
    <li className="card flex items-center gap-4 p-3">
      {player.image && !broken ? (
        <img
          src={player.image}
          alt={player.name}
          loading="lazy"
          onError={() => setBroken(true)}
          className="h-16 w-16 shrink-0 rounded-full bg-secondary object-cover object-top"
        />
      ) : (
        <div
          className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-secondary font-bold text-muted"
          role="img"
          aria-label={player.name}
        >
          {initials(player.name)}
        </div>
      )}
      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold">{player.name}</p>
        <p className="text-sm text-muted">{player.nationality}</p>
        <span className={`mt-1 inline-block rounded-full px-2 py-0.5 text-xs ${ROLE_STYLES[player.role] || 'bg-white/10'}`}>
          {player.role}
        </span>
      </div>
      <div className="text-right">
        <p className="text-lg font-bold text-highlight">{player.credits}</p>
        <p className="text-xs text-muted">credits</p>
      </div>
    </li>
  )
}

import { useState } from 'react'
import { flagUrl } from '../data/teams.js'

const initials = (name) =>
  name
    .split(' ')
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

// Photo first, then the team flag, then initials
function Avatar({ player, photo }) {
  const sources = [photo, flagUrl(player.team)].filter(Boolean)
  const [failed, setFailed] = useState(0)
  const src = sources[failed]

  if (!src) {
    return (
      <div className="flex h-28 w-28 items-center justify-center rounded-full border-4 border-white/80 bg-primary text-3xl font-extrabold">
        {initials(player.name)}
      </div>
    )
  }
  return (
    <img
      src={src}
      alt={src === photo ? player.name : `${player.team.name} flag`}
      onError={() => setFailed(failed + 1)}
      className="h-28 w-28 rounded-full border-4 border-white/80 object-cover shadow-lg"
    />
  )
}

export default function H2HPlayerCard({ player, photo, label }) {
  return (
    <div
      className="card flex w-full flex-col items-center gap-2 border-t-4 text-center"
      style={{ borderTopColor: player.team.color }}
    >
      <span className="text-xs font-semibold uppercase tracking-wider text-muted">{label}</span>
      {/* key resets the fallback state when the player changes */}
      <Avatar key={player.fullName} player={player} photo={photo} />
      <h3 className="break-words text-xl font-extrabold">{player.name}</h3>
      <p className="font-semibold text-highlight">{player.team.name}</p>
      {player.role && <p className="text-sm text-muted">{player.role}</p>}
    </div>
  )
}

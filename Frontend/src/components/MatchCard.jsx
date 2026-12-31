import { findTeam, flagUrl } from '../data/teams.js'

function TeamSide({ side }) {
  const team = findTeam(side && side.team_name)
  const label = (team && team.code) || (side && side.team_short_name) || 'TBD'
  return (
    <div className="flex w-24 flex-col items-center gap-2">
      {team ? (
        <img
          src={flagUrl(team)}
          alt={team.name}
          className="h-16 w-16 rounded-full border-2 border-white/30 object-cover"
        />
      ) : (
        <div className="h-16 w-16 rounded-full border-2 border-white/30 bg-secondary" />
      )}
      <span className="font-bold">{label}</span>
      {side && side.score && <span className="text-sm">{side.score}</span>}
    </div>
  )
}

// Dates arrive as "2025-05-07T19:30:00.000+0530"; read them as written (venue time)
function formatStart(value) {
  if (!value || typeof value !== 'string') return 'Time TBD'
  const [date, time = ''] = value.split('T')
  const [y, m, d] = date.split('-').map(Number)
  if (!y || !m || !d) return 'Time TBD'
  const day = new Date(y, m - 1, d).toLocaleDateString(undefined, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
  return time ? `${day}, ${time.slice(0, 5)}` : day
}

export default function MatchCard({ match, live = false }) {
  const [first, second] = match.teams || []
  const teamA = findTeam(first && first.team_name)
  const teamB = findTeam(second && second.team_name)
  const title = match.match_full_name || match.match_name || 'IPL match'

  return (
    <article className="card relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 flex opacity-20" aria-hidden="true">
        <div
          className="w-1/2 bg-cover bg-center"
          style={teamA ? { backgroundImage: `url('${flagUrl(teamA)}')` } : undefined}
        />
        <div
          className="w-1/2 bg-cover bg-center"
          style={teamB ? { backgroundImage: `url('${flagUrl(teamB)}')` } : undefined}
        />
      </div>

      <div className="relative flex flex-col items-center gap-4 text-center">
        <h2 className="text-lg font-semibold">{title}</h2>
        <div className="flex items-center justify-center gap-4">
          <TeamSide side={first} />
          <span className="font-bold text-highlight">VS</span>
          <TeamSide side={second} />
        </div>
        <p className="text-muted">
          {live ? match.match_status || 'In progress' : formatStart(match.game_date_time)}
        </p>
        {match.result && <p className="font-semibold">{match.result}</p>}
        <p className="text-sm text-muted">{match.venue || 'Venue information unavailable'}</p>
        <span
          className={`rounded-full px-3 py-1 text-xs font-bold ${
            live ? 'bg-red-600 text-white' : 'bg-highlight text-primary'
          }`}
        >
          {live ? 'LIVE' : match.result ? 'RESULT' : 'UPCOMING'}
        </span>
      </div>
    </article>
  )
}

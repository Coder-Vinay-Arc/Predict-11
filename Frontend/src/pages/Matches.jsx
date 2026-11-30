import { getJson, getStatic } from '../api.js'
import useAsync from '../hooks/useAsync.js'
import Loading from '../components/Loading.jsx'
import ErrorMessage from '../components/ErrorMessage.jsx'
import MatchCard from '../components/MatchCard.jsx'

const hasMatches = (data) =>
  (data.current_matches || []).length > 0 || (data.upcoming_matches || []).length > 0

// Live data first, the saved 2025 schedule when the live feed is unavailable or has no matches
async function loadMatches() {
  try {
    const live = await getJson('/api/live-matches')
    if (hasMatches(live)) return { ...live, saved: false }
  } catch {
    // fall through to the saved schedule
  }
  return { ...(await getStatic('ipl_matches_2025.json')), saved: true }
}

export default function Matches() {
  const { data, error, loading } = useAsync(loadMatches)

  if (loading) return <Loading text="Loading matches..." />
  if (error) return <ErrorMessage>Unable to load match data. Please try again later.</ErrorMessage>

  const current = data.current_matches || []
  const upcoming = (data.upcoming_matches || []).slice(0, 6)

  return (
    <section className="space-y-6">
      <h1 className="text-center text-3xl font-bold text-highlight">Matches</h1>

      {data.saved && (
        <p className="text-center text-sm text-muted">
          No live matches right now, showing the saved 2025 schedule
          {data.last_mod_date ? ` (updated ${new Date(data.last_mod_date).toLocaleDateString()})` : ''}.
        </p>
      )}

      {current.length === 0 && upcoming.length === 0 && (
        <div className="card text-center text-muted">No live or upcoming matches available.</div>
      )}

      <div className="grid gap-5 md:grid-cols-2">
        {current.map((match, i) => (
          <MatchCard key={match.game_id ?? `live-${i}`} match={match} live />
        ))}
        {upcoming.map((match, i) => (
          <MatchCard key={match.game_id ?? `up-${i}`} match={match} />
        ))}
      </div>
    </section>
  )
}

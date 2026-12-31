import { getJson, getStatic } from '../api.js'
import useAsync from '../hooks/useAsync.js'
import Loading from '../components/Loading.jsx'
import ErrorMessage from '../components/ErrorMessage.jsx'
import MatchCard from '../components/MatchCard.jsx'

// Today's date as "2027-03-27", to compare with the dates in the feed
const today = () => new Date().toLocaleDateString('en-CA')

// Live and coming matches from the feed (it can still list matches that are long over),
// and the latest finished matches from the saved results
async function loadMatches() {
  const [live, results] = await Promise.all([
    getJson('/api/live-matches').catch(() => ({})),
    getStatic('results.json').catch(() => null),
  ])
  const current = live.current_matches || []
  const upcoming = (live.upcoming_matches || []).filter((m) => String(m.game_date_time).slice(0, 10) >= today())
  if (!results && current.length === 0 && upcoming.length === 0) throw new Error('No match data')
  return { current, upcoming: upcoming.slice(0, 6), results: results || [] }
}

export default function Matches() {
  const { data, error, loading } = useAsync(loadMatches)

  if (loading) return <Loading text="Loading matches..." />
  if (error) return <ErrorMessage>Unable to load match data. Please try again later.</ErrorMessage>

  const { current, upcoming, results } = data

  return (
    <section className="space-y-6">
      <h1 className="text-center text-3xl font-bold text-highlight">Matches</h1>

      {current.length === 0 && upcoming.length === 0 ? (
        <p className="text-center text-sm text-muted">No live or upcoming matches to show right now.</p>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {current.map((match, i) => (
            <MatchCard key={match.game_id ?? `live-${i}`} match={match} live />
          ))}
          {upcoming.map((match, i) => (
            <MatchCard key={match.game_id ?? `up-${i}`} match={match} />
          ))}
        </div>
      )}

      {results.length > 0 && (
        <>
          <h2 className="text-center text-xl font-bold">Latest results</h2>
          <div className="grid gap-5 md:grid-cols-2">
            {results.map((match) => (
              <MatchCard key={match.game_id} match={match} />
            ))}
          </div>
        </>
      )}
    </section>
  )
}

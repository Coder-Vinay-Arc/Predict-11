import { useState } from 'react'
import { getJson, getStatic, postJson } from '../api.js'
import useAsync from '../hooks/useAsync.js'
import { findTeam } from '../data/teams.js'
import ErrorMessage from '../components/ErrorMessage.jsx'
import H2HPlayerInput from '../components/H2HPlayerInput.jsx'
import H2HPlayerCard from '../components/H2HPlayerCard.jsx'
import H2HStats from '../components/H2HStats.jsx'

// Teams that no longer play have no flag or colour of their own
const teamOf = (name) => findTeam(name) || { name, code: name.split(' ').map((w) => w[0]).join(''), color: '#94a3b8' }

// Everyone who has played in the IPL, not only the current squads
async function loadData() {
  const [images, { players }] = await Promise.all([
    getStatic('player_images.json').catch(() => ({})),
    getJson('/api/players'),
  ])
  return {
    images,
    players: players
      .map((p) => ({ ...p, team: teamOf(p.team), role: p.role || `Last played IPL ${p.lastSeason}` }))
      .sort((a, b) => b.matches - a.matches),
  }
}

// Finds the player for typed text when nothing was picked from the list
function matchPlayer(players, text) {
  const key = text.trim().toLowerCase()
  return players.find((p) => p.name.toLowerCase() === key || p.fullName.toLowerCase() === key)
}

export default function HeadToHead() {
  const { data, error, loading } = useAsync(loadData)
  const [batterText, setBatterText] = useState('')
  const [bowlerText, setBowlerText] = useState('')
  const [batter, setBatter] = useState(null)
  const [bowler, setBowler] = useState(null)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)

  if (error) {
    return <ErrorMessage>Could not load the player list. {error.message}</ErrorMessage>
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!data) return
    const b = batter || matchPlayer(data.players.filter((p) => p.batted), batterText)
    const w = bowler || matchPlayer(data.players.filter((p) => p.bowled), bowlerText)
    if (!b || !w) {
      setResult({ message: `Pick ${!b ? 'a batter' : 'a bowler'} from the suggestions.` })
      return
    }
    setBatter(b)
    setBowler(w)
    setBusy(true)
    setResult(null)
    try {
      const stats = await postJson('/analyze', { batter: b.fullName, bowler: w.fullName })
      setResult({ batter: b, bowler: w, stats })
    } catch (err) {
      const notFound = /no head-to-head/i.test(err.message)
      setResult({
        message: notFound ? `No data found for ${b.name} vs ${w.name}.` : err.message,
        batter: b,
        bowler: w,
      })
    } finally {
      setBusy(false)
    }
  }

  const batters = data ? data.players.filter((p) => p.batted) : []
  const bowlers = data ? data.players.filter((p) => p.bowled) : []

  return (
    <section>
      <h1 className="mb-2 text-center text-3xl font-extrabold">IPL Head-to-Head Analysis</h1>
      <p className="mb-6 text-center text-muted">Explore the statistical battle between batters and bowlers</p>

      <form onSubmit={handleSubmit} className="card mx-auto mb-6 grid max-w-xl gap-4">
        <H2HPlayerInput
          label="Batter"
          placeholder="e.g. MS Dhoni"
          players={batters}
          value={batterText}
          onChange={(text) => {
            setBatterText(text)
            setBatter(null)
          }}
          onPick={(p) => {
            setBatter(p)
            setBatterText(p.name)
          }}
        />
        <H2HPlayerInput
          label="Bowler"
          placeholder="e.g. Jasprit Bumrah"
          players={bowlers}
          value={bowlerText}
          onChange={(text) => {
            setBowlerText(text)
            setBowler(null)
          }}
          onPick={(p) => {
            setBowler(p)
            setBowlerText(p.name)
          }}
        />
        <button type="submit" className="btn" disabled={loading || busy || !batterText.trim() || !bowlerText.trim()}>
          {loading ? 'Loading data...' : busy ? 'Analyzing...' : 'Analyze Matchup'}
        </button>
      </form>

      {result && (
        <div className="grid items-start gap-4 md:grid-cols-2 lg:grid-cols-[1fr_2fr_1fr]" aria-live="polite">
          {result.batter && (
            <div className="md:order-1">
              <H2HPlayerCard player={result.batter} photo={data.images[result.batter.name]} label="Batter" />
            </div>
          )}
          <div className="md:order-3 md:col-span-2 lg:order-2 lg:col-span-1">
            {result.stats ? (
              <H2HStats stats={result.stats} />
            ) : (
              <div className="card text-center text-red-200">{result.message}</div>
            )}
          </div>
          {result.bowler && (
            <div className="md:order-2 lg:order-3">
              <H2HPlayerCard player={result.bowler} photo={data.images[result.bowler.name]} label="Bowler" />
            </div>
          )}
        </div>
      )}
    </section>
  )
}

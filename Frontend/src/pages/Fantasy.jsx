import { useEffect, useRef, useState } from 'react'
import { getStatic, postJson } from '../api.js'
import useAsync from '../hooks/useAsync.js'
import { findTeam, logoUrl } from '../data/teams.js'
import { VENUES } from '../data/venues.js'
import Loading from '../components/Loading.jsx'
import ErrorMessage from '../components/ErrorMessage.jsx'
import FantasyPlayerCard from '../components/FantasyPlayerCard.jsx'
import FantasySquadPicker from '../components/FantasySquadPicker.jsx'

const SECTIONS = [
  { role: 'Wicketkeeper', title: 'Wicket Keepers' },
  { role: 'Batsman', title: 'Batsmen' },
  { role: 'All-Rounder', title: 'All Rounders' },
  { role: 'Bowler', title: 'Bowlers' },
]

function TeamLogo({ name }) {
  const team = findTeam(name)
  if (!team) return null
  return <img src={logoUrl(team)} alt={team.name} className="h-16 w-16 object-contain sm:h-20 sm:w-20" />
}

function Result({ result, images }) {
  const [name1, name2] = (result.match || '').split(' vs ')
  const players = result.players || []
  const byName = (name) => players.find((p) => p.name === name)
  const captain = byName(result.captain)
  const viceCaptain = byName(result.vice_captain)
  const badgeFor = (p) => (p.name === result.captain ? 'C' : p.name === result.vice_captain ? 'VC' : null)

  return (
    <section className="mt-8 space-y-6" aria-live="polite">
      <div className="card flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <TeamLogo name={name1} />
          <span className="text-xl font-bold text-accent">VS</span>
          <TeamLogo name={name2} />
        </div>
        <div className="min-w-0 sm:text-right">
          <p className="text-lg font-semibold">{result.match}</p>
          <p className="text-sm text-muted">{result.venue}</p>
        </div>
        <div className="w-full rounded-xl bg-white/5 px-5 py-3 text-center sm:w-auto">
          <p className="text-sm text-muted">Total credits</p>
          <p className="text-2xl font-bold text-accent">
            {result.total_credits}
            <span className="text-base text-muted"> / 100</span>
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {captain && (
          <div>
            <h3 className="mb-2 font-semibold text-highlight">Captain</h3>
            <FantasyPlayerCard player={captain} image={images[captain.name]} badge="C" large />
          </div>
        )}
        {viceCaptain && (
          <div>
            <h3 className="mb-2 font-semibold text-muted">Vice Captain</h3>
            <FantasyPlayerCard player={viceCaptain} image={images[viceCaptain.name]} badge="VC" large />
          </div>
        )}
      </div>

      {SECTIONS.map(({ role, title }) => {
        const list = players.filter((p) => p.role === role)
        if (list.length === 0) return null
        return (
          <div key={role} className="card">
            <h3 className="mb-4 text-lg font-semibold">
              {title} <span className="text-sm text-muted">({list.length})</span>
            </h3>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {list.map((p) => (
                <FantasyPlayerCard key={p.name} player={p} image={images[p.name]} badge={badgeFor(p)} />
              ))}
            </div>
          </div>
        )
      })}
    </section>
  )
}

export default function Fantasy() {
  const squadsState = useAsync(() => getStatic('squads.json'))
  const [images, setImages] = useState({})
  const [team1, setTeam1] = useState('')
  const [team2, setTeam2] = useState('')
  const [venue, setVenue] = useState(VENUES[0])
  const [xi1, setXi1] = useState([])
  const [xi2, setXi2] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const resultRef = useRef(null)

  // Photos are optional, so a failed request is ignored
  useEffect(() => {
    getStatic('player_images.json').then(setImages).catch(() => {})
  }, [])

  const squads = squadsState.data ? squadsState.data.squads : []

  useEffect(() => {
    if (squads.length > 1 && !team1) {
      setTeam1(squads[0].team_name)
      setTeam2(squads[1].team_name)
    }
  }, [squads, team1])

  // Bring the prediction into view once it arrives
  useEffect(() => {
    if (result && resultRef.current) {
      resultRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [result])

  if (squadsState.loading) return <Loading text="Loading squads..." />
  if (squadsState.error) return <ErrorMessage error={squadsState.error} />

  const playersOf = (name) => (squads.find((s) => s.team_name === name) || { players: [] }).players
  const sameTeam = team1 === team2
  const ready = !sameTeam && xi1.length === 11 && xi2.length === 11

  const changeTeam1 = (name) => {
    setTeam1(name)
    setXi1([])
  }
  const changeTeam2 = (name) => {
    setTeam2(name)
    setXi2([])
  }

  const predict = async (e) => {
    e.preventDefault()
    if (!ready || busy) return
    setBusy(true)
    setError('')
    try {
      const data = await postJson('/api/predict', {
        team1,
        team2,
        venue,
        team1_playing11: xi1,
        team2_playing11: xi2,
      })
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const teamOptions = squads.map((s) => (
    <option key={s.team_name} value={s.team_name}>
      {s.team_name}
    </option>
  ))

  return (
    <div>
      <h1 className="mb-6 text-center text-3xl font-bold text-accent">Dream11 Team Predictor</h1>

      <form onSubmit={predict} className="card space-y-4">
        <h2 className="text-xl font-semibold">Predict a match</h2>
        <div className="grid gap-4 md:grid-cols-3">
          <label className="block text-sm text-muted">
            Team 1
            <select className="field mt-1 w-full" value={team1} onChange={(e) => changeTeam1(e.target.value)}>
              {teamOptions}
            </select>
          </label>
          <label className="block text-sm text-muted">
            Team 2
            <select className="field mt-1 w-full" value={team2} onChange={(e) => changeTeam2(e.target.value)}>
              {teamOptions}
            </select>
          </label>
          <label className="block text-sm text-muted">
            Venue
            <select className="field mt-1 w-full" value={venue} onChange={(e) => setVenue(e.target.value)}>
              {VENUES.map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </label>
        </div>

        {sameTeam && <p className="text-sm text-accent">Choose two different teams.</p>}

        <div className="grid gap-4 md:grid-cols-2">
          <FantasySquadPicker title={team1} players={playersOf(team1)} selected={xi1} onChange={setXi1} />
          <FantasySquadPicker title={team2} players={playersOf(team2)} selected={xi2} onChange={setXi2} />
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <button type="submit" className="btn" disabled={!ready || busy}>
            {busy ? 'Predicting...' : 'Predict Dream11 Team'}
          </button>
          {busy && <span className="text-sm text-muted">The first request can take a few seconds.</span>}
          {!busy && !ready && !sameTeam && (
            <span className="text-sm text-muted">Pick exactly 11 players for each team.</span>
          )}
        </div>
        {error && (
          <p role="alert" className="text-sm font-semibold text-red-300">
            {error}
          </p>
        )}
      </form>

      {result && (
        <div ref={resultRef} className="scroll-mt-20">
          <Result result={result} images={images} />
        </div>
      )}
    </div>
  )
}

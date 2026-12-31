import { STATIC_URL } from '../config.js'

export const TEAMS = [
  { name: 'Chennai Super Kings', code: 'CSK', slug: 'chennai-super-kings', color: '#FFCC00' },
  { name: 'Delhi Capitals', code: 'DC', slug: 'delhi-capitals', color: '#0078BC' },
  { name: 'Gujarat Titans', code: 'GT', slug: 'gujarat-titans', color: '#87CEEB' },
  { name: 'Kolkata Knight Riders', code: 'KKR', slug: 'kolkata-knight-riders', color: '#7300AB' },
  { name: 'Lucknow Super Giants', code: 'LSG', slug: 'lucknow-super-giants', color: '#0057B8' },
  { name: 'Mumbai Indians', code: 'MI', slug: 'mumbai-indians', color: '#004BA0' },
  { name: 'Punjab Kings', code: 'PBKS', slug: 'punjab-kings', color: '#ED1B24' },
  { name: 'Rajasthan Royals', code: 'RR', slug: 'rajasthan-royals', color: '#FF69B4' },
  { name: 'Royal Challengers Bengaluru', code: 'RCB', slug: 'royal-challengers-bengaluru', color: '#EC1C24' },
  { name: 'Sunrisers Hyderabad', code: 'SRH', slug: 'sunrisers-hyderabad', color: '#FF822A' },
].map((team) => ({ ...team, file: team.name.replaceAll(' ', '_') }))

// Other spellings that show up in the data
const ALIASES = {
  'Royal Challengers Bangalore': 'RCB',
  'Punjab Kings XI': 'PBKS',
  'Kings XI Punjab': 'PBKS',
  'Delhi Daredevils': 'DC',
  PK: 'PBKS',
}

// Finds a team by full name, short code or slug. Returns undefined when unknown.
export function findTeam(value) {
  if (!value) return undefined
  const key = ALIASES[value] || value
  return TEAMS.find((t) => t.name === key || t.code === key || t.slug === key)
}

export const logoUrl = (team) => `${STATIC_URL}/team_logos/${team.file}.png`
export const flagUrl = (team) => `${STATIC_URL}/flags/${team.file}.jpg`

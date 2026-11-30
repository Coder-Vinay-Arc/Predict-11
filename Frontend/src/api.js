import { API_URL } from './config.js'

async function parse(res) {
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error((data && data.error) || `Request failed (${res.status})`)
  }
  return data
}

export async function getJson(path) {
  return parse(await fetch(`${API_URL}${path}`))
}

export async function postJson(path, body) {
  return parse(
    await fetch(`${API_URL}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  )
}

// Files the backend serves under /static, e.g. getStatic('squads.json')
export const getStatic = (file) => getJson(`/static/${file}`)

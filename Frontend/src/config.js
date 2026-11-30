// Backend address. Set VITE_API_URL to override it (for example in a .env.local file).
const LOCAL_API_URL = 'http://localhost:5000'
const PRODUCTION_API_URL = 'https://predict-11.vercel.app'

export const API_URL =
  import.meta.env.VITE_API_URL || (import.meta.env.DEV ? LOCAL_API_URL : PRODUCTION_API_URL)

// The backend serves data files, flags, team logos and squads under /static
export const STATIC_URL = `${API_URL}/static`

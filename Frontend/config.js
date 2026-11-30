// Where the backend lives. Set PRODUCTION_API_URL to the backend's Vercel address.
const PRODUCTION_API_URL = 'https://REPLACE-WITH-BACKEND-URL.vercel.app';
const LOCAL_API_URL = 'http://localhost:5000';

const isProduction = window.location.hostname !== 'localhost' &&
                    !window.location.hostname.includes('127.0.0.1');
const apiBaseUrl = isProduction ? PRODUCTION_API_URL : LOCAL_API_URL;

export default {
    apiBaseUrl,
    // The backend serves data files, flags, team logos and squads under /static
    staticBaseUrl: `${apiBaseUrl}/static`
};

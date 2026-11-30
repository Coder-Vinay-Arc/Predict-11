import { useEffect } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Navbar from './Navbar.jsx'
import Footer from './Footer.jsx'
import stadium from '../assets/stadium.png'

const TITLES = {
  '/matches': 'Matches',
  '/squads': 'Squads',
  '/points-table': 'Points Table',
  '/fantasy': 'Fantasy Team',
  '/head-to-head': 'Head to Head',
}

export default function Layout() {
  const { pathname } = useLocation()

  // Each page starts at the top and gets its own tab title
  useEffect(() => {
    window.scrollTo(0, 0)
    document.title = TITLES[pathname]
      ? `${TITLES[pathname]} | Predict-11`
      : 'Predict-11 | IPL Fantasy Team Predictor'
  }, [pathname])

  return (
    <div className="relative flex min-h-screen flex-col">
      <div
        className="fixed inset-0 -z-20 bg-cover bg-center"
        style={{ backgroundImage: `url(${stadium})` }}
      />
      <div className="fixed inset-0 -z-10 bg-gradient-to-br from-primary/60 via-secondary/50 to-primary/70" />
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Outlet />
      </main>
      <Footer />
    </div>
  )
}

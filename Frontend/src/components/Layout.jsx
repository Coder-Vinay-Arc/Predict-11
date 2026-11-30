import { Outlet } from 'react-router-dom'
import Navbar from './Navbar.jsx'
import stadium from '../assets/stadium.png'

export default function Layout() {
  return (
    <div className="relative min-h-screen">
      <div
        className="fixed inset-0 -z-20 bg-cover bg-center"
        style={{ backgroundImage: `url(${stadium})` }}
      />
      <div className="fixed inset-0 -z-10 bg-gradient-to-br from-primary/60 via-secondary/50 to-primary/70" />
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  )
}

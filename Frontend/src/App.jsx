import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Home from './pages/Home.jsx'
import Matches from './pages/Matches.jsx'
import Squads from './pages/Squads.jsx'
import PointsTable from './pages/PointsTable.jsx'
import Fantasy from './pages/Fantasy.jsx'
import HeadToHead from './pages/HeadToHead.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="matches" element={<Matches />} />
        <Route path="squads" element={<Squads />} />
        <Route path="points-table" element={<PointsTable />} />
        <Route path="fantasy" element={<Fantasy />} />
        <Route path="head-to-head" element={<HeadToHead />} />
        <Route path="*" element={<Home />} />
      </Route>
    </Routes>
  )
}

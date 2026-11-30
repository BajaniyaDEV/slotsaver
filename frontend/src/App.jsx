
import { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import { getHealth } from './api'
import Board from './Board'
import AppointmentDetail from './AppointmentDetail'
import AskSlotSaver from './AskSlotSaver'
import Waitlist from './Waitlist'
import ModelInsights from './ModelInsights'

function AppContent() {
  const [health, setHealth] = useState(null)

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: 'down' }))
  }, [])

  const dot =
    health?.status === 'ok'
      ? 'bg-emerald-500'
      : health?.status === 'degraded'
      ? 'bg-amber-500'
      : 'bg-red-500'

  return (
    <div className="min-h-screen text-slate-800">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">

          <div className="flex items-center gap-6">
            <div>
              <h1 className="text-xl font-semibold">SlotSaver</h1>
              <p className="text-sm text-slate-500">
                No-show prediction and waitlist filling
              </p>
            </div>

            <nav className="flex flex-wrap gap-4 text-sm">
              <Link to="/" className="text-blue-600 hover:underline">
                Dashboard
              </Link>

              <Link to="/waitlist" className="text-blue-600 hover:underline">
                Waitlist
              </Link>

              <Link to="/ask-slotsaver" className="text-blue-600 hover:underline">
                Ask SlotSaver
              </Link>

              <Link to="/model-insights" className="text-blue-600 hover:underline">
                Model Insights
              </Link>
            </nav>
          </div>

          <div className="flex items-center gap-2 text-sm text-slate-500">
            <span className={`h-2.5 w-2.5 rounded-full ${health ? dot : 'bg-slate-300'}`} />
            API {health ? health.status : 'checking…'}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-6">
        <Routes>
          <Route path="/" element={<Board />} />

          <Route
            path="/appointments/:id"
            element={<AppointmentDetail />}
          />

          <Route
            path="/ask-slotsaver"
            element={<AskSlotSaver />}
          />

          <Route
            path="/waitlist"
            element={<Waitlist />}
          />

          <Route
            path="/model-insights"
            element={<ModelInsights />}
          />
        </Routes>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

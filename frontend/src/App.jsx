
import { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import { getHealth } from './api'
import Board from './Board'
import AppointmentDetail from './AppointmentDetail'
import AskSlotSaver from './AskSlotSaver'
import Waitlist from './Waitlist'
import ModelInsights from './ModelInsights'
import SignIn from './SignIn'
import { getUser, signOut, ROLE_LABELS } from './user'

function AppContent({ user, onSignOut }) {
  const [health, setHealth] = useState(null)
  const isClinicLead = user.role === 'clinic_lead'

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

              {isClinicLead && (
                <Link to="/model-insights" className="text-blue-600 hover:underline">
                  Model Insights
                </Link>
              )}
            </nav>
          </div>

          <div className="flex items-center gap-4 text-sm text-slate-500">
            <div className="flex items-center gap-2">
              <span className={`h-2.5 w-2.5 rounded-full ${health ? dot : 'bg-slate-300'}`} />
              API {health ? health.status : 'checking…'}
            </div>

            <span>
              Signed in as <span className="font-medium text-slate-700">{user.name}</span>{' '}
              ({ROLE_LABELS[user.role]})
            </span>

            <button
              type="button"
              onClick={onSignOut}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Sign out
            </button>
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
            element={
              isClinicLead ? (
                <ModelInsights />
              ) : (
                <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-800">
                  This page is for the clinic lead.
                </p>
              )
            }
          />
        </Routes>
      </main>
    </div>
  )
}

export default function App() {
  const [user, setCurrentUser] = useState(() => getUser())

  if (!user) {
    return <SignIn onSignIn={setCurrentUser} />
  }

  function handleSignOut() {
    signOut()
    setCurrentUser(null)
  }

  return (
    <BrowserRouter>
      <AppContent user={user} onSignOut={handleSignOut} />
    </BrowserRouter>
  )
}


import { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Link, Navigate } from 'react-router-dom'
import { getHealth } from './api'
import Board from './Board'
import AppointmentDetail from './AppointmentDetail'
import AskSlotSaver from './AskSlotSaver'
import Waitlist from './Waitlist'
import ModelInsights from './ModelInsights'
import SignIn from './SignIn'
import MyAppointments from './MyAppointments'
import RequestAppointment from './RequestAppointment'
import { getUser, signOut, ROLE_LABELS } from './user'

function Notice({ children }) {
  return <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-800">{children}</p>
}

function AppContent({ user, onSignOut }) {
  const [health, setHealth] = useState(null)
  const isPatient = user.role === 'patient'
  const isClinicLead = user.role === 'clinic_lead'

  // Patients get a notice instead of any staff page; staff get one on patient pages.
  const staffOnly = (element) =>
    isPatient ? <Notice>This page is for clinic staff.</Notice> : element
  const patientOnly = (element) =>
    isPatient ? element : <Notice>This page is for patients.</Notice>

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
              <p className="text-sm font-medium text-slate-700">LazLearner Community Clinic</p>
              <p className="text-sm text-slate-500">
                No-show prediction and waitlist filling
              </p>
            </div>

            {isPatient ? (
              <nav className="flex flex-wrap gap-4 text-sm">
                <Link to="/my-appointments" className="text-blue-600 hover:underline">
                  My appointments
                </Link>

                <Link to="/request-appointment" className="text-blue-600 hover:underline">
                  Request an appointment
                </Link>
              </nav>
            ) : (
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
            )}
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
          <Route
            path="/"
            element={isPatient ? <Navigate to="/my-appointments" replace /> : <Board />}
          />

          <Route
            path="/appointments/:id"
            element={staffOnly(<AppointmentDetail />)}
          />

          <Route
            path="/ask-slotsaver"
            element={staffOnly(<AskSlotSaver />)}
          />

          <Route
            path="/waitlist"
            element={staffOnly(<Waitlist />)}
          />

          <Route
            path="/model-insights"
            element={staffOnly(
              isClinicLead ? (
                <ModelInsights />
              ) : (
                <Notice>This page is for the clinic lead.</Notice>
              )
            )}
          />

          <Route
            path="/my-appointments"
            element={patientOnly(<MyAppointments user={user} />)}
          />

          <Route
            path="/request-appointment"
            element={patientOnly(<RequestAppointment user={user} />)}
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

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { cancelAppointment, getPatientAppointments } from './api'
import { formatDateTime } from './patientOptions'

const CANCELLABLE = ['booked', 'confirmed']

const STATUS_STYLES = {
  booked: 'bg-blue-50 text-blue-700',
  confirmed: 'bg-emerald-50 text-emerald-700',
  cancelled: 'bg-slate-100 text-slate-600',
}

const STATUS_LABELS = {
  booked: 'Booked',
  confirmed: 'Confirmed',
  cancelled: 'Cancelled',
  attended: 'Attended',
  no_show: 'Missed',
}

// Patients never see risk scores here; the API does not send them.
export default function MyAppointments({ user }) {
  const patientId = user.patientId
  const [appointments, setAppointments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [confirmingId, setConfirmingId] = useState(null)
  const [cancellingId, setCancellingId] = useState(null)
  const [cancelError, setCancelError] = useState('')

  useEffect(() => {
    let ignore = false

    async function load() {
      try {
        setLoading(true)
        setError('')
        const data = await getPatientAppointments(patientId)
        if (!ignore) setAppointments(data)
      } catch (err) {
        if (!ignore) setError(err.message || 'Unable to load your appointments.')
      } finally {
        if (!ignore) setLoading(false)
      }
    }

    load()
    return () => {
      ignore = true
    }
  }, [patientId])

  async function handleCancel(appointment) {
    try {
      setCancellingId(appointment.id)
      setCancelError('')
      setMessage('')
      const updated = await cancelAppointment(appointment.id, {
        actor: `patient:${patientId}`,
        patient_id: patientId,
      })
      setAppointments((previous) =>
        previous.map((item) =>
          item.id === appointment.id ? { ...item, status: updated.status } : item
        )
      )
      setConfirmingId(null)
      setMessage(`Your ${appointment.visit_type} appointment on ${formatDateTime(appointment.appointment_at)} is cancelled.`)
    } catch (err) {
      setCancelError(err.message || 'Cancelling failed. Please try again or call the clinic.')
    } finally {
      setCancellingId(null)
    }
  }

  return (
    <section>
      <div>
        <h2 className="text-xl font-semibold">My appointments</h2>
        <p className="mt-1 text-sm text-slate-500">
          Your upcoming visits. If you can't make one, please cancel so someone else can have the time.
        </p>
      </div>

      {loading && <p className="mt-5 text-sm text-slate-500">Loading your appointments...</p>}

      {error && (
        <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">{error}</p>
      )}

      {message && (
        <p className="mt-4 rounded-md bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p>
      )}

      {cancelError && (
        <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">{cancelError}</p>
      )}

      {!loading && !error && appointments.length === 0 && (
        <div className="mt-5 rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-600">
          You have no upcoming appointments.{' '}
          <Link to="/request-appointment" className="text-blue-600 hover:underline">
            Request an appointment
          </Link>
        </div>
      )}

      {appointments.length > 0 && (
        <ul className="mt-5 space-y-3">
          {appointments.map((appointment) => {
            const busy = cancellingId === appointment.id
            return (
              <li
                key={appointment.id}
                className="rounded-lg border border-slate-200 bg-white p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-semibold">{formatDateTime(appointment.appointment_at)}</p>
                    <p className="mt-1 text-sm text-slate-600">
                      {appointment.visit_type} with {appointment.provider}
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <span
                      className={`rounded-full px-3 py-1 text-xs ${
                        STATUS_STYLES[appointment.status] || 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {STATUS_LABELS[appointment.status] || appointment.status}
                    </span>

                    {CANCELLABLE.includes(appointment.status) && confirmingId !== appointment.id && (
                      <button
                        type="button"
                        onClick={() => {
                          setConfirmingId(appointment.id)
                          setCancelError('')
                        }}
                        disabled={cancellingId !== null}
                        className="rounded-md border border-red-500 px-3 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </div>

                {confirmingId === appointment.id && (
                  <div className="mt-3 flex flex-wrap items-center gap-2 rounded-md bg-red-50/60 p-3 text-sm">
                    <span className="mr-2">Cancel this appointment?</span>
                    <button
                      type="button"
                      onClick={() => handleCancel(appointment)}
                      disabled={busy}
                      className="rounded-md bg-red-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      {busy ? 'Cancelling...' : 'Yes'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmingId(null)}
                      disabled={busy}
                      className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      No
                    </button>
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}

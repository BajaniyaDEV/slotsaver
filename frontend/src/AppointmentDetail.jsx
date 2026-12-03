
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  getAppointment,
  cancelAppointment,
  getWaitlistSuggestions,
  bookFromWaitlist,
} from './api'
import { getUser } from './user'
import { concernDurationLabel, providerPreferenceLabel } from './patientOptions'

const CANCELLABLE = ['booked', 'confirmed']

const STATUS_LABELS = {
  booked: 'Booked',
  confirmed: 'Confirmed',
  cancelled: 'Cancelled',
  attended: 'Attended',
  no_show: 'No-show',
}

export default function AppointmentDetail() {
  const { id } = useParams()

  const [appointment, setAppointment] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Cancel flow
  const [confirmingCancel, setConfirmingCancel] = useState(false)
  const [reason, setReason] = useState('')
  const [cancelling, setCancelling] = useState(false)
  const [cancelError, setCancelError] = useState('')

  // Fill-this-slot flow
  const [suggestions, setSuggestions] = useState([])
  const [suggestionsLoading, setSuggestionsLoading] = useState(false)
  const [suggestionsError, setSuggestionsError] = useState('')
  const [bookingId, setBookingId] = useState(null)
  const [bookError, setBookError] = useState('')
  const [bookedMessage, setBookedMessage] = useState('')

  const isCancelled = appointment?.status === 'cancelled'
  const slotFilled = Boolean(bookedMessage)

  useEffect(() => {
    if (!isCancelled) return

    let ignore = false

    async function loadSuggestions() {
      try {
        setSuggestionsLoading(true)
        setSuggestionsError('')
        const data = await getWaitlistSuggestions(id)
        if (!ignore) setSuggestions(data.suggestions || [])
      } catch (err) {
        if (!ignore) setSuggestionsError(err.message || 'Unable to load waitlist suggestions.')
      } finally {
        if (!ignore) setSuggestionsLoading(false)
      }
    }

    loadSuggestions()
    return () => {
      ignore = true
    }
  }, [id, isCancelled])

  async function handleCancel() {
    try {
      setCancelling(true)
      setCancelError('')
      const updated = await cancelAppointment(id, {
        actor: getUser()?.name || 'unknown',
        reason: reason.trim(),
      })
      setAppointment(updated)
      setConfirmingCancel(false)
      setReason('')
    } catch (err) {
      setCancelError(err.message || 'Cancelling failed. Please try again.')
    } finally {
      setCancelling(false)
    }
  }

  async function handleBook(entry) {
    try {
      setBookingId(entry.id)
      setBookError('')
      await bookFromWaitlist({
        waitlist_entry_id: entry.id,
        appointment_at: appointment.appointment_at,
        provider: appointment.provider,
        actor: getUser()?.name || 'unknown',
      })
      setSuggestions((previous) => previous.filter((item) => item.id !== entry.id))
      setBookedMessage(`Booked ${entry.patient_name} into this slot`)
    } catch (err) {
      setBookError(err.message || 'Booking failed. Please try again.')
    } finally {
      setBookingId(null)
    }
  }

  useEffect(() => {
    async function loadAppointment() {
      try {
        setLoading(true)
        setError('')

        const data = await getAppointment(id)
        setAppointment(data)
      } catch (err) {
        setError(err.message || 'Unable to load appointment.')
      } finally {
        setLoading(false)
      }
    }

    loadAppointment()
  }, [id])

  function formatDate(value) {
    if (!value) return 'Not available'

    return new Date(value).toLocaleDateString('en-CA', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    })
  }

  function formatTime(value) {
    if (!value) return 'Not available'

    return new Date(value).toLocaleTimeString('en-CA', {
      hour: 'numeric',
      minute: '2-digit',
    })
  }

  function displayValue(value) {
    return value ?? 'Not available'
  }

  return (
    <section>
      <Link
        to="/"
        className="text-sm text-blue-600 hover:underline"
      >
        ← Back to Tomorrow's Board
      </Link>

      <div className="mt-5 rounded-lg border border-slate-200 bg-white p-6">
        <h2 className="text-xl font-semibold">
          Appointment Detail
        </h2>

        <p className="mt-2 text-sm text-slate-500">
          Appointment ID: {id}
        </p>

        {loading && (
          <p className="mt-5 text-sm text-slate-500">
            Loading appointment details...
          </p>
        )}

        {error && (
          <p className="mt-5 rounded-md bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}

        {!loading && appointment && (
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Patient</p>
              <p className="mt-1 font-semibold">
                {displayValue(
                  appointment.patient_name ??
                  appointment.patient?.display_name
                )}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Appointment Date</p>
              <p className="mt-1 font-semibold">
                {formatDate(appointment.appointment_at)}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Time</p>
              <p className="mt-1 font-semibold">
                {formatTime(appointment.appointment_at)}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Preferred Language</p>
              <p className="mt-1 font-semibold">
                {displayValue(
                  appointment.preferred_language ??
                  appointment.patient?.preferred_language
                )}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Visit Type</p>
              <p className="mt-1 font-semibold">
                {displayValue(appointment.visit_type)}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Provider</p>
              <p className="mt-1 font-semibold">
                {displayValue(
                  appointment.provider_name ??
                  appointment.provider?.name ??
                  appointment.provider
                )}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">No-show Risk</p>
              <p className="mt-1 font-semibold">
                {displayValue(
                  appointment.risk_level ??
                  appointment.risk ??
                  appointment.risk_score
                )}
              </p>
            </div>

            <div className="rounded-lg bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Approval Status</p>
              <p className="mt-1 font-semibold">
                {displayValue(STATUS_LABELS[appointment.status] ?? appointment.status)}
              </p>
            </div>
          </div>
        )}

        {!loading && appointment && CANCELLABLE.includes(appointment.status) && (
          <div className="mt-6 border-t border-slate-200 pt-5">
            {!confirmingCancel ? (
              <button
                type="button"
                onClick={() => {
                  setConfirmingCancel(true)
                  setCancelError('')
                }}
                className="rounded-md border border-red-500 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50"
              >
                Patient cancelled
              </button>
            ) : (
              <div className="rounded-lg border border-red-200 bg-red-50/50 p-4">
                <p className="text-sm font-medium text-slate-800">
                  Cancel this appointment?
                </p>

                <label
                  htmlFor="cancel-reason"
                  className="mt-3 block text-sm text-slate-600"
                >
                  Reason (optional)
                </label>
                <input
                  id="cancel-reason"
                  type="text"
                  value={reason}
                  maxLength={255}
                  disabled={cancelling}
                  onChange={(event) => setReason(event.target.value)}
                  placeholder="e.g. Patient called, feeling better"
                  className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />

                <div className="mt-3 flex gap-2">
                  <button
                    type="button"
                    onClick={handleCancel}
                    disabled={cancelling}
                    className="rounded-md bg-red-600 px-3 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                  >
                    {cancelling ? 'Cancelling...' : 'Yes'}
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmingCancel(false)}
                    disabled={cancelling}
                    className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    No
                  </button>
                </div>
              </div>
            )}

            {cancelError && (
              <p className="mt-3 rounded-md bg-red-50 p-3 text-sm text-red-700">
                {cancelError}
              </p>
            )}
          </div>
        )}

        {!loading && isCancelled && (
          <div className="mt-6 rounded-lg border border-slate-200 p-4">
            <h3 className="font-semibold">Fill this slot</h3>
            <p className="mt-1 text-sm text-slate-500">
              Waitlist patients who need a {appointment.visit_type} visit.
            </p>

            {bookedMessage && (
              <p className="mt-3 rounded-md bg-emerald-50 p-3 text-sm text-emerald-700">
                {bookedMessage}
              </p>
            )}

            {bookError && (
              <p className="mt-3 rounded-md bg-red-50 p-3 text-sm text-red-700">
                {bookError}
              </p>
            )}

            {suggestionsLoading && (
              <p className="mt-3 text-sm text-slate-500">Loading waitlist suggestions...</p>
            )}

            {suggestionsError && (
              <p className="mt-3 rounded-md bg-red-50 p-3 text-sm text-red-700">
                {suggestionsError}
              </p>
            )}

            {!suggestionsLoading && !suggestionsError && suggestions.length === 0 && !slotFilled && (
              <p className="mt-3 text-sm text-slate-500">
                No matching waitlist patients right now.
              </p>
            )}

            {suggestions.length > 0 && (
              <ul className="mt-3 divide-y divide-slate-200">
                {suggestions.map((entry) => (
                  <li key={entry.id} className="flex items-center justify-between gap-4 py-3">
                    <div className="text-sm">
                      <p className="font-medium">{entry.patient_name}</p>
                      <p className="text-slate-500">
                        {entry.visit_type} · Prefers {entry.preferred_time} ·{' '}
                        {providerPreferenceLabel(entry)}
                      </p>
                      {entry.concern && (
                        <p className="mt-1 text-slate-600">
                          {entry.concern}
                          {entry.concern_duration && (
                            <span className="text-slate-400">
                              {' '}({concernDurationLabel(entry.concern_duration)})
                            </span>
                          )}
                        </p>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleBook(entry)}
                      disabled={bookingId !== null || slotFilled}
                      className="rounded-md bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      {bookingId === entry.id ? 'Booking...' : 'Book'}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </section>
  )
}

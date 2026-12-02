
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getAppointment } from './api'

export default function AppointmentDetail() {
  const { id } = useParams()

  const [appointment, setAppointment] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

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
                {displayValue(appointment.status)}
              </p>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}

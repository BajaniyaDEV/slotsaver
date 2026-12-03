
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getWaitlist, createAction } from './api'
import { getUser } from './user'
import { concernDurationLabel, providerPreferenceLabel } from './patientOptions'

export default function Waitlist() {
  const [patients, setPatients] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [processingId, setProcessingId] = useState(null)

  async function loadWaitlist() {
    try {
      setError('')
      const data = await getWaitlist()
      setPatients(data)
    } catch (err) {
      setError(err.message || 'Unable to load waitlist.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadWaitlist()
  }, [])

  async function approvePatient(patient) {
    try {
      setProcessingId(patient.id)
      setError('')
      setMessage('')

      await createAction({
        action_type: 'waitlist_approval',
        target_type: 'waitlist_entry',
        target_id: patient.id,
        decision: 'approved',
        actor: getUser()?.name || 'unknown',
        note: 'Approved by staff',
      })

      setPatients((previous) =>
        previous.map((item) =>
          item.id === patient.id
            ? { ...item, status: 'approved' }
            : item
        )
      )

      setMessage(`${patient.patient_name} approved successfully.`)
    } catch (err) {
      setError(err.message || 'Approval failed. Please try again.')
    } finally {
      setProcessingId(null)
    }
  }

  return (
    <section>
      <Link to="/" className="text-sm text-blue-600 hover:underline">
        ← Back to Dashboard
      </Link>

      <div className="mt-5">
        <h2 className="text-xl font-semibold">Patient Waitlist</h2>
        <p className="mt-1 text-sm text-slate-500">
          Review and approve patients waiting for available appointments.
        </p>
      </div>

      {loading && (
        <p className="mt-5 text-sm text-slate-500">Loading waitlist...</p>
      )}

      {error && (
        <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {message && (
        <p className="mt-4 rounded-md bg-emerald-50 p-3 text-sm text-emerald-700">
          {message}
        </p>
      )}

      {!loading && !error && patients.length === 0 && (
        <p className="mt-5 text-sm text-slate-500">
          No waitlist patients found.
        </p>
      )}

      {!loading && patients.length > 0 && (
        <div className="mt-5 overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-slate-500">
              <tr>
                <th className="px-4 py-3">Patient</th>
                <th className="px-4 py-3">Visit Type</th>
                <th className="px-4 py-3">Preferred Time</th>
                <th className="px-4 py-3">Doctor</th>
                <th className="px-4 py-3">Concern</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-100">
              {patients.map((patient) => {
                const approved = patient.status === 'approved'
                const declined = ['declined', 'rejected'].includes(
                  patient.status
                )

                return (
                  <tr key={patient.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium">
                      {patient.patient_name}
                    </td>
                    <td className="px-4 py-3">{patient.visit_type}</td>
                    <td className="px-4 py-3">{patient.preferred_time}</td>
                    <td className="whitespace-nowrap px-4 py-3">
                      {providerPreferenceLabel(patient)}
                    </td>
                    <td className="max-w-xs px-4 py-3 text-slate-600">
                      {patient.concern || <span className="text-slate-400">None given</span>}
                      {patient.concern_duration && (
                        <span className="block text-xs text-slate-400">
                          {concernDurationLabel(patient.concern_duration)}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full px-3 py-1 text-xs ${
                        approved
                          ? 'bg-emerald-100 text-emerald-800'
                          : declined
                            ? 'bg-red-100 text-red-800'
                            : 'bg-amber-100 text-amber-800'
                      }`}>
                        {patient.status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => approvePatient(patient)}
                        disabled={approved || declined || processingId !== null}
                        className="rounded-md bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                      >
                        {processingId === patient.id
                          ? 'Saving...'
                          : approved
                            ? 'Approved'
                            : declined
                              ? 'Declined'
                              : 'Approve'}
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

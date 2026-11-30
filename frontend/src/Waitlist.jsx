
import { useState } from 'react'
import { Link } from 'react-router-dom'

const initialPatients = [
  {
    id: 1,
    name: 'Sarah Johnson',
    visitType: 'General Checkup',
    preferredTime: 'Morning',
    status: 'Waiting',
  },
  {
    id: 2,
    name: 'Michael Brown',
    visitType: 'Dental Checkup',
    preferredTime: 'Afternoon',
    status: 'Waiting',
  },
  {
    id: 3,
    name: 'Emily Davis',
    visitType: 'Follow-up',
    preferredTime: 'Anytime',
    status: 'Waiting',
  },
]

export default function Waitlist() {
  const [patients, setPatients] = useState(initialPatients)

  function approvePatient(id) {
    setPatients((previous) =>
      previous.map((patient) =>
        patient.id === id
          ? { ...patient, status: 'Approved' }
          : patient
      )
    )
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

      <div className="mt-5 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-500">
            <tr>
              <th className="px-4 py-3">Patient</th>
              <th className="px-4 py-3">Visit Type</th>
              <th className="px-4 py-3">Preferred Time</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>

          <tbody className="divide-y divide-slate-100">
            {patients.map((patient) => (
              <tr key={patient.id} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-medium">
                  {patient.name}
                </td>
                <td className="px-4 py-3">{patient.visitType}</td>
                <td className="px-4 py-3">{patient.preferredTime}</td>
                <td className="px-4 py-3">
                  <span className={`rounded-full px-3 py-1 text-xs ${
                    patient.status === 'Approved'
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-amber-100 text-amber-800'
                  }`}>
                    {patient.status}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => approvePatient(patient.id)}
                    disabled={patient.status === 'Approved'}
                    className="rounded-md bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                  >
                    {patient.status === 'Approved' ? 'Approved' : 'Approve'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="mt-3 text-xs text-amber-700">
        Demo only: approval changes are stored in the page state, not saved to the backend.
      </p>
    </section>
  )
}

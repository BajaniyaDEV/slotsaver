
import { Link, useParams } from 'react-router-dom'

export default function AppointmentDetail() {
  const { id } = useParams()

  // Sample data for frontend development
  const appointment = {
    patient: 'John Smith',
    date: 'December 1, 2026',
    time: '10:30 AM',
    language: 'English',
    visitType: 'General Checkup',
    provider: 'Dr. Wilson',
    risk: 'Medium',
    status: 'Pending Approval',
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

        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Patient</p>
            <p className="mt-1 font-semibold">{appointment.patient}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Appointment Date</p>
            <p className="mt-1 font-semibold">{appointment.date}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Time</p>
            <p className="mt-1 font-semibold">{appointment.time}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Preferred Language</p>
            <p className="mt-1 font-semibold">{appointment.language}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Visit Type</p>
            <p className="mt-1 font-semibold">{appointment.visitType}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Provider</p>
            <p className="mt-1 font-semibold">{appointment.provider}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">No-show Risk</p>
            <p className="mt-1 font-semibold">{appointment.risk}</p>
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <p className="text-sm text-slate-500">Approval Status</p>
            <p className="mt-1 font-semibold">{appointment.status}</p>
          </div>
        </div>

        <p className="mt-5 text-xs text-amber-700">
          Demo data only. Actual appointment information will be
          connected when the backend is available.
        </p>
      </div>
    </section>
  )
}

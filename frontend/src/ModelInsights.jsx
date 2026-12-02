
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getAppointments } from './api'

const metrics = [
  {
    title: 'Model Accuracy',
    value: 'Not available',
    description: 'Requires verified model evaluation',
  },
  {
    title: 'Precision',
    value: 'Not available',
    description: 'Requires verified model evaluation',
  },
  {
    title: 'Recall',
    value: 'Not available',
    description: 'Requires verified model evaluation',
  },
  {
    title: 'F1 Score',
    value: 'Not available',
    description: 'Requires verified model evaluation',
  },
]

export default function ModelInsights() {
  const [appointments, setAppointments] = useState([])
  const [appointmentDate, setAppointmentDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function loadInsights() {
      try {
        setLoading(true)
        setError('')

        const data = await getAppointments()

        setAppointments(data.appointments || [])
        setAppointmentDate(data.date || '')
      } catch (err) {
        setError(err.message || 'Unable to load model insights.')
      } finally {
        setLoading(false)
      }
    }

    loadInsights()
  }, [])

  const scoredAppointments = appointments.filter(
    (appointment) => appointment.risk_band
  )

  const riskDistribution = [
    {
      label: 'High Risk',
      count: scoredAppointments.filter(
        (a) => a.risk_band.toLowerCase() === 'high'
      ).length,
      color: 'bg-red-500',
    },
    {
      label: 'Medium Risk',
      count: scoredAppointments.filter(
        (a) => a.risk_band.toLowerCase() === 'medium'
      ).length,
      color: 'bg-amber-500',
    },
    {
      label: 'Low Risk',
      count: scoredAppointments.filter(
        (a) => a.risk_band.toLowerCase() === 'low'
      ).length,
      color: 'bg-emerald-500',
    },
  ]

  const totalScored = scoredAppointments.length

  return (
    <section>
      <Link to="/" className="text-sm text-blue-600 hover:underline">
        ← Back to Dashboard
      </Link>

      <div className="mt-5">
        <h2 className="text-xl font-semibold">Model Insights</h2>
        <p className="mt-1 text-sm text-slate-500">
          Overview of no-show prediction model performance.
        </p>
      </div>

      {loading && (
        <p className="mt-5 text-sm text-slate-500">
          Loading model insights...
        </p>
      )}

      {error && (
        <p className="mt-5 rounded-md bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {!loading && !error && (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {metrics.map((metric) => (
              <div
                key={metric.title}
                className="rounded-lg border border-slate-200 bg-white p-5"
              >
                <p className="text-sm text-slate-500">{metric.title}</p>
                <p className="mt-2 text-xl font-bold text-slate-800">
                  {metric.value}
                </p>
                <p className="mt-2 text-xs text-slate-400">
                  {metric.description}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-6 rounded-lg border border-slate-200 bg-white p-6">
            <h3 className="text-lg font-semibold">Risk Distribution</h3>

            <p className="mt-1 text-sm text-slate-500">
              Based on backend appointment predictions for {appointmentDate}.
            </p>

            <p className="mt-2 text-xs text-slate-500">
              {totalScored} scored appointments out of {appointments.length} total appointments.
            </p>

            {totalScored > 0 ? (
              <div className="mt-5 space-y-5">
                {riskDistribution.map((risk) => {
                  const percentage = Math.round(
                    (risk.count / totalScored) * 100
                  )

                  return (
                    <div key={risk.label}>
                      <div className="mb-2 flex justify-between text-sm">
                        <span className="font-medium">{risk.label}</span>
                        <span className="text-slate-500">
                          {risk.count} ({percentage}%)
                        </span>
                      </div>

                      <div className="h-3 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${risk.color}`}
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <p className="mt-5 text-sm text-slate-500">
                No scored appointments are available for this date.
              </p>
            )}

            <p className="mt-4 text-xs text-amber-700">
              Risk distribution reflects available backend prediction records.
              Seeded demo predictions are not verified real-world model results.
            </p>
          </div>

          <div className="mt-6 rounded-lg border border-slate-200 bg-white p-6">
            <h3 className="text-lg font-semibold">Model Information</h3>

            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <p className="text-sm text-slate-500">Model Type</p>
                <p className="mt-1 font-medium">
                  No-show Prediction Model
                </p>
              </div>

              <div>
                <p className="text-sm text-slate-500">Model Status</p>
                <p className="mt-1 font-medium">
                  Awaiting verified model evaluation
                </p>
              </div>
            </div>

            <p className="mt-5 text-xs text-slate-500">
              Accuracy, precision, recall, and F1 score will be displayed
              when verified evaluation results become available.
            </p>
          </div>
        </>
      )}
    </section>
  )
}

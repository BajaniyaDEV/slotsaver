
import { Link } from 'react-router-dom'

const metrics = [
  { title: 'Model Accuracy', value: '87%', description: 'Overall prediction accuracy' },
  { title: 'Precision', value: '82%', description: 'Correct positive predictions' },
  { title: 'Recall', value: '79%', description: 'Actual positive cases identified' },
  { title: 'F1 Score', value: '80%', description: 'Balance between precision and recall' },
]

const riskDistribution = [
  { label: 'High Risk', count: 18, color: 'bg-red-500', width: '18%' },
  { label: 'Medium Risk', count: 32, color: 'bg-amber-500', width: '32%' },
  { label: 'Low Risk', count: 50, color: 'bg-emerald-500', width: '50%' },
]

export default function ModelInsights() {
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

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {metrics.map((metric) => (
          <div
            key={metric.title}
            className="rounded-lg border border-slate-200 bg-white p-5"
          >
            <p className="text-sm text-slate-500">{metric.title}</p>
            <p className="mt-2 text-3xl font-bold text-slate-800">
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
          Example distribution of appointment risk levels.
        </p>

        <div className="mt-5 space-y-5">
          {riskDistribution.map((risk) => (
            <div key={risk.label}>
              <div className="mb-2 flex justify-between text-sm">
                <span className="font-medium">{risk.label}</span>
                <span className="text-slate-500">{risk.count}%</span>
              </div>

              <div className="h-3 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full rounded-full ${risk.color}`}
                  style={{ width: risk.width }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="mt-6 rounded-lg border border-slate-200 bg-white p-6">
        <h3 className="text-lg font-semibold">Model Information</h3>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <p className="text-sm text-slate-500">Model Type</p>
            <p className="mt-1 font-medium">No-show Prediction Model</p>
          </div>

          <div>
            <p className="text-sm text-slate-500">Model Status</p>
            <p className="mt-1 font-medium">Demo - Awaiting ML Integration</p>
          </div>
        </div>

        <p className="mt-5 text-xs text-amber-700">
          All metrics and distributions are sample values for frontend
          demonstration. Replace them with actual trained model results
          before presenting them as real performance.
        </p>
      </div>
    </section>
  )
}

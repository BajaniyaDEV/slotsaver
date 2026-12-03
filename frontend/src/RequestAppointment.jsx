import { useState } from 'react'
import { requestAppointment } from './api'
import { PREFERRED_TIMES, VISIT_TYPES } from './patientOptions'

const inputClass =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none disabled:bg-slate-100'

export default function RequestAppointment({ user }) {
  const [visitType, setVisitType] = useState(VISIT_TYPES[0])
  const [preferredTime, setPreferredTime] = useState('Anytime')
  const [note, setNote] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    try {
      setSubmitting(true)
      setError('')
      setSuccess('')
      await requestAppointment(user.patientId, {
        visit_type: visitType,
        preferred_time: preferredTime,
        note: note.trim(),
      })
      setSuccess('Request sent. The clinic will contact you to confirm a time.')
      setNote('')
    } catch (err) {
      // 409 means a matching request is already waiting; the API message says so.
      setError(err.message || 'Sending the request failed. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="max-w-lg">
      <h2 className="text-xl font-semibold">Request an appointment</h2>
      <p className="mt-1 text-sm text-slate-500">
        Tell us what you need. Your request goes on the clinic's waitlist and staff will call you with a time.
      </p>

      <form
        onSubmit={handleSubmit}
        className="mt-5 rounded-lg border border-slate-200 bg-white p-6"
      >
        <label htmlFor="req-visit" className="block text-sm font-medium">
          Visit type
        </label>
        <select
          id="req-visit"
          value={visitType}
          disabled={submitting}
          onChange={(event) => setVisitType(event.target.value)}
          className={inputClass}
        >
          {VISIT_TYPES.map((type) => (
            <option key={type} value={type}>{type}</option>
          ))}
        </select>

        <label htmlFor="req-time" className="mt-4 block text-sm font-medium">
          Preferred time
        </label>
        <select
          id="req-time"
          value={preferredTime}
          disabled={submitting}
          onChange={(event) => setPreferredTime(event.target.value)}
          className={inputClass}
        >
          {PREFERRED_TIMES.map((time) => (
            <option key={time} value={time}>{time}</option>
          ))}
        </select>

        <label htmlFor="req-note" className="mt-4 block text-sm font-medium">
          Note (optional)
        </label>
        <textarea
          id="req-note"
          rows={3}
          value={note}
          maxLength={255}
          disabled={submitting}
          onChange={(event) => setNote(event.target.value)}
          placeholder="e.g. Tuesdays are best for me"
          className={inputClass}
        />
        <p className="mt-1 text-right text-xs text-slate-400">{note.length}/255</p>

        {error && (
          <p className="mt-3 rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
            {error}
          </p>
        )}

        {success && (
          <p className="mt-3 rounded-md bg-emerald-50 p-3 text-sm text-emerald-700">{success}</p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="mt-4 rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {submitting ? 'Sending...' : 'Send request'}
        </button>
      </form>
    </section>
  )
}

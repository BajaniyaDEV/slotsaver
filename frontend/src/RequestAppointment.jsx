import { useState } from 'react'
import { requestAppointment } from './api'
import { VISIT_TYPES, inputClass } from './patientOptions'
import { ConcernFields, Label, WhoToSee } from './formParts'

const EMPTY = {
  provider_preference: 'any',
  preferred_provider: '',
  visit_type: VISIT_TYPES[0],
  preferred_time: 'Anytime',
  concern: '',
  concern_duration: '',
  note: '',
}

export default function RequestAppointment({ user }) {
  const [form, setForm] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  function update(field, value) {
    setForm((previous) => ({ ...previous, [field]: value }))
    if (errors[field]) setErrors((previous) => ({ ...previous, [field]: undefined }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = {}
    if (form.provider_preference === 'only_my_doctor' && !form.preferred_provider) {
      found.preferred_provider = 'Please choose your family doctor.'
    }
    setErrors(found)
    setError('')
    setSuccess('')
    if (Object.keys(found).length > 0) return

    try {
      setSubmitting(true)
      await requestAppointment(user.patientId, {
        visit_type: form.visit_type,
        preferred_time: form.preferred_time,
        provider_preference: form.provider_preference,
        preferred_provider:
          form.provider_preference === 'only_my_doctor' ? form.preferred_provider : null,
        concern: form.concern.trim() || null,
        concern_duration: form.concern_duration || null,
        note: form.note.trim(),
      })
      setSuccess('Request sent. The clinic will contact you to confirm a time.')
      setForm(EMPTY)
    } catch (err) {
      // 409 means a matching request is already waiting; the API message says so.
      setError(err.message || 'Sending the request failed. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="max-w-2xl">
      <h2 className="text-xl font-semibold">Request an appointment</h2>
      <p className="mt-1 text-sm text-slate-500">
        Tell us what you need. Your request goes on the clinic's waitlist and staff will call you with a time.
      </p>
      <p className="mt-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
        Medical emergency? Call 911. For health advice, call Health811 (811).
      </p>

      <form
        onSubmit={handleSubmit}
        noValidate
        className="mt-5 rounded-lg border border-slate-200 bg-white p-6"
      >
        <h3 className="font-semibold">Who do you want to see?</h3>
        <WhoToSee
          idPrefix="req"
          value={form.provider_preference}
          provider={form.preferred_provider}
          onChange={(value) => update('provider_preference', value)}
          onProviderChange={(value) => update('preferred_provider', value)}
          errors={errors}
          disabled={submitting}
        />

        <h3 className="mt-6 font-semibold">Your health concern</h3>
        <ConcernFields idPrefix="req" values={form} onChange={update} errors={errors} disabled={submitting} />

        <Label htmlFor="req-note">Anything else for the clinic? (optional)</Label>
        <textarea
          id="req-note"
          rows={2}
          value={form.note}
          maxLength={255}
          disabled={submitting}
          onChange={(event) => update('note', event.target.value)}
          placeholder="e.g. Tuesdays are best for me"
          className={inputClass}
        />
        <p className="mt-1 text-right text-xs text-slate-400">{form.note.length}/255</p>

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

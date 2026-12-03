import { useState } from 'react'
import { setUser } from './user'
import { patientSignIn, registerPatient } from './api'
import { LANGUAGES, PREFERRED_TIMES, VISIT_TYPES } from './patientOptions'

const inputClass =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none disabled:bg-slate-100'

function choiceClass(active) {
  return `flex-1 rounded-md px-3 py-2 text-sm font-medium ${
    active ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'
  }`
}

function ErrorText({ children }) {
  if (!children) return null
  return <p className="mt-1 text-xs text-red-600">{children}</p>
}

function Banner({ children }) {
  if (!children) return null
  return <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">{children}</p>
}

function SectionHeading({ children }) {
  return (
    <h2 className="mt-6 border-b border-slate-200 pb-1 text-sm font-semibold text-slate-700">
      {children}
    </h2>
  )
}

function Label({ htmlFor, children, required }) {
  return (
    <label htmlFor={htmlFor} className="mt-4 block text-sm font-medium">
      {children}
      {required && <span className="text-red-600"> *</span>}
    </label>
  )
}

function todayIso() {
  const t = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${t.getFullYear()}-${pad(t.getMonth() + 1)}-${pad(t.getDate())}`
}

function ageFrom(dobIso) {
  const [y, m, d] = dobIso.split('-').map(Number)
  const t = new Date()
  const beforeBirthday = t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)
  return t.getFullYear() - y - (beforeBirthday ? 1 : 0)
}

// ---------------- Staff ----------------

function StaffSignIn({ onSignIn }) {
  const [name, setName] = useState('')
  const [role, setRole] = useState('front_desk')
  const [error, setError] = useState('')

  function handleSubmit(event) {
    event.preventDefault()
    const trimmed = name.trim()

    if (!trimmed) {
      setError('Please enter your name.')
      return
    }
    if (trimmed.length < 2 || trimmed.length > 40) {
      setError('Name must be between 2 and 40 characters.')
      return
    }

    setError('')
    onSignIn(setUser({ name: trimmed, role }))
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <Label htmlFor="signin-name">Your name</Label>
      <input
        id="signin-name"
        type="text"
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
        minLength={2}
        maxLength={40}
        autoFocus
        className={inputClass}
      />

      <Label htmlFor="signin-role">Role</Label>
      <select
        id="signin-role"
        value={role}
        onChange={(event) => setRole(event.target.value)}
        className={inputClass}
      >
        <option value="front_desk">Front desk</option>
        <option value="clinic_lead">Clinic lead</option>
      </select>

      <Banner>{error}</Banner>

      <button
        type="submit"
        className="mt-5 w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700"
      >
        Sign in
      </button>

      <p className="mt-4 text-xs text-slate-500">
        Demo sign-in for the capstone. No password; real deployment would use the clinic's login.
      </p>
    </form>
  )
}

// ---------------- Patient: register ----------------

const EMPTY_FORM = {
  full_name: '',
  date_of_birth: '',
  sex: '',
  phone: '',
  email: '',
  preferred_language: 'English',
  needs_interpreter: false,
  sms_consent: false,
  accessibility_needs: '',
  visit_type: VISIT_TYPES[0],
  preferred_time: 'Anytime',
}

function validateRegistration(form) {
  const errors = {}
  const name = form.full_name.trim()
  if (!name) errors.full_name = 'Please enter your full name.'
  else if (name.length < 2 || name.length > 80) errors.full_name = 'Name must be 2 to 80 characters.'

  if (!form.date_of_birth) errors.date_of_birth = 'Please enter your date of birth.'
  else if (form.date_of_birth >= todayIso()) errors.date_of_birth = 'Date of birth must be in the past.'
  else if (ageFrom(form.date_of_birth) > 120) errors.date_of_birth = 'Please check the year: age must be 120 or less.'

  if (!form.sex) errors.sex = 'Please choose the sex shown on your health card.'

  const phone = form.phone.trim()
  if (!phone) errors.phone = 'Please enter a phone number.'
  else if (!/^[0-9 +\-()]{7,20}$/.test(phone))
    errors.phone = 'Use 7 to 20 characters: digits, spaces, +, -, ( or ).'

  const email = form.email.trim()
  if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) errors.email = 'Please enter a valid email address.'

  if (form.accessibility_needs.length > 255) errors.accessibility_needs = 'Please keep this under 255 characters.'
  return errors
}

function PatientRegister({ onSignIn }) {
  const [form, setForm] = useState(EMPTY_FORM)
  const [errors, setErrors] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [apiError, setApiError] = useState('')
  const [registered, setRegistered] = useState(null)

  function update(field, value) {
    setForm((previous) => ({ ...previous, [field]: value }))
    if (errors[field]) setErrors((previous) => ({ ...previous, [field]: undefined }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = validateRegistration(form)
    setErrors(found)
    setApiError('')
    if (Object.keys(found).length > 0) return

    try {
      setSubmitting(true)
      const result = await registerPatient({
        ...form,
        full_name: form.full_name.trim(),
        phone: form.phone.trim(),
        email: form.email.trim() || null,
        accessibility_needs: form.accessibility_needs.trim() || null,
      })
      const user = setUser({
        name: result.full_name,
        role: 'patient',
        patientId: result.patient_id,
      })
      setRegistered({ ...result, user })
    } catch (err) {
      setApiError(err.message || 'Registration failed. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  if (registered) {
    return (
      <div className="mt-5">
        <p className="rounded-md bg-emerald-50 p-4 text-sm text-emerald-800">
          Welcome {registered.full_name}! Your patient ID is{' '}
          <span className="font-semibold">{registered.patient_id}</span>. Keep it to sign in.
        </p>
        <p className="mt-3 text-sm text-slate-600">
          Your first appointment request is on the waitlist. The clinic will contact you to confirm a time.
        </p>
        <button
          type="button"
          onClick={() => onSignIn(registered.user)}
          className="mt-5 w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          Continue to my appointments
        </button>
      </div>
    )
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <p className="mt-4 rounded-md bg-amber-50 p-3 text-xs text-amber-800">
        Demo only: please use made-up details, not real personal information.
      </p>

      <SectionHeading>About you</SectionHeading>

      <Label htmlFor="reg-name" required>Full name</Label>
      <input
        id="reg-name"
        type="text"
        value={form.full_name}
        maxLength={80}
        disabled={submitting}
        onChange={(event) => update('full_name', event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.full_name}</ErrorText>

      <Label htmlFor="reg-dob" required>Date of birth</Label>
      <input
        id="reg-dob"
        type="date"
        value={form.date_of_birth}
        max={todayIso()}
        disabled={submitting}
        onChange={(event) => update('date_of_birth', event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.date_of_birth}</ErrorText>

      <Label htmlFor="reg-sex" required>Sex on health card</Label>
      <select
        id="reg-sex"
        value={form.sex}
        disabled={submitting}
        onChange={(event) => update('sex', event.target.value)}
        className={inputClass}
      >
        <option value="" disabled>Choose...</option>
        <option value="F">Female (F)</option>
        <option value="M">Male (M)</option>
        <option value="X">X</option>
      </select>
      <ErrorText>{errors.sex}</ErrorText>

      <SectionHeading>Contact and access</SectionHeading>

      <Label htmlFor="reg-phone" required>Phone</Label>
      <input
        id="reg-phone"
        type="tel"
        value={form.phone}
        maxLength={20}
        placeholder="555-0100"
        disabled={submitting}
        onChange={(event) => update('phone', event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.phone}</ErrorText>

      <Label htmlFor="reg-email">Email</Label>
      <input
        id="reg-email"
        type="email"
        value={form.email}
        maxLength={120}
        disabled={submitting}
        onChange={(event) => update('email', event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.email}</ErrorText>

      <Label htmlFor="reg-language" required>Preferred language</Label>
      <select
        id="reg-language"
        value={form.preferred_language}
        disabled={submitting}
        onChange={(event) => update('preferred_language', event.target.value)}
        className={inputClass}
      >
        {LANGUAGES.map((language) => (
          <option key={language} value={language}>{language}</option>
        ))}
      </select>

      <div className="mt-4 space-y-2 text-sm">
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={form.needs_interpreter}
            disabled={submitting}
            onChange={(event) => update('needs_interpreter', event.target.checked)}
          />
          I need an interpreter
        </label>
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={form.sms_consent}
            disabled={submitting}
            onChange={(event) => update('sms_consent', event.target.checked)}
          />
          The clinic may send me text message reminders
        </label>
      </div>

      <Label htmlFor="reg-access">Accessibility needs</Label>
      <input
        id="reg-access"
        type="text"
        value={form.accessibility_needs}
        maxLength={255}
        placeholder="e.g. Wheelchair access"
        disabled={submitting}
        onChange={(event) => update('accessibility_needs', event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.accessibility_needs}</ErrorText>

      <SectionHeading>Your first appointment request</SectionHeading>

      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <Label htmlFor="reg-visit" required>Visit type</Label>
          <select
            id="reg-visit"
            value={form.visit_type}
            disabled={submitting}
            onChange={(event) => update('visit_type', event.target.value)}
            className={inputClass}
          >
            {VISIT_TYPES.map((type) => (
              <option key={type} value={type}>{type}</option>
            ))}
          </select>
        </div>
        <div>
          <Label htmlFor="reg-time" required>Preferred time</Label>
          <select
            id="reg-time"
            value={form.preferred_time}
            disabled={submitting}
            onChange={(event) => update('preferred_time', event.target.value)}
            className={inputClass}
          >
            {PREFERRED_TIMES.map((time) => (
              <option key={time} value={time}>{time}</option>
            ))}
          </select>
        </div>
      </div>

      <Banner>{apiError}</Banner>

      <button
        type="submit"
        disabled={submitting}
        className="mt-5 w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
      >
        {submitting ? 'Registering...' : 'Register'}
      </button>

      <p className="mt-3 text-xs text-slate-500">
        <span className="text-red-600">*</span> Required
      </p>
    </form>
  )
}

// ---------------- Patient: sign in with ID ----------------

function PatientIdSignIn({ onSignIn }) {
  const [patientId, setPatientId] = useState('')
  const [dob, setDob] = useState('')
  const [errors, setErrors] = useState({})
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmed = patientId.trim()
    const found = {}

    if (!trimmed) found.patientId = 'Please enter your patient ID.'
    else if (!/^\d+$/.test(trimmed) || Number(trimmed) < 1) found.patientId = 'Your patient ID is a number.'
    if (!dob) found.dob = 'Please enter your date of birth.'

    setErrors(found)
    setError('')
    if (Object.keys(found).length > 0) return

    try {
      setLoading(true)
      const patient = await patientSignIn({ patient_id: Number(trimmed), date_of_birth: dob })
      onSignIn(setUser({ name: patient.full_name, role: 'patient', patientId: patient.id }))
    } catch (err) {
      setError(err.message || 'Sign-in failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <Label htmlFor="patient-id" required>Patient ID</Label>
      <input
        id="patient-id"
        type="text"
        inputMode="numeric"
        value={patientId}
        disabled={loading}
        onChange={(event) => setPatientId(event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.patientId}</ErrorText>

      <Label htmlFor="patient-dob" required>Date of birth</Label>
      <input
        id="patient-dob"
        type="date"
        value={dob}
        max={todayIso()}
        disabled={loading}
        onChange={(event) => setDob(event.target.value)}
        className={inputClass}
      />
      <ErrorText>{errors.dob}</ErrorText>

      <Banner>{error}</Banner>

      <button
        type="submit"
        disabled={loading}
        className="mt-5 w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
      >
        {loading ? 'Signing in...' : 'Sign in'}
      </button>

      <p className="mt-4 text-xs text-slate-500">
        Demo sign-in for the capstone: patient ID and date of birth, no password. A real patient
        portal would need a proper login.
      </p>
    </form>
  )
}

// ---------------- Page ----------------

export default function SignIn({ onSignIn }) {
  const [who, setWho] = useState('staff')
  const [patientTab, setPatientTab] = useState('register')

  return (
    <div className="flex min-h-screen items-center justify-center px-6 py-10 text-slate-800">
      <div className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-xl font-semibold">Sign in to SlotSaver</h1>
        <p className="mt-0.5 text-sm font-medium text-slate-700">LazLearner Community Clinic</p>
        <p className="mt-1 text-sm text-slate-500">
          No-show prediction and waitlist filling
        </p>

        <div className="mt-5 flex gap-1 rounded-lg bg-slate-50 p-1" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={who === 'staff'}
            onClick={() => setWho('staff')}
            className={choiceClass(who === 'staff')}
          >
            Staff
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={who === 'patient'}
            onClick={() => setWho('patient')}
            className={choiceClass(who === 'patient')}
          >
            I'm a patient
          </button>
        </div>

        {who === 'staff' && <StaffSignIn onSignIn={onSignIn} />}

        {who === 'patient' && (
          <>
            <div className="mt-4 flex gap-4 border-b border-slate-200 text-sm" role="tablist">
              {[
                ['register', 'Register'],
                ['existing', 'I have a patient ID'],
              ].map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={patientTab === key}
                  onClick={() => setPatientTab(key)}
                  className={`-mb-px border-b-2 pb-2 ${
                    patientTab === key
                      ? 'border-blue-600 font-medium text-blue-600'
                      : 'border-transparent text-slate-500 hover:text-slate-700'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {patientTab === 'register' ? (
              <PatientRegister onSignIn={onSignIn} />
            ) : (
              <PatientIdSignIn onSignIn={onSignIn} />
            )}
          </>
        )}
      </div>
    </div>
  )
}

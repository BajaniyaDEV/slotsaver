import { useState } from 'react'
import { setUser } from './user'
import { patientSignIn } from './api'
import { inputClass, todayIso } from './patientOptions'
import { Banner, ErrorText, Label } from './formParts'
import PatientRegister from './PatientRegister'

function choiceClass(active) {
  return `flex-1 rounded-md px-3 py-2 text-sm font-medium ${
    active ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'
  }`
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
  const registering = who === 'patient' && patientTab === 'register'

  return (
    <div className="flex min-h-screen items-center justify-center px-6 py-10 text-slate-800">
      <div
        className={`w-full rounded-lg border border-slate-200 p-6 shadow-sm ${
          registering ? 'max-w-3xl bg-slate-50' : 'max-w-md bg-white'
        }`}
      >
        <h1 className="text-xl font-semibold">Sign in to SlotSaver</h1>
        <p className="mt-0.5 text-sm font-medium text-slate-700">LazLearner Community Clinic</p>
        <p className="mt-1 text-sm text-slate-500">
          No-show prediction and waitlist filling
        </p>

        <div className="mt-5 flex gap-1 rounded-lg bg-slate-100 p-1" role="tablist">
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

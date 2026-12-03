import { useState } from 'react'
import { setUser } from './user'
import { registerPatient } from './api'
import { CONCERN_MAX, LANGUAGES, VISIT_TYPES, ageFrom, inputClass, todayIso } from './patientOptions'
import {
  Banner,
  Checkbox,
  ConcernFields,
  ErrorText,
  FormSection,
  Label,
  WhoToSee,
} from './formParts'

const EMPTY_FORM = {
  // 1 About you
  first_name: '',
  last_name: '',
  date_of_birth: '',
  sex: '',
  phone: '',
  email: '',
  street: '',
  city: '',
  postal_code: '',
  preferred_language: 'English',
  needs_interpreter: false,
  emergency_contact_name: '',
  emergency_contact_phone: '',
  accessibility_needs: '',
  // 2 Ontario health card
  no_health_card: false,
  health_card_number: '',
  health_card_version: '',
  health_card_expiry: '',
  // 3 Who do you want to see?
  provider_preference: '',
  preferred_provider: '',
  // 4 Your health concern
  visit_type: VISIT_TYPES[0],
  preferred_time: 'Anytime',
  concern: '',
  concern_duration: '',
  // 5 Consent
  sms_consent: false,
  consent_cancellation: false,
  consent_privacy: false,
}

const PHONE_RE = /^[0-9 +\-()]{7,20}$/
const POSTAL_RE = /^[A-Za-z]\d[A-Za-z][ -]?\d[A-Za-z]\d$/
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

function validate(form) {
  const errors = {}
  const required = (field, message) => {
    if (!String(form[field]).trim()) errors[field] = message
  }

  for (const field of ['first_name', 'last_name']) {
    const v = form[field].trim()
    if (!v) errors[field] = 'Required.'
    else if (v.length > 40) errors[field] = 'Please use 40 characters or fewer.'
  }

  if (!form.date_of_birth) errors.date_of_birth = 'Please enter your date of birth.'
  else if (form.date_of_birth >= todayIso()) errors.date_of_birth = 'Date of birth must be in the past.'
  else if (ageFrom(form.date_of_birth) > 120) errors.date_of_birth = 'Please check the year: age must be 120 or less.'

  if (!form.sex) errors.sex = 'Please choose the sex shown on your health card.'

  if (!form.phone.trim()) errors.phone = 'Please enter a phone number.'
  else if (!PHONE_RE.test(form.phone.trim())) errors.phone = 'Use 7 to 20 characters: digits, spaces, +, -, ( or ).'

  if (form.email.trim() && !EMAIL_RE.test(form.email.trim())) errors.email = 'Please enter a valid email address.'

  required('street', 'Please enter your street address.')
  required('city', 'Please enter your city.')
  if (!form.postal_code.trim()) errors.postal_code = 'Please enter your postal code.'
  else if (!POSTAL_RE.test(form.postal_code.trim())) errors.postal_code = 'Use the format A1A 1A1.'

  required('emergency_contact_name', 'Please enter an emergency contact.')
  if (!form.emergency_contact_phone.trim()) errors.emergency_contact_phone = 'Please enter their phone number.'
  else if (!PHONE_RE.test(form.emergency_contact_phone.trim()))
    errors.emergency_contact_phone = 'Use 7 to 20 characters: digits, spaces, +, -, ( or ).'

  if (!form.no_health_card) {
    const digits = form.health_card_number.replace(/[ -]/g, '')
    if (!/^\d{10}$/.test(digits)) errors.health_card_number = 'Your health card number has exactly 10 digits.'
    if (!/^[A-Za-z]{0,2}$/.test(form.health_card_version.trim()))
      errors.health_card_version = 'The version code is 0 to 2 letters.'
    if (!form.health_card_expiry) errors.health_card_expiry = 'Please enter the expiry date.'
    else if (form.health_card_expiry < todayIso()) errors.health_card_expiry = 'This health card has expired.'
  }

  if (!form.provider_preference) errors.provider_preference = 'Please choose who you want to see.'
  else if (form.provider_preference === 'only_my_doctor' && !form.preferred_provider)
    errors.preferred_provider = 'Please choose your family doctor.'

  if (form.concern.length > CONCERN_MAX) errors.concern = `Please keep this under ${CONCERN_MAX} characters.`
  if (form.accessibility_needs.length > 255) errors.accessibility_needs = 'Please keep this under 255 characters.'

  if (!form.consent_privacy) errors.consent_privacy = 'Please accept the privacy notice.'
  return errors
}

function toPayload(form) {
  const hasCard = !form.no_health_card
  const trimOrNull = (v) => v.trim() || null
  return {
    first_name: form.first_name.trim(),
    last_name: form.last_name.trim(),
    date_of_birth: form.date_of_birth,
    sex: form.sex,
    phone: form.phone.trim(),
    email: trimOrNull(form.email),
    street: form.street.trim(),
    city: form.city.trim(),
    postal_code: form.postal_code.trim(),
    preferred_language: form.preferred_language,
    needs_interpreter: form.needs_interpreter,
    emergency_contact_name: form.emergency_contact_name.trim(),
    emergency_contact_phone: form.emergency_contact_phone.trim(),
    accessibility_needs: trimOrNull(form.accessibility_needs),
    has_ontario_health_card: hasCard,
    health_card_number: hasCard ? form.health_card_number.replace(/[ -]/g, '') : null,
    health_card_version: hasCard ? trimOrNull(form.health_card_version) : null,
    health_card_expiry: hasCard ? form.health_card_expiry : null,
    provider_preference: form.provider_preference,
    preferred_provider: form.provider_preference === 'only_my_doctor' ? form.preferred_provider : null,
    visit_type: form.visit_type,
    preferred_time: form.preferred_time,
    concern: trimOrNull(form.concern),
    concern_duration: form.concern_duration || null,
    sms_consent: form.sms_consent,
    consent_cancellation: form.consent_cancellation,
    consent_privacy: form.consent_privacy,
  }
}

export default function PatientRegister({ onSignIn }) {
  const [form, setForm] = useState(EMPTY_FORM)
  const [errors, setErrors] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [apiError, setApiError] = useState('')
  const [registered, setRegistered] = useState(null)

  function update(field, value) {
    setForm((previous) => ({ ...previous, [field]: value }))
    if (errors[field]) setErrors((previous) => ({ ...previous, [field]: undefined }))
  }

  // Text input with label and error, laid out in the two-column grid.
  function field(name, label, { required = false, type = 'text', wide = false, ...props } = {}) {
    const id = `reg-${name}`
    return (
      <div className={wide ? 'sm:col-span-2' : ''}>
        <Label htmlFor={id} required={required}>{label}</Label>
        <input
          id={id}
          type={type}
          value={form[name]}
          disabled={submitting}
          onChange={(event) => update(name, event.target.value)}
          className={inputClass}
          {...props}
        />
        <ErrorText>{errors[name]}</ErrorText>
      </div>
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = validate(form)
    setErrors(found)
    setApiError('')
    if (Object.keys(found).length > 0) {
      setApiError('Please fix the highlighted fields.')
      return
    }

    try {
      setSubmitting(true)
      const result = await registerPatient(toPayload(form))
      const user = setUser({ name: result.full_name, role: 'patient', patientId: result.patient_id })
      setForm(EMPTY_FORM) // don't keep the health card number in memory
      setRegistered({ ...result, user })
    } catch (err) {
      setApiError(err.message || 'Registration failed. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  if (registered) {
    return (
      <div className="mt-5 rounded-lg border border-slate-200 bg-white p-5">
        <p className="rounded-md bg-emerald-50 p-4 text-sm text-emerald-800">
          Welcome {registered.full_name}! Your patient ID is{' '}
          <span className="font-semibold">{registered.patient_id}</span>. Keep it to sign in.
        </p>
        {registered.health_card_masked && (
          <p className="mt-3 text-sm text-slate-600">
            Health card on file: <span className="font-mono">{registered.health_card_masked}</span>
          </p>
        )}
        <p className="mt-3 text-sm text-slate-600">
          Your appointment request is on the waitlist. The clinic will contact you to confirm a time.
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
      <p className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-800">
        Medical emergency? Call 911. For health advice, call Health811 (811). This form is not for
        emergencies.
      </p>
      <p className="mt-2 rounded-md bg-slate-100 p-3 text-xs text-slate-600">
        Demo only: please use made-up details, never a real health card number.
      </p>

      <FormSection number={1} title="About you">
        <div className="grid gap-x-4 sm:grid-cols-2">
          {field('first_name', 'First name', { required: true, maxLength: 40, autoComplete: 'off' })}
          {field('last_name', 'Last name', { required: true, maxLength: 40, autoComplete: 'off' })}
          {field('date_of_birth', 'Date of birth', { required: true, type: 'date', max: todayIso() })}

          <div>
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
          </div>

          {field('phone', 'Phone', { required: true, type: 'tel', maxLength: 20, placeholder: '555-0100' })}
          {field('email', 'Email (optional)', { type: 'email', maxLength: 120 })}
          {field('street', 'Street address', { required: true, wide: true, maxLength: 120 })}
          {field('city', 'City', { required: true, maxLength: 60 })}
          {field('postal_code', 'Postal code', { required: true, maxLength: 7, placeholder: 'K1A 0B1' })}

          <div>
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
          </div>

          <div className="flex items-end pb-2">
            <Checkbox
              checked={form.needs_interpreter}
              disabled={submitting}
              onChange={(value) => update('needs_interpreter', value)}
            >
              I need an interpreter
            </Checkbox>
          </div>

          {field('emergency_contact_name', 'Emergency contact name', { required: true, maxLength: 80 })}
          {field('emergency_contact_phone', 'Emergency contact phone', {
            required: true,
            type: 'tel',
            maxLength: 20,
          })}
          {field('accessibility_needs', 'Accessibility needs (optional)', {
            wide: true,
            maxLength: 255,
            placeholder: 'e.g. Wheelchair access',
          })}
        </div>
      </FormSection>

      <FormSection number={2} title="Ontario health card">
        <p className="mt-1 text-xs text-slate-500">We keep only the last 3 digits.</p>

        {!form.no_health_card && (
          <div className="grid gap-x-4 sm:grid-cols-3">
            {field('health_card_number', 'Health card number', {
              required: true,
              inputMode: 'numeric',
              autoComplete: 'off',
              maxLength: 12,
              placeholder: '10 digits',
            })}
            {field('health_card_version', 'Version code', {
              autoComplete: 'off',
              maxLength: 2,
              placeholder: 'e.g. AB',
            })}
            {field('health_card_expiry', 'Expiry date', { required: true, type: 'date', min: todayIso() })}
          </div>
        )}

        <Checkbox
          checked={form.no_health_card}
          disabled={submitting}
          onChange={(value) => update('no_health_card', value)}
        >
          I don't have an Ontario health card. The clinic will call me.
        </Checkbox>
      </FormSection>

      <FormSection number={3} title="Who do you want to see?">
        <WhoToSee
          idPrefix="reg"
          value={form.provider_preference}
          provider={form.preferred_provider}
          onChange={(value) => update('provider_preference', value)}
          onProviderChange={(value) => update('preferred_provider', value)}
          errors={errors}
          disabled={submitting}
        />
      </FormSection>

      <FormSection number={4} title="Your health concern">
        <ConcernFields idPrefix="reg" values={form} onChange={update} errors={errors} disabled={submitting} />
      </FormSection>

      <FormSection number={5} title="Consent">
        <Checkbox
          checked={form.sms_consent}
          disabled={submitting}
          onChange={(value) => update('sms_consent', value)}
        >
          The clinic may send me text message reminders.
        </Checkbox>
        <Checkbox
          checked={form.consent_cancellation}
          disabled={submitting}
          onChange={(value) => update('consent_cancellation', value)}
        >
          I'll cancel at least 24 hours ahead when I can.
        </Checkbox>
        <Checkbox
          checked={form.consent_privacy}
          disabled={submitting}
          onChange={(value) => update('consent_privacy', value)}
        >
          I understand how the clinic uses and protects my health information.
          <span className="text-red-600"> *</span>
        </Checkbox>
        <ErrorText>{errors.consent_privacy}</ErrorText>
      </FormSection>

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

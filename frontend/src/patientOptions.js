// Choices patients can pick. Keep in step with backend/app/schemas.py.
export const VISIT_TYPES = [
  'Follow-up',
  'New patient',
  'Chronic care',
  'Vaccination',
  'Lab review',
  'Prenatal',
]

export const PREFERRED_TIMES = ['Morning', 'Afternoon', 'Anytime']

export const LANGUAGES = [
  'English',
  'French',
  'Punjabi',
  'Mandarin',
  'Arabic',
  'Spanish',
  'Tagalog',
]

export function formatDateTime(value) {
  if (!value) return 'Not available'
  return new Date(value).toLocaleString('en-CA', {
    weekday: 'short',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

// Seeded clinic providers. Keep in step with PROVIDERS in backend/app/schemas.py.
export const PROVIDERS = ['Dr. Rivera', 'Dr. Okoye', 'Dr. Lam', 'NP Morgan']

export const CONCERN_DURATIONS = [
  { value: '<1 week', label: 'Less than 1 week' },
  { value: '1-4 weeks', label: '1 to 4 weeks' },
  { value: '>1 month', label: 'More than 1 month' },
]

export const PROVIDER_PREFERENCES = [
  { value: 'only_my_doctor', label: 'Only my family doctor', hint: 'Shows a list of our doctors' },
  { value: 'any', label: 'Any available doctor', hint: 'Usually sooner' },
  { value: 'new_patient', label: "I'm new and don't have a family doctor yet", hint: '' },
]

export const CONCERN_MAX = 500

// "Only Dr. Lam" / "Any doctor" for staff lists.
export function providerPreferenceLabel(entry) {
  if (entry.provider_preference === 'only_my_doctor' && entry.preferred_provider) {
    return `Only ${entry.preferred_provider}`
  }
  if (entry.provider_preference === 'new_patient') return 'Any doctor (new patient)'
  return 'Any doctor'
}

export function concernDurationLabel(value) {
  return CONCERN_DURATIONS.find((d) => d.value === value)?.label ?? ''
}

// ---- Small form helpers shared by the patient forms ----

export const inputClass =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none disabled:bg-slate-100'

export function todayIso() {
  const t = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${t.getFullYear()}-${pad(t.getMonth() + 1)}-${pad(t.getDate())}`
}

export function ageFrom(dobIso) {
  const [y, m, d] = dobIso.split('-').map(Number)
  const t = new Date()
  const beforeBirthday = t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)
  return t.getFullYear() - y - (beforeBirthday ? 1 : 0)
}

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

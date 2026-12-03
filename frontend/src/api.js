
// All calls to the SlotSaver backend go through this file.
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function request(path, options = {}) {
  let res

  try {
    res = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...options.headers,
      },
    })
  } catch {
    throw new Error(`Cannot reach the API at ${API_URL}. Is the backend running?`)
  }

  const body = await res.json().catch(() => ({}))

  if (!res.ok) {
    const detail = Array.isArray(body.detail)
      ? body.detail.map((item) => item.msg || item).join('; ')
      : body.detail

    const error = new Error(detail || `Request failed (${res.status})`)
    error.status = res.status
    throw error
  }

  return body
}

export const getHealth = () => request('/health')

export function getAppointments({ date, minRisk } = {}) {
  const params = new URLSearchParams()

  if (date) params.set('date', date)

  if (minRisk !== undefined && minRisk !== '') {
    params.set('min_risk', minRisk)
  }

  const qs = params.toString()

  return request(`/appointments${qs ? `?${qs}` : ''}`)
}

export function getAppointment(id) {
  return request(`/appointments/${id}`)
}

export async function getWaitlist() {
  const data = await request('/waitlist')
  return data.entries
}

export function getWaitlistSuggestions(appointmentId) {
  const params = new URLSearchParams({ appointment_id: appointmentId })
  return request(`/waitlist/suggestions?${params}`)
}

// patient_id is only sent when a patient cancels their own appointment.
export function cancelAppointment(id, { actor, reason, patient_id } = {}) {
  return request(`/appointments/${id}/cancel`, {
    method: 'POST',
    body: JSON.stringify({
      actor,
      reason: reason || null,
      ...(patient_id ? { patient_id } : {}),
    }),
  })
}

export function bookFromWaitlist({ waitlist_entry_id, appointment_at, provider, actor }) {
  return request('/appointments', {
    method: 'POST',
    body: JSON.stringify({ waitlist_entry_id, appointment_at, provider, actor }),
  })
}

export function createAction(payload) {
  return request('/actions', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// Ask the SlotSaver AI assistant
export function askSlotSaver(question) {
  return request('/rag/query', {
    method: 'POST',
    body: JSON.stringify({
      question,
      top_k: 5,
    }),
  })
}

// ---- Patient self-service ----

export function registerPatient(payload) {
  return request('/patients', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// Returns the profile only when both the ID and date of birth match.
export function patientSignIn({ patient_id, date_of_birth }) {
  return request('/patients/sign-in', {
    method: 'POST',
    body: JSON.stringify({ patient_id, date_of_birth }),
  })
}

export async function getPatientAppointments(patientId) {
  const data = await request(`/patients/${patientId}/appointments`)
  return data.appointments
}

export function requestAppointment(patientId, { visit_type, preferred_time, note }) {
  return request(`/patients/${patientId}/appointment-requests`, {
    method: 'POST',
    body: JSON.stringify({ visit_type, preferred_time, note: note || null }),
  })
}

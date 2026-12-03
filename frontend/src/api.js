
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

    throw new Error(detail || `Request failed (${res.status})`)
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

export function cancelAppointment(id, { actor, reason } = {}) {
  return request(`/appointments/${id}/cancel`, {
    method: 'POST',
    body: JSON.stringify({ actor, reason: reason || null }),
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

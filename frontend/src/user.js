const STORAGE_KEY = 'slotsaver_user'

// Used when localStorage is unavailable (private mode, blocked storage, etc.)
let memoryUser = null

export const ROLE_LABELS = {
  front_desk: 'Front desk',
  clinic_lead: 'Clinic lead',
  patient: 'Patient',
}

export const STAFF_ROLES = ['front_desk', 'clinic_lead']

function isValidUser(user) {
  if (!user || !user.name || !ROLE_LABELS[user.role]) return false
  if (user.role === 'patient') return Number.isInteger(user.patientId) && user.patientId > 0
  return true
}

export function getUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (isValidUser(parsed)) {
        return parsed
      }
    }
    return memoryUser
  } catch {
    return memoryUser
  }
}

export function setUser({ name, role, patientId }) {
  const user = role === 'patient' ? { name, role, patientId } : { name, role }
  memoryUser = user
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(user))
  } catch {
    // Storage failed; the in-memory copy is still used.
  }
  return user
}

export function signOut() {
  memoryUser = null
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch {
    // Nothing else to clear.
  }
}

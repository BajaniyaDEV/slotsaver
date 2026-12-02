const STORAGE_KEY = 'slotsaver_user'

// Used when localStorage is unavailable (private mode, blocked storage, etc.)
let memoryUser = null

export const ROLE_LABELS = {
  front_desk: 'Front desk',
  clinic_lead: 'Clinic lead',
}

export function getUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (parsed && parsed.name && ROLE_LABELS[parsed.role]) {
        return parsed
      }
    }
    return memoryUser
  } catch {
    return memoryUser
  }
}

export function setUser({ name, role }) {
  const user = { name, role }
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

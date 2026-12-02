import { useState } from 'react'
import { setUser } from './user'

export default function SignIn({ onSignIn }) {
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
    const user = setUser({ name: trimmed, role })
    onSignIn?.(user)
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-6 text-slate-800">
      <form
        onSubmit={handleSubmit}
        noValidate
        className="w-full max-w-sm rounded-lg border border-slate-200 bg-white p-6 shadow-sm"
      >
        <h1 className="text-xl font-semibold">Sign in to SlotSaver</h1>
        <p className="mt-1 text-sm text-slate-500">
          No-show prediction and waitlist filling
        </p>

        <label className="mt-5 block text-sm font-medium" htmlFor="signin-name">
          Your name
        </label>
        <input
          id="signin-name"
          type="text"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
          minLength={2}
          maxLength={40}
          autoFocus
          className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
        />

        <label className="mt-4 block text-sm font-medium" htmlFor="signin-role">
          Role
        </label>
        <select
          id="signin-role"
          value={role}
          onChange={(event) => setRole(event.target.value)}
          className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
        >
          <option value="front_desk">Front desk</option>
          <option value="clinic_lead">Clinic lead</option>
        </select>

        {error && (
          <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}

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
    </div>
  )
}

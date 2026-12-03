import {
  CONCERN_DURATIONS,
  CONCERN_MAX,
  PREFERRED_TIMES,
  PROVIDER_PREFERENCES,
  PROVIDERS,
  VISIT_TYPES,
  inputClass,
} from './patientOptions'

export function ErrorText({ children }) {
  if (!children) return null
  return <p className="mt-1 text-xs text-red-600">{children}</p>
}

export function Banner({ children }) {
  if (!children) return null
  return <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">{children}</p>
}

export function Label({ htmlFor, children, required }) {
  return (
    <label htmlFor={htmlFor} className="mt-4 block text-sm font-medium">
      {children}
      {required && <span className="text-red-600"> *</span>}
    </label>
  )
}

export function Checkbox({ checked, onChange, disabled, children }) {
  return (
    <label className="mt-3 flex items-start gap-2 text-sm">
      <input
        type="checkbox"
        className="mt-0.5"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>{children}</span>
    </label>
  )
}

// Numbered white card used for each part of the registration form.
export function FormSection({ number, title, children }) {
  return (
    <section className="mt-4 rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="flex items-center gap-2 font-semibold">
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs text-white">
          {number}
        </span>
        {title}
      </h2>
      {children}
    </section>
  )
}

// "Who do you want to see?" radio cards, plus a provider list for "Only my family doctor".
export function WhoToSee({ idPrefix, value, provider, onChange, onProviderChange, errors = {}, disabled }) {
  return (
    <div>
      <div className="mt-3 grid gap-2 sm:grid-cols-3" role="radiogroup">
        {PROVIDER_PREFERENCES.map((option) => {
          const selected = value === option.value
          return (
            <label
              key={option.value}
              className={`flex cursor-pointer items-start gap-2 rounded-lg border p-3 text-sm ${
                selected ? 'border-blue-600 bg-blue-50' : 'border-slate-200 hover:bg-slate-50'
              }`}
            >
              <input
                type="radio"
                name={`${idPrefix}-who`}
                className="mt-0.5"
                value={option.value}
                checked={selected}
                disabled={disabled}
                onChange={() => onChange(option.value)}
              />
              <span>
                <span className="font-medium">{option.label}</span>
                {option.value === 'any' && (
                  <span className="text-slate-500"> · {option.hint.toLowerCase()}</span>
                )}
              </span>
            </label>
          )
        })}
      </div>
      <ErrorText>{errors.provider_preference}</ErrorText>

      {value === 'only_my_doctor' && (
        <div className="max-w-xs">
          <Label htmlFor={`${idPrefix}-provider`} required>Your family doctor</Label>
          <select
            id={`${idPrefix}-provider`}
            value={provider}
            disabled={disabled}
            onChange={(event) => onProviderChange(event.target.value)}
            className={inputClass}
          >
            <option value="" disabled>Choose...</option>
            {PROVIDERS.map((name) => (
              <option key={name} value={name}>{name}</option>
            ))}
          </select>
          <ErrorText>{errors.preferred_provider}</ErrorText>
        </div>
      )}
    </div>
  )
}

// Visit type, preferred time, concern (with counter) and how long.
export function ConcernFields({ idPrefix, values, onChange, errors = {}, disabled }) {
  return (
    <div className="grid gap-x-4 sm:grid-cols-2">
      <div>
        <Label htmlFor={`${idPrefix}-visit`} required>Visit type</Label>
        <select
          id={`${idPrefix}-visit`}
          value={values.visit_type}
          disabled={disabled}
          onChange={(event) => onChange('visit_type', event.target.value)}
          className={inputClass}
        >
          {VISIT_TYPES.map((type) => (
            <option key={type} value={type}>{type}</option>
          ))}
        </select>
      </div>

      <div>
        <Label htmlFor={`${idPrefix}-time`} required>Preferred time</Label>
        <select
          id={`${idPrefix}-time`}
          value={values.preferred_time}
          disabled={disabled}
          onChange={(event) => onChange('preferred_time', event.target.value)}
          className={inputClass}
        >
          {PREFERRED_TIMES.map((time) => (
            <option key={time} value={time}>{time}</option>
          ))}
        </select>
      </div>

      <div className="sm:col-span-2">
        <Label htmlFor={`${idPrefix}-concern`}>Describe your concern</Label>
        <textarea
          id={`${idPrefix}-concern`}
          rows={3}
          value={values.concern}
          maxLength={CONCERN_MAX}
          disabled={disabled}
          onChange={(event) => onChange('concern', event.target.value)}
          className={inputClass}
        />
        <p className="mt-1 text-right text-xs text-slate-400">
          {values.concern.length}/{CONCERN_MAX}
        </p>
        <ErrorText>{errors.concern}</ErrorText>
      </div>

      <div>
        <Label htmlFor={`${idPrefix}-duration`}>How long have you had it?</Label>
        <select
          id={`${idPrefix}-duration`}
          value={values.concern_duration}
          disabled={disabled}
          onChange={(event) => onChange('concern_duration', event.target.value)}
          className={inputClass}
        >
          <option value="">Not sure / prefer not to say</option>
          {CONCERN_DURATIONS.map((d) => (
            <option key={d.value} value={d.value}>{d.label}</option>
          ))}
        </select>
      </div>
    </div>
  )
}

import { useState } from 'react'
import { api, parseCsv, toCsv } from '../lib/api'
import { errorText } from '../lib/format'
import type { Student, StudentPayload } from '../types'
import { PageHeader } from '../components/States'

interface ProfilePageProps {
  student: Student | null
  onStudentChange: (student: Student | null) => void
}

interface FormState {
  email: string
  name: string
  nationality: string
  current_country: string
  degree: string
  field_of_study: string
  cgpa: string
  graduation_year: string
  skills: string
  preferred_countries: string
  funding_preferences: string
  opportunity_preferences: string
}

const EMPTY_FORM: FormState = {
  email: '',
  name: '',
  nationality: '',
  current_country: '',
  degree: '',
  field_of_study: '',
  cgpa: '',
  graduation_year: '',
  skills: '',
  preferred_countries: '',
  funding_preferences: '',
  opportunity_preferences: '',
}

function formFromStudent(student: Student | null): FormState {
  if (!student) return EMPTY_FORM
  return {
    email: student.email,
    name: student.name ?? '',
    nationality: student.nationality ?? '',
    current_country: student.current_country ?? '',
    degree: student.degree ?? '',
    field_of_study: student.field_of_study ?? '',
    cgpa: student.cgpa === null ? '' : String(student.cgpa),
    graduation_year: student.graduation_year === null ? '' : String(student.graduation_year),
    skills: toCsv(student.skills),
    preferred_countries: toCsv(student.preferred_countries),
    funding_preferences: toCsv(student.funding_preferences),
    opportunity_preferences: toCsv(student.opportunity_preferences),
  }
}

function optionalNumber(value: string): number | null {
  const trimmed = value.trim()
  if (!trimmed) return null
  const parsed = Number(trimmed)
  return Number.isFinite(parsed) ? parsed : null
}

function buildPayload(form: FormState): StudentPayload {
  if (form.cgpa.trim() && optionalNumber(form.cgpa) === null) {
    throw new Error('CGPA must be a number when provided.')
  }
  if (form.graduation_year.trim() && optionalNumber(form.graduation_year) === null) {
    throw new Error('Graduation year must be a number when provided.')
  }
  const graduationYear = optionalNumber(form.graduation_year)
  return {
    email: form.email.trim(),
    name: form.name.trim() || null,
    nationality: form.nationality.trim() || null,
    current_country: form.current_country.trim() || null,
    degree: form.degree.trim() || null,
    field_of_study: form.field_of_study.trim() || null,
    cgpa: optionalNumber(form.cgpa),
    graduation_year: graduationYear === null ? null : Math.trunc(graduationYear),
    skills: parseCsv(form.skills),
    preferred_countries: parseCsv(form.preferred_countries),
    funding_preferences: parseCsv(form.funding_preferences),
    opportunity_preferences: parseCsv(form.opportunity_preferences),
  }
}

const inputClass =
  'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10'
const labelClass = 'block text-xs font-bold uppercase tracking-wide text-slate-500'

export default function ProfilePage({ student, onStudentChange }: ProfilePageProps) {
  const [form, setForm] = useState<FormState>(() => formFromStudent(student))
  const [loadEmail, setLoadEmail] = useState(student?.email ?? '')
  const [loadId, setLoadId] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [previousStudentId, setPreviousStudentId] = useState<string | null>(
    student?.id ?? null,
  )

  const currentStudentId = student?.id ?? null
  if (currentStudentId !== previousStudentId) {
    setPreviousStudentId(currentStudentId)
    setForm(formFromStudent(student))
    setLoadEmail(student?.email ?? '')
  }

  function update(field: keyof FormState, value: string) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function saveProfile(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    setError(null)
    try {
      const payload = buildPayload(form)
      const saved = student
        ? await api.updateStudent(student.id, payload)
        : await api.createStudent(payload)
      onStudentChange(saved)
      setMessage(
        student
          ? 'Profile updated. Re-run matching to refresh recommendations.'
          : 'Profile created and loaded locally for this MVP (no login yet).',
      )
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  async function loadByEmail(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    setError(null)
    try {
      const loaded = await api.getStudentByEmail(loadEmail.trim())
      setForm(formFromStudent(loaded))
      setLoadEmail(loaded.email)
      onStudentChange(loaded)
      setMessage('Existing profile loaded.')
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  async function loadById(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    setError(null)
    try {
      const loaded = await api.getStudent(loadId.trim())
      setForm(formFromStudent(loaded))
      setLoadEmail(loaded.email)
      onStudentChange(loaded)
      setMessage('Profile loaded by student ID.')
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  function clearProfile() {
    onStudentChange(null)
    setForm(EMPTY_FORM)
    setLoadEmail('')
    setLoadId('')
    setMessage('Current profile unloaded from this browser.')
    setError(null)
  }

  return (
    <>
      <PageHeader
        eyebrow="My Profile"
        title="Student profile"
        description="Eligibility uses only the facts stored here. Unknown profile or opportunity data produces Uncertain—never an invented pass."
      />

      {message ? (
        <p className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm leading-6 text-emerald-800">
          {message}
        </p>
      ) : null}
      {error ? (
        <p
          role="alert"
          className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm leading-6 text-rose-800"
        >
          {error}
        </p>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[1.65fr_1fr]">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-950">
                {student ? 'Edit profile' : 'Create profile'}
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Separate lists with commas. Empty optional values remain unknown.
              </p>
            </div>
            {student ? (
              <button
                type="button"
                onClick={clearProfile}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-600 transition hover:border-rose-300 hover:text-rose-700"
              >
                Unload profile
              </button>
            ) : null}
          </div>

          <form onSubmit={(event) => void saveProfile(event)} className="mt-6 space-y-5">
            <div className="grid gap-5 sm:grid-cols-2">
              <label className={labelClass}>
                Email *
                <input
                  required
                  type="email"
                  className={inputClass}
                  value={form.email}
                  onChange={(event) => update('email', event.target.value)}
                  placeholder="student@example.com"
                />
              </label>
              <label className={labelClass}>
                Full name
                <input
                  className={inputClass}
                  value={form.name}
                  onChange={(event) => update('name', event.target.value)}
                  placeholder="Your name"
                />
              </label>
              <label className={labelClass}>
                Nationality
                <input
                  className={inputClass}
                  value={form.nationality}
                  onChange={(event) => update('nationality', event.target.value)}
                  placeholder="Egyptian"
                />
              </label>
              <label className={labelClass}>
                Current country
                <input
                  className={inputClass}
                  value={form.current_country}
                  onChange={(event) => update('current_country', event.target.value)}
                  placeholder="Egypt"
                />
              </label>
              <label className={labelClass}>
                Degree
                <input
                  className={inputClass}
                  value={form.degree}
                  onChange={(event) => update('degree', event.target.value)}
                  placeholder="Master, MSc, Bachelor…"
                />
              </label>
              <label className={labelClass}>
                Field of study
                <input
                  className={inputClass}
                  value={form.field_of_study}
                  onChange={(event) => update('field_of_study', event.target.value)}
                  placeholder="Data Science"
                />
              </label>
              <label className={labelClass}>
                CGPA
                <input
                  className={inputClass}
                  inputMode="decimal"
                  value={form.cgpa}
                  onChange={(event) => update('cgpa', event.target.value)}
                  placeholder="3.8"
                />
              </label>
              <label className={labelClass}>
                Graduation year
                <input
                  className={inputClass}
                  inputMode="numeric"
                  value={form.graduation_year}
                  onChange={(event) => update('graduation_year', event.target.value)}
                  placeholder="2027"
                />
              </label>
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <label className={labelClass}>
                Skills
                <input
                  className={inputClass}
                  value={form.skills}
                  onChange={(event) => update('skills', event.target.value)}
                  placeholder="Python, Data Analysis"
                />
              </label>
              <label className={labelClass}>
                Preferred countries
                <input
                  className={inputClass}
                  value={form.preferred_countries}
                  onChange={(event) => update('preferred_countries', event.target.value)}
                  placeholder="Germany, Canada"
                />
              </label>
              <label className={labelClass}>
                Funding preferences
                <input
                  className={inputClass}
                  value={form.funding_preferences}
                  onChange={(event) => update('funding_preferences', event.target.value)}
                  placeholder="fully_funded, partial"
                />
              </label>
              <label className={labelClass}>
                Opportunity preferences
                <input
                  className={inputClass}
                  value={form.opportunity_preferences}
                  onChange={(event) => update('opportunity_preferences', event.target.value)}
                  placeholder="scholarship, fellowship"
                />
              </label>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                type="submit"
                disabled={busy}
                className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-wait disabled:opacity-60"
              >
                {busy ? 'Saving…' : student ? 'Save profile changes' : 'Create profile'}
              </button>
              {student ? (
                <p className="text-xs text-slate-400">
                  Student ID: <span className="font-mono">{student.id}</span>
                </p>
              ) : null}
            </div>
          </form>
        </section>

        <aside className="space-y-5">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <h2 className="text-base font-bold text-slate-950">Load an existing profile</h2>
            <form onSubmit={(event) => void loadByEmail(event)} className="mt-4 space-y-3">
              <label className={labelClass}>
                Email
                <input
                  required
                  type="email"
                  className={inputClass}
                  value={loadEmail}
                  onChange={(event) => setLoadEmail(event.target.value)}
                  placeholder="student@example.com"
                />
              </label>
              <button
                type="submit"
                disabled={busy || !loadEmail.trim()}
                className="w-full rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Load by email
              </button>
            </form>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <h2 className="text-base font-bold text-slate-950">Load by student ID</h2>
            <form onSubmit={(event) => void loadById(event)} className="mt-4 space-y-3">
              <label className={labelClass}>
                Student ID
                <input
                  required
                  className={inputClass}
                  value={loadId}
                  onChange={(event) => setLoadId(event.target.value)}
                  placeholder="UUID from the backend"
                />
              </label>
              <button
                type="submit"
                disabled={busy || !loadId.trim()}
                className="w-full rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Load by ID
              </button>
            </form>
          </section>

          <section className="rounded-2xl border border-indigo-100 bg-indigo-50 p-5 sm:p-6">
            <h2 className="text-base font-bold text-indigo-950">No login yet</h2>
            <p className="mt-2 text-sm leading-6 text-indigo-900/75">
              The MVP stores the current student ID only in this browser. This
              is intentionally not authentication; Supabase login/signup will
              replace it later.
            </p>
          </section>
        </aside>
      </div>
    </>
  )
}

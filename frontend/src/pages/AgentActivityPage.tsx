import { useCallback, useEffect, useState } from 'react'
import { api } from '../lib/api'
import { errorText, formatDateTime, titleCase } from '../lib/format'
import type { AgentLog, Student } from '../types'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '../components/States'

interface AgentActivityPageProps {
  student: Student | null
}

function prettyMetadata(value: Record<string, unknown>): string {
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

export default function AgentActivityPage({ student }: AgentActivityPageProps) {
  const [onlyMine, setOnlyMine] = useState(true)
  const [logs, setLogs] = useState<AgentLog[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const studentId = student?.id ?? null

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setLogs(await api.listAgentLogs(onlyMine ? studentId : null, 100))
    } catch (err) {
      setLogs([])
      setError(errorText(err))
    } finally {
      setLoading(false)
    }
  }, [onlyMine, studentId])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load()
    }, 0)
    return () => window.clearTimeout(timer)
  }, [load])

  return (
    <>
      <PageHeader
        eyebrow="Agent Activity"
        title="Discovery agent activity"
        description="Real backend pipeline events only: searches, scrapes, extractions, validation, saves, duplicates, and failures. Nothing is fabricated in the UI."
      />

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <label className="inline-flex cursor-pointer items-center gap-2.5 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm">
          <input
            type="checkbox"
            className="h-4 w-4 rounded border-slate-300 accent-indigo-600"
            checked={onlyMine}
            disabled={!student}
            onChange={(event) => setOnlyMine(event.target.checked)}
          />
          Only events for my profile
        </label>
        {!student ? (
          <span className="text-xs font-medium text-slate-400">
            Load a profile to enable the personal filter.
          </span>
        ) : null}
        <button
          type="button"
          onClick={() => void load()}
          className="ml-auto rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-semibold text-slate-600 transition hover:border-indigo-300 hover:text-indigo-700"
        >
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState title="Loading agent activity" message="Fetching recorded pipeline events." />
      ) : error ? (
        <ErrorState
          title="Could not load agent activity"
          message={error}
          actionLabel="Retry"
          onAction={() => void load()}
        />
      ) : logs.length === 0 ? (
        <EmptyState
          title="No agent events recorded"
          message="Run discovery from the Dashboard or Recommendations page. Successful and failed pipeline stages will appear here."
        />
      ) : (
        <ol className="space-y-4">
          {logs.map((log) => (
            <li
              key={log.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span
                    className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide ring-1 ring-inset ${
                      log.event_type === 'error' || log.event_type === 'validation_failed'
                        ? 'bg-rose-50 text-rose-700 ring-rose-200'
                        : log.event_type.includes('saved') ||
                            log.event_type.includes('completed')
                          ? 'bg-emerald-50 text-emerald-700 ring-emerald-200'
                          : 'bg-indigo-50 text-indigo-700 ring-indigo-200'
                    }`}
                  >
                    {titleCase(log.event_type)}
                  </span>
                  <p className="mt-3 text-sm leading-6 text-slate-800">
                    {log.message || 'No message recorded.'}
                  </p>
                </div>
                <time className="text-xs font-medium text-slate-400">
                  {formatDateTime(log.created_at)}
                </time>
              </div>
              {Object.keys(log.metadata).length > 0 ? (
                <details className="mt-4 rounded-xl bg-slate-50 px-3.5 py-3">
                  <summary className="cursor-pointer text-sm font-semibold text-slate-700">
                    Event details
                  </summary>
                  <pre className="mt-3 overflow-x-auto whitespace-pre-wrap break-words text-xs leading-5 text-slate-600">
                    {prettyMetadata(log.metadata)}
                  </pre>
                </details>
              ) : null}
            </li>
          ))}
        </ol>
      )}
    </>
  )
}

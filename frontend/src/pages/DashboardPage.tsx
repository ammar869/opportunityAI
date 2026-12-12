import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { deadlineLabel, errorText, formatDate, titleCase } from '../lib/format'
import { SCAN_DEPTHS } from '../types'
import type {
  AgentLog,
  HealthStatus,
  Match,
  Opportunity,
  PageKey,
  ScanDepthKey,
  Student,
} from '../types'
import OpportunityCard from '../components/OpportunityCard'
import { EligibilityBadge } from '../components/StatusBadge'
import { ErrorState, LoadingState, PageHeader } from '../components/States'

interface DashboardPageProps {
  student: Student | null
  savedIds: Set<string>
  saveBusyIds: Set<string>
  onNavigate: (page: PageKey) => void
  onToggleSave: (opportunity: Opportunity) => Promise<void>
}

function StatCard({
  label,
  value,
  detail,
}: {
  label: string
  value: string | number
  detail: string
}) {
  return (
    <div className="rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm">
      <p className="text-[11px] font-bold uppercase tracking-wider text-[#7A7A7A]">
        {label}
      </p>
      <p className="mt-2 text-3xl font-bold tracking-tight text-[#141414]">{value}</p>
      <p className="mt-1 text-xs leading-5 text-[#7A7A7A]">{detail}</p>
    </div>
  )
}

export default function DashboardPage({
  student,
  savedIds,
  saveBusyIds,
  onNavigate,
  onToggleSave,
}: DashboardPageProps) {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([])
  const [matches, setMatches] = useState<Match[]>([])
  const [logs, setLogs] = useState<AgentLog[]>([])
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [discoveryBusy, setDiscoveryBusy] = useState(false)
  const [discoveryMessage, setDiscoveryMessage] = useState<string | null>(null)
  const [scanDepth, setScanDepth] = useState<ScanDepthKey>('standard')

  const studentId = student?.id ?? null

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    const results = await Promise.allSettled([
      api.listOpportunities({ limit: 500 }),
      api.listAgentLogs(studentId, 8),
      api.getHealth(),
      studentId ? api.getMatches(studentId) : Promise.resolve<Match[]>([]),
    ])

    const failures: string[] = []
    const [opportunitiesResult, logsResult, healthResult, matchesResult] = results
    if (opportunitiesResult.status === 'fulfilled') {
      setOpportunities(opportunitiesResult.value.items)
    } else {
      failures.push(errorText(opportunitiesResult.reason))
      setOpportunities([])
    }
    if (logsResult.status === 'fulfilled') {
      setLogs(logsResult.value)
    } else {
      failures.push(errorText(logsResult.reason))
      setLogs([])
    }
    if (healthResult.status === 'fulfilled') {
      setHealth(healthResult.value)
    } else {
      setHealth(null)
    }
    if (matchesResult.status === 'fulfilled') {
      setMatches(matchesResult.value)
    } else {
      if (studentId) failures.push(errorText(matchesResult.reason))
      setMatches([])
    }

    if (failures.length > 0) {
      setError([...new Set(failures)].join(' '))
    }
    setLoading(false)
  }, [studentId])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load()
    }, 0)
    return () => window.clearTimeout(timer)
  }, [load])

  const eligibleMatches = useMemo(
    () => matches.filter((match) => match.eligibility_status === 'eligible'),
    [matches],
  )

  const upcoming = useMemo(() => {
    const today = new Date()
    today.setHours(0, 0, 0, 0)
    return opportunities
      .filter((item) => {
        if (item.status !== 'active' || !item.application_deadline) return false
        return new Date(`${item.application_deadline}T00:00:00`) >= today
      })
      .sort((a, b) =>
        (a.application_deadline ?? '').localeCompare(b.application_deadline ?? ''),
      )
      .slice(0, 5)
  }, [opportunities])

  async function runDiscovery() {
    if (!student) return
    setDiscoveryBusy(true)
    setDiscoveryMessage(null)
    try {
      const depth = SCAN_DEPTHS[scanDepth]
      const result = await api.runDiscovery({
        student_id: student.id,
        max_results_per_query: depth.max_results_per_query,
        max_scrapes: depth.max_scrapes,
        target_saved: depth.target_saved,
      })
      setDiscoveryMessage(
        `${titleCase(result.status)}: ${result.opportunities_saved} saved, ` +
          `${result.duplicates_skipped} duplicates skipped, ${result.failures} failures.`,
      )
      await load()
    } catch (err) {
      setDiscoveryMessage(errorText(err))
    } finally {
      setDiscoveryBusy(false)
    }
  }

  if (loading) {
    return (
      <>
        <PageHeader
          eyebrow="Dashboard"
          title="Your opportunity overview"
          description="Live counts, upcoming deadlines, recommendations, and recent agent activity."
        />
        <LoadingState title="Loading dashboard" message="Fetching the latest backend data." />
      </>
    )
  }

  return (
    <>
      <PageHeader
        eyebrow="Dashboard"
        title={student ? `Welcome${student.name ? `, ${student.name}` : ''}` : 'Welcome'}
        description="A live view of discovered opportunities, personalized eligibility, and the discovery agent's real activity."
      />

      {error ? (
        <div className="mb-6">
          <ErrorState
            title="Some dashboard data could not be loaded"
            message={error}
            actionLabel="Retry"
            onAction={() => void load()}
          />
        </div>
      ) : null}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total discovered"
          value={opportunities.length}
          detail="Every stored opportunity, regardless of eligibility."
        />
        <StatCard
          label="Eligible for you"
          value={student ? eligibleMatches.length : '—'}
          detail={
            student
              ? 'Deterministic mandatory requirements passed.'
              : 'Load a profile to calculate eligibility.'
          }
        />
        <StatCard
          label="Upcoming deadlines"
          value={upcoming.length}
          detail="Active opportunities with a future deadline."
        />
        <StatCard
          label="Saved"
          value={savedIds.size}
          detail={student ? 'Your bookmarked opportunities.' : 'Load a profile to save items.'}
        />
      </section>

      <section className="mt-6 grid gap-6 xl:grid-cols-[1.5fr_1fr]">
        <div className="rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-[#141414]">Top recommendations</h2>
              <p className="mt-1 text-sm text-[#7A7A7A]">
                Eligible matches ranked by relevance score.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('recommendations')}
              className="rounded-lg bg-[#141414] px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-[#2A2A2A]"
            >
              View recommendations
            </button>
          </div>

          {!student ? (
            <div className="mt-5 rounded-xl bg-amber-50 px-4 py-4 text-sm leading-6 text-amber-800 ring-1 ring-inset ring-amber-200">
              Load or create your profile to see personalized recommendations.
            </div>
          ) : eligibleMatches.length === 0 ? (
            <div className="mt-5 rounded-xl bg-[#FAF8F2] px-4 py-5 text-sm leading-6 text-[#7A7A7A]">
              No stored eligible matches yet. Open Recommendations and generate
              matches against the currently stored opportunities.
            </div>
          ) : (
            <div className="mt-5 space-y-3">
              {eligibleMatches.slice(0, 3).map((match) => (
                <div
                  key={match.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#EAE8E1] bg-[#FAF8F2]/70 px-4 py-3"
                >
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-[#141414]">
                      {match.opportunity?.title ?? 'Opportunity'}
                    </p>
                    <p className="mt-0.5 text-xs text-[#7A7A7A]">
                      {match.opportunity?.organization || 'Organization not stated'} ·{' '}
                      {match.opportunity?.application_deadline
                        ? `${formatDate(match.opportunity.application_deadline)} (${deadlineLabel(match.opportunity.application_deadline)})`
                        : 'Deadline unknown'}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <EligibilityBadge value={match.eligibility_status} />
                    <span className="rounded-full bg-[#141414] px-2.5 py-1 text-xs font-bold text-white">
                      {match.relevance_score === null
                        ? '—'
                        : Math.round(match.relevance_score)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {eligibleMatches[0]?.opportunity ? (
            <div className="mt-6">
              <h3 className="mb-3 text-sm font-bold uppercase tracking-wide text-[#7A7A7A]">
                Highest-ranked match
              </h3>
              <OpportunityCard
                opportunity={eligibleMatches[0].opportunity}
                match={eligibleMatches[0]}
                saved={savedIds.has(eligibleMatches[0].opportunity.id)}
                saveBusy={saveBusyIds.has(eligibleMatches[0].opportunity.id)}
                onToggleSave={(opportunity) => void onToggleSave(opportunity)}
              />
            </div>
          ) : null}
        </div>

        <div className="space-y-6">
          <section className="rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6">
            <div className="mb-4 overflow-hidden rounded-xl border border-[#EAE8E1]">
              <img
                src="/assets/pics/images.jpg"
                alt="Opportunity discovery"
                className="h-28 w-full object-cover"
              />
            </div>
            <h2 className="text-lg font-bold text-[#141414]">Quick discovery</h2>
            <p className="mt-1 text-sm leading-6 text-[#7A7A7A]">
              Generate queries from your profile, then run search, scraping,
              extraction, validation, and storage through the backend.
            </p>
            {student ? (
              <>
                <label className="mt-4 block text-xs font-bold uppercase tracking-wide text-[#7A7A7A]">
                  Scan depth
                  <select
                    value={scanDepth}
                    disabled={discoveryBusy}
                    onChange={(event) => setScanDepth(event.target.value as ScanDepthKey)}
                    className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-normal text-[#141414] outline-none transition focus:border-[#141414] focus:ring-4 focus:ring-[#141414]/10"
                  >
                    {(Object.keys(SCAN_DEPTHS) as ScanDepthKey[]).map((key) => (
                      <option key={key} value={key}>
                        {SCAN_DEPTHS[key].label}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  disabled={discoveryBusy}
                  onClick={() => void runDiscovery()}
                  className="mt-4 w-full rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-wait disabled:opacity-60"
                >
                  {discoveryBusy ? 'Discovery running…' : 'Run discovery for my profile'}
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => onNavigate('profile')}
                className="mt-4 w-full rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800"
              >
                Create your profile first
              </button>
            )}
            {discoveryMessage ? (
              <p className="mt-3 rounded-lg bg-[#FAF8F2] px-3 py-2.5 text-xs leading-5 text-[#7A7A7A] ring-1 ring-inset ring-slate-200">
                {discoveryMessage}
              </p>
            ) : null}
            <div className="mt-4 grid grid-cols-3 gap-2 text-center text-[11px] font-semibold text-[#7A7A7A]">
              <span className="rounded-lg bg-[#FAF8F2] px-2 py-2">Olostep Search</span>
              <span className="rounded-lg bg-[#FAF8F2] px-2 py-2">Olostep Scrape</span>
              <span className="rounded-lg bg-[#FAF8F2] px-2 py-2">Groq Extract</span>
            </div>
          </section>

          <section className="rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-lg font-bold text-[#141414]">Upcoming deadlines</h2>
              <button
                type="button"
                onClick={() => onNavigate('explore')}
                className="text-sm font-semibold text-[#141414] hover:text-indigo-800"
              >
                Explore all
              </button>
            </div>
            {upcoming.length === 0 ? (
              <p className="mt-3 text-sm leading-6 text-[#7A7A7A]">
                No active future deadlines are currently stored.
              </p>
            ) : (
              <ul className="mt-3 divide-y divide-slate-100">
                {upcoming.map((item) => (
                  <li key={item.id} className="py-3">
                    <p className="line-clamp-1 text-sm font-semibold text-[#141414]">
                      {item.title}
                    </p>
                    <p className="mt-0.5 text-xs text-[#7A7A7A]">
                      {formatDate(item.application_deadline)} ·{' '}
                      {deadlineLabel(item.application_deadline)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-lg font-bold text-[#141414]">Recent agent activity</h2>
              <button
                type="button"
                onClick={() => onNavigate('activity')}
                className="text-sm font-semibold text-[#141414] hover:text-indigo-800"
              >
                View all
              </button>
            </div>
            {logs.length === 0 ? (
              <p className="mt-3 text-sm leading-6 text-[#7A7A7A]">
                No agent events have been recorded yet.
              </p>
            ) : (
              <ul className="mt-3 space-y-3">
                {logs.slice(0, 5).map((log) => (
                  <li key={log.id} className="text-sm">
                    <p className="font-semibold capitalize text-[#141414]">
                      {log.event_type.replaceAll('_', ' ')}
                    </p>
                    <p className="mt-0.5 line-clamp-2 text-xs leading-5 text-[#7A7A7A]">
                      {log.message || 'No message recorded.'}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6">
            <h2 className="text-lg font-bold text-[#141414]">Backend setup</h2>
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between gap-4">
                <dt className="text-[#7A7A7A]">Backend health</dt>
                <dd className="font-semibold text-[#141414]">
                  {health ? titleCase(health.status) : 'Unavailable'}
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-[#7A7A7A]">Olostep configured</dt>
                <dd className="font-semibold text-[#141414]">
                  {health?.olostep_api_key_configured ? 'Yes' : 'No'}
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-[#7A7A7A]">Supabase configured</dt>
                <dd className="font-semibold text-[#141414]">
                  {health?.supabase_configured ? 'Yes' : 'No'}
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-[#7A7A7A]">Groq configured</dt>
                <dd className="font-semibold text-[#141414]">
                  {health?.groq_configured || health?.llm_configured ? 'Yes' : 'No'}
                </dd>
              </div>
              {health?.llm_model ? (
                <div className="flex justify-between gap-4">
                  <dt className="text-[#7A7A7A]">Extraction model</dt>
                  <dd className="font-semibold text-[#141414]">{health.llm_model}</dd>
                </div>
              ) : null}
            </dl>
          </section>
        </div>
      </section>
    </>
  )
}

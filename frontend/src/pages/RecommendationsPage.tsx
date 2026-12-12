import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { errorText } from '../lib/format'
import { SCAN_DEPTHS } from '../types'
import type {
  DiscoveryRunResponse,
  Match,
  MatchingRunResponse,
  Opportunity,
  PageKey,
  ScanDepthKey,
  Student,
} from '../types'
import OpportunityCard from '../components/OpportunityCard'
import { EligibilityBadge } from '../components/StatusBadge'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '../components/States'

interface RecommendationsPageProps {
  student: Student | null
  savedIds: Set<string>
  saveBusyIds: Set<string>
  onNavigate: (page: PageKey) => void
  onToggleSave: (opportunity: Opportunity) => Promise<void>
}

type Tab = 'recommended' | 'all'

export default function RecommendationsPage({
  student,
  savedIds,
  saveBusyIds,
  onNavigate,
  onToggleSave,
}: RecommendationsPageProps) {
  const [tab, setTab] = useState<Tab>('recommended')
  const [recommendations, setRecommendations] = useState<Match[]>([])
  const [matches, setMatches] = useState<Match[]>([])
  const [loading, setLoading] = useState(false)
  const [busyAction, setBusyAction] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [lastDiscovery, setLastDiscovery] = useState<DiscoveryRunResponse | null>(null)
  const [lastMatching, setLastMatching] = useState<MatchingRunResponse | null>(null)
  const [scanDepth, setScanDepth] = useState<ScanDepthKey>('standard')

  const load = useCallback(async () => {
    if (!student) return
    setLoading(true)
    setError(null)
    try {
      const [recommended, all] = await Promise.all([
        api.getRecommendations(student.id, 50),
        api.getMatches(student.id),
      ])
      setRecommendations(recommended)
      setMatches(all)
    } catch (err) {
      setRecommendations([])
      setMatches([])
      setError(errorText(err))
    } finally {
      setLoading(false)
    }
  }, [student])

  useEffect(() => {
    if (!student) return
    const timer = window.setTimeout(() => {
      void load()
    }, 0)
    return () => window.clearTimeout(timer)
  }, [load, student])

  const visible = useMemo(() => {
    const source = tab === 'recommended' ? recommendations : matches
    return source.filter((match) => match.opportunity !== null)
  }, [matches, recommendations, tab])

  const counts = useMemo(
    () => ({
      eligible: matches.filter((m) => m.eligibility_status === 'eligible').length,
      uncertain: matches.filter((m) => m.eligibility_status === 'uncertain').length,
      ineligible: matches.filter((m) => m.eligibility_status === 'ineligible').length,
    }),
    [matches],
  )

  async function generateMatches() {
    if (!student) return
    setBusyAction('matching')
    setActionError(null)
    setMessage(null)
    try {
      const result = await api.generateMatches(student.id, 500, true)
      setLastMatching(result)
      setMessage(
        `Evaluated ${result.opportunities_evaluated} active opportunities: ` +
          `${result.eligible_count} eligible, ${result.uncertain_count} uncertain, ` +
          `${result.ineligible_count} ineligible.`,
      )
      await load()
    } catch (err) {
      setActionError(errorText(err))
    } finally {
      setBusyAction(null)
    }
  }

  async function runDiscoveryAndMatch() {
    if (!student) return
    setBusyAction('discovery')
    setActionError(null)
    setMessage(null)
    try {
      const depth = SCAN_DEPTHS[scanDepth]
      const discovery = await api.runDiscovery({
        student_id: student.id,
        max_results_per_query: depth.max_results_per_query,
        max_scrapes: depth.max_scrapes,
        target_saved: depth.target_saved,
      })
      setLastDiscovery(discovery)
      const matching = await api.generateMatches(student.id, 500, true)
      setLastMatching(matching)
      setMessage(
        `Discovery saved ${discovery.opportunities_saved} new opportunit${
          discovery.opportunities_saved === 1 ? 'y' : 'ies'
        }; matching found ${matching.eligible_count} eligible recommendation${
          matching.eligible_count === 1 ? '' : 's'
        }.`,
      )
      await load()
    } catch (err) {
      setActionError(errorText(err))
    } finally {
      setBusyAction(null)
    }
  }

  async function handleToggleSave(opportunity: Opportunity) {
    setActionError(null)
    try {
      await onToggleSave(opportunity)
    } catch (err) {
      setActionError(errorText(err))
    }
  }

  if (!student) {
    return (
      <>
        <PageHeader
          eyebrow="AI Recommendations"
          title="Recommendations need your profile"
          description="Eligibility is calculated from your degree, field, nationality, CGPA, preferences, and the mandatory requirements stored with each opportunity."
        />
        <EmptyState
          title="No student profile loaded"
          message="Create or load a profile first. Login is deferred, so the MVP keeps the current student ID only in this browser."
          actionLabel="Go to My Profile"
          onAction={() => onNavigate('profile')}
        />
      </>
    )
  }

  return (
    <>
      <PageHeader
        eyebrow="AI Recommendations"
        title="Personalized for your profile"
        description="Recommended means the deterministic eligibility engine found no failed mandatory requirement. Relevance only ranks eligible matches—it never overrides eligibility."
      >
      </PageHeader>

      <section className="mb-6 flex flex-col gap-4 rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-base font-bold text-[#141414]">Match against stored opportunities</h2>
          <p className="mt-1 max-w-2xl text-sm leading-6 text-[#7A7A7A]">
            Generate deterministic eligibility and relevance for up to 500
            active stored opportunities, or run a discovery scan at the
            selected depth first and then match automatically.
          </p>
          {message ? (
            <p className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-sm leading-6 text-emerald-800 ring-1 ring-inset ring-emerald-200">
              {message}
            </p>
          ) : null}
          {actionError ? (
            <p className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-sm leading-6 text-rose-800 ring-1 ring-inset ring-rose-200">
              {actionError}
            </p>
          ) : null}
          {lastDiscovery || lastMatching ? (
            <p className="mt-2 text-xs text-[#7A7A7A]">
              {lastDiscovery
                ? `Last discovery: ${lastDiscovery.urls_discovered} URLs, ${lastDiscovery.urls_scraped} scraped, ${lastDiscovery.failures} failures. `
                : ''}
              {lastMatching
                ? `Last matching: ${lastMatching.opportunities_evaluated} evaluated.`
                : ''}
            </p>
          ) : null}
        </div>
        <div className="flex flex-col gap-2 sm:flex-row lg:shrink-0">
          <label className="text-xs font-bold uppercase tracking-wide text-[#7A7A7A]">
            Scan depth
            <select
              value={scanDepth}
              disabled={busyAction !== null}
              onChange={(event) => setScanDepth(event.target.value as ScanDepthKey)}
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-normal text-[#141414] outline-none transition focus:border-[#141414] focus:ring-4 focus:ring-[#141414]/10 sm:w-56"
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
            disabled={busyAction !== null}
            onClick={() => void generateMatches()}
            className="self-end rounded-lg border border-[#EAE8E1] bg-[#FAF8F2] px-4 py-2.5 text-sm font-semibold text-[#141414] transition hover:bg-indigo-100 disabled:cursor-wait disabled:opacity-60"
          >
            {busyAction === 'matching' ? 'Matching…' : 'Generate matches'}
          </button>
          <button
            type="button"
            disabled={busyAction !== null}
            onClick={() => void runDiscoveryAndMatch()}
            className="self-end rounded-lg bg-[#141414] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#2A2A2A] disabled:cursor-wait disabled:opacity-60"
          >
            {busyAction === 'discovery' ? 'Discovering…' : 'Discover + match'}
          </button>
        </div>
      </section>

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <div className="inline-flex rounded-xl border border-[#EAE8E1] bg-white p-1 shadow-sm">
          <button
            type="button"
            onClick={() => setTab('recommended')}
            className={`rounded-lg px-3.5 py-2 text-sm font-semibold transition ${
              tab === 'recommended'
                ? 'bg-[#141414] text-white'
                : 'text-[#7A7A7A] hover:bg-[#FAF8F2]'
            }`}
          >
            Recommended
          </button>
          <button
            type="button"
            onClick={() => setTab('all')}
            className={`rounded-lg px-3.5 py-2 text-sm font-semibold transition ${
              tab === 'all'
                ? 'bg-[#141414] text-white'
                : 'text-[#7A7A7A] hover:bg-[#FAF8F2]'
            }`}
          >
            All matches
          </button>
        </div>
        <div className="flex flex-wrap gap-2 text-xs font-semibold">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 ring-1 ring-slate-200">
            Eligible <EligibilityBadge value="eligible" /> {counts.eligible}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 ring-1 ring-slate-200">
            Uncertain <EligibilityBadge value="uncertain" /> {counts.uncertain}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 ring-1 ring-slate-200">
            Ineligible <EligibilityBadge value="ineligible" /> {counts.ineligible}
          </span>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          className="ml-auto rounded-lg border border-[#EAE8E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#7A7A7A] transition hover:border-indigo-300 hover:text-[#141414]"
        >
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState title="Loading matches" message="Fetching stored eligibility and relevance results." />
      ) : error ? (
        <ErrorState
          title="Could not load recommendations"
          message={error}
          actionLabel="Retry"
          onAction={() => void load()}
        />
      ) : visible.length === 0 ? (
        <EmptyState
          title={
            tab === 'recommended'
              ? 'No eligible recommendations yet'
              : 'No matches have been generated yet'
          }
          message="Generate matches against the opportunities currently stored in the backend. If opportunities appear in Explore but no matches exist, generation has not run for this profile yet."
          actionLabel="Generate matches"
          onAction={() => void generateMatches()}
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2 2xl:grid-cols-3">
          {visible.map(
            (match, index) =>
              match.opportunity && (
                <OpportunityCard
                  imageIndex={index}
                  key={match.id}
                  opportunity={match.opportunity}
                  match={match}
                  saved={savedIds.has(match.opportunity.id)}
                  saveBusy={saveBusyIds.has(match.opportunity.id)}
                  onToggleSave={(item) => void handleToggleSave(item)}
                />
              ),
          )}
        </div>
      )}
    </>
  )
}

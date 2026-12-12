import { useCallback, useEffect, useState } from 'react'
import { api } from '../lib/api'
import { errorText } from '../lib/format'
import type { Opportunity, OpportunityFilters, Student } from '../types'
import OpportunityCard from '../components/OpportunityCard'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '../components/States'

interface ExplorePageProps {
  student: Student | null
  savedIds: Set<string>
  saveBusyIds: Set<string>
  onToggleSave: (opportunity: Opportunity) => Promise<void>
}

const selectClass =
  'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#141414] outline-none transition focus:border-[#141414] focus:ring-4 focus:ring-[#141414]/10'
const inputClass = selectClass
const labelClass = 'block text-xs font-bold uppercase tracking-wide text-[#7A7A7A]'

const PAGE_SIZE = 24

export default function ExplorePage({
  student,
  savedIds,
  saveBusyIds,
  onToggleSave,
}: ExplorePageProps) {
  const [opportunityType, setOpportunityType] = useState('')
  const [country, setCountry] = useState('')
  const [fundingType, setFundingType] = useState('')
  const [status, setStatus] = useState('')
  const [keyword, setKeyword] = useState('')
  const [appliedKeyword, setAppliedKeyword] = useState('')
  const [items, setItems] = useState<Opportunity[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const currentFilters = useCallback(
    (offset: number): OpportunityFilters => ({
      opportunity_type: opportunityType || undefined,
      country: country.trim() || undefined,
      funding_type: fundingType.trim() || undefined,
      status: status || undefined,
      q: appliedKeyword.trim() || undefined,
      limit: PAGE_SIZE,
      offset,
    }),
    [appliedKeyword, country, fundingType, opportunityType, status],
  )

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const page = await api.listOpportunities(currentFilters(0))
      setItems(page.items)
      setTotal(page.total)
    } catch (err) {
      setItems([])
      setTotal(0)
      setError(errorText(err))
    } finally {
      setLoading(false)
    }
  }, [currentFilters])

  async function loadMore() {
    if (loadingMore || items.length >= total) return
    setLoadingMore(true)
    setActionError(null)
    try {
      const page = await api.listOpportunities(currentFilters(items.length))
      setTotal(page.total)
      setItems((previous) => {
        const seen = new Set(previous.map((item) => item.id))
        return [...previous, ...page.items.filter((item) => !seen.has(item.id))]
      })
    } catch (err) {
      setActionError(errorText(err))
    } finally {
      setLoadingMore(false)
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load()
    }, 250)
    return () => window.clearTimeout(timer)
  }, [load])

  function submit(event: React.FormEvent) {
    event.preventDefault()
    setAppliedKeyword(keyword)
  }

  function clearFilters() {
    setOpportunityType('')
    setCountry('')
    setFundingType('')
    setStatus('')
    setKeyword('')
    setAppliedKeyword('')
  }

  async function handleToggleSave(opportunity: Opportunity) {
    setActionError(null)
    try {
      await onToggleSave(opportunity)
    } catch (err) {
      setActionError(errorText(err))
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Explore"
        title="Explore all opportunities"
        description="Every stored opportunity is shown here, including items you may be ineligible for. Eligibility never hides an opportunity from this directory."
      />

      {!student ? (
        <p className="mb-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-800">
          You can browse without a profile, but Save needs a loaded student profile.
        </p>
      ) : null}

      <section className="mb-6 rounded-2xl border border-[#EAE8E1] bg-white p-5 shadow-sm sm:p-6">
        <form onSubmit={submit} className="grid gap-4 md:grid-cols-3 xl:grid-cols-6">
          <label className={labelClass}>
            Type
            <select
              className={selectClass}
              value={opportunityType}
              onChange={(event) => setOpportunityType(event.target.value)}
            >
              <option value="">All types</option>
              <option value="scholarship">Scholarship</option>
              <option value="fellowship">Fellowship</option>
              <option value="internship">Internship</option>
              <option value="grant">Grant</option>
              <option value="other">Other</option>
            </select>
          </label>
          <label className={labelClass}>
            Country
            <input
              className={inputClass}
              value={country}
              onChange={(event) => setCountry(event.target.value)}
              placeholder="DE or Germany"
            />
          </label>
          <label className={labelClass}>
            Funding
            <input
              className={inputClass}
              value={fundingType}
              onChange={(event) => setFundingType(event.target.value)}
              placeholder="fully_funded"
            />
          </label>
          <label className={labelClass}>
            Status
            <select
              className={selectClass}
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="expired">Expired</option>
              <option value="closed">Closed</option>
            </select>
          </label>
          <label className={labelClass}>
            Keyword
            <input
              className={inputClass}
              value={keyword}
              onChange={(event) => setKeyword(event.target.value)}
              placeholder="Search title or organization"
            />
          </label>
          <div className="flex items-end gap-2">
            <button
              type="submit"
              className="flex-1 rounded-lg bg-[#141414] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#2A2A2A]"
            >
              Apply
            </button>
            <button
              type="button"
              onClick={clearFilters}
              className="rounded-lg border border-[#EAE8E1] px-3.5 py-2.5 text-sm font-semibold text-[#7A7A7A] transition hover:border-indigo-300 hover:text-[#141414]"
            >
              Clear
            </button>
          </div>
        </form>
        <p className="mt-3 text-xs text-[#7A7A7A]">
          Country and funding are exact backend filters. Keyword applies when
          you submit/apply; the other filters refresh automatically.
        </p>
      </section>

      {actionError ? (
        <p
          role="alert"
          className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm leading-6 text-rose-800"
        >
          {actionError}
        </p>
      ) : null}

      {loading ? (
        <LoadingState title="Loading opportunities" message="Fetching the full stored directory." />
      ) : error ? (
        <ErrorState
          title="Could not load opportunities"
          message={error}
          actionLabel="Retry"
          onAction={() => void load()}
        />
      ) : items.length === 0 ? (
        <EmptyState
          title="No opportunities match these filters"
          message="Try clearing filters, or run discovery from the Dashboard or Recommendations page, then check back here for stored opportunities."
          actionLabel="Clear filters"
          onAction={clearFilters}
        />
      ) : (
        <>
          <p className="mb-4 text-sm font-medium text-[#7A7A7A]">
            Showing {items.length} of {total}{' '}
            {total === 1 ? 'opportunity' : 'opportunities'}
            {items.length >= total ? ' — all matching opportunities are shown' : ''}
          </p>
          <div className="grid gap-5 md:grid-cols-2 2xl:grid-cols-3">
            {items.map((opportunity, index) => (
              <OpportunityCard
                imageIndex={index}
                key={opportunity.id}
                opportunity={opportunity}
                saved={savedIds.has(opportunity.id)}
                saveBusy={saveBusyIds.has(opportunity.id)}
                onToggleSave={(item) => void handleToggleSave(item)}
              />
            ))}
          </div>
          {items.length < total ? (
            <div className="mt-8 text-center">
              <button
                type="button"
                disabled={loadingMore}
                onClick={() => void loadMore()}
                className="rounded-lg bg-slate-950 px-6 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-wait disabled:opacity-60"
              >
                {loadingMore
                  ? 'Loading more…'
                  : `Load more (${total - items.length} remaining)`}
              </button>
            </div>
          ) : null}
        </>
      )}
    </>
  )
}

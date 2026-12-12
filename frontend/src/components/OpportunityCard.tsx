import type { Match, Opportunity } from '../types'
import { deadlineLabel, formatDate, titleCase } from '../lib/format'
import {
  EligibilityBadge,
  OpportunityStatusBadge,
  TypeBadge,
} from './StatusBadge'

interface OpportunityCardProps {
  opportunity: Opportunity
  match?: Match | null
  saved?: boolean
  saveBusy?: boolean
  onToggleSave?: (opportunity: Opportunity) => void
}

function Detail({ label, value }: { label: string; value?: string | null }) {
  if (!value) return null
  return (
    <div>
      <dt className="text-[11px] font-bold uppercase tracking-wide text-slate-400">
        {label}
      </dt>
      <dd className="mt-0.5 text-sm text-slate-700">{value}</dd>
    </div>
  )
}

export default function OpportunityCard({
  opportunity,
  match,
  saved = false,
  saveBusy = false,
  onToggleSave,
}: OpportunityCardProps) {
  const score = match?.relevance_score

  return (
    <article className="flex h-full flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-indigo-200 hover:shadow-md">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <TypeBadge value={opportunity.opportunity_type} />
          <OpportunityStatusBadge value={opportunity.status} />
          {match ? <EligibilityBadge value={match.eligibility_status} /> : null}
        </div>
        {score !== null && score !== undefined ? (
          <div className="text-right">
            <p className="text-xl font-bold leading-none text-indigo-700">
              {Math.round(score)}
            </p>
            <p className="mt-1 text-[10px] font-bold uppercase tracking-wide text-slate-400">
              Relevance
            </p>
          </div>
        ) : null}
      </div>

      <h2 className="mt-4 text-lg font-bold leading-snug text-slate-950">
        {opportunity.title}
      </h2>
      <p className="mt-1 text-sm font-medium text-slate-500">
        {opportunity.organization || 'Organization not stated'}
      </p>

      {opportunity.description ? (
        <p className="mt-3 line-clamp-3 text-sm leading-6 text-slate-600">
          {opportunity.description}
        </p>
      ) : null}

      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3">
        <Detail label="Country" value={opportunity.country} />
        <Detail
          label="Funding"
          value={
            opportunity.funding_type
              ? titleCase(opportunity.funding_type)
              : opportunity.funding_details
          }
        />
        <Detail
          label="Deadline"
          value={
            opportunity.application_deadline
              ? `${formatDate(opportunity.application_deadline)} · ${deadlineLabel(opportunity.application_deadline)}`
              : 'Unknown'
          }
        />
        <Detail
          label="Minimum CGPA"
          value={opportunity.min_cgpa === null ? 'Not stated' : String(opportunity.min_cgpa)}
        />
        <Detail
          label="Degrees"
          value={opportunity.eligible_degrees.join(', ') || 'Not stated'}
        />
        <Detail
          label="Last verified"
          value={opportunity.last_verified_at ? formatDate(opportunity.last_verified_at) : 'Unknown'}
        />
      </dl>

      {match?.reasons.length ? (
        <details className="mt-4 rounded-xl bg-slate-50 px-3.5 py-3">
          <summary className="cursor-pointer text-sm font-semibold text-slate-800">
            Matching reasons
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-5 text-slate-600">
            {match.reasons.slice(0, 8).map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </details>
      ) : null}

      {opportunity.evidence ? (
        <details className="mt-3 rounded-xl bg-indigo-50/70 px-3.5 py-3">
          <summary className="cursor-pointer text-sm font-semibold text-indigo-900">
            Source evidence
          </summary>
          <p className="mt-2 text-xs leading-5 text-indigo-900/80">
            {opportunity.evidence}
          </p>
        </details>
      ) : null}

      <div className="mt-auto flex flex-wrap items-center gap-2 pt-5">
        {opportunity.application_url ? (
          <a
            href={opportunity.application_url}
            target="_blank"
            rel="noreferrer"
            className="rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700"
          >
            Apply / view opportunity
          </a>
        ) : null}
        <a
          href={opportunity.source_url}
          target="_blank"
          rel="noreferrer"
          className="rounded-lg border border-slate-200 px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
        >
          Original source
        </a>
        {onToggleSave ? (
          <button
            type="button"
            disabled={saveBusy}
            aria-pressed={saved}
            onClick={() => onToggleSave(opportunity)}
            className={`ml-auto rounded-lg px-3.5 py-2 text-sm font-semibold transition disabled:cursor-wait disabled:opacity-60 ${
              saved
                ? 'bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200 hover:bg-emerald-100'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            {saveBusy ? 'Saving…' : saved ? 'Saved' : 'Save'}
          </button>
        ) : null}
      </div>
    </article>
  )
}

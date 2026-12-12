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
  imageIndex?: number
  onToggleSave?: (opportunity: Opportunity) => void
}

function Detail({ label, value }: { label: string; value?: string | null }) {
  if (!value) return null
  return (
    <div>
      <dt className="text-[11px] font-bold uppercase tracking-wide text-[#7A7A7A]">
        {label}
      </dt>
      <dd className="mt-0.5 text-sm text-[#141414]">{value}</dd>
    </div>
  )
}

const CARD_IMAGES = [
  '/assets/pics/images.jpg',
  '/assets/pics/images (1).jpg',
  '/assets/pics/images (2).jpg',
  '/assets/pics/images (3).jpg',
  '/assets/pics/images (4).jpg',
  '/assets/pics/images (5).jpg',
]

function pickCardImage(id: string): string {
  let hash = 0
  for (let i = 0; i < id.length; i += 1) {
    hash = (hash * 31 + id.charCodeAt(i)) >>> 0
  }
  return CARD_IMAGES[hash % CARD_IMAGES.length]
}

export default function OpportunityCard({
  opportunity,
  match,
  saved = false,
  saveBusy = false,
  imageIndex,
  onToggleSave,
}: OpportunityCardProps) {
  const score = match?.relevance_score
  const cardImage =
    imageIndex !== undefined
      ? CARD_IMAGES[imageIndex % CARD_IMAGES.length]
      : pickCardImage(opportunity.id)

  return (
    <article className="flex h-full flex-col overflow-hidden rounded-2xl border border-[#EAE8E1] bg-white p-6 shadow-sm transition hover:border-[#EAE8E1] hover:shadow-md">
      <div className="mb-5 overflow-hidden rounded-xl border border-[#EAE8E1]">
        <img
          src={cardImage}
          alt={opportunity.title}
          className="h-48 w-full object-cover"
          loading="lazy"
        />
      </div>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <TypeBadge value={opportunity.opportunity_type} />
          <OpportunityStatusBadge value={opportunity.status} />
          {match ? <EligibilityBadge value={match.eligibility_status} /> : null}
        </div>
        {score !== null && score !== undefined ? (
          <div className="text-right">
            <p className="text-xl font-bold leading-none text-[#141414]">
              {Math.round(score)}
            </p>
            <p className="mt-1 text-[10px] font-bold uppercase tracking-wide text-[#7A7A7A]">
              Relevance
            </p>
          </div>
        ) : null}
      </div>

      <h2 className="mt-4 text-lg font-bold leading-snug text-[#141414]">
        {opportunity.title}
      </h2>
      <p className="mt-1 text-sm font-medium text-[#7A7A7A]">
        {opportunity.organization || 'Organization not stated'}
      </p>

      {opportunity.description ? (
        <p className="mt-3 line-clamp-3 text-sm leading-6 text-[#7A7A7A]">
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
        <details className="mt-4 rounded-xl bg-[#FAF8F2] px-3.5 py-3">
          <summary className="cursor-pointer text-sm font-semibold text-[#141414]">
            Matching reasons
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-5 text-[#7A7A7A]">
            {match.reasons.slice(0, 8).map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </details>
      ) : null}

      {opportunity.evidence ? (
        <details className="mt-3 rounded-xl bg-[#FAF8F2]/70 px-3.5 py-3">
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
            className="rounded-lg bg-[#141414] px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-[#2A2A2A]"
          >
            Apply / view opportunity
          </a>
        ) : null}
        <a
          href={opportunity.source_url}
          target="_blank"
          rel="noreferrer"
          className="rounded-lg border border-[#EAE8E1] px-3.5 py-2 text-sm font-semibold text-[#141414] transition hover:border-indigo-300 hover:text-[#141414]"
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
                : 'bg-[#FAF8F2] text-[#141414] hover:bg-slate-200'
            }`}
          >
            {saveBusy ? 'Saving…' : saved ? 'Saved' : 'Save'}
          </button>
        ) : null}
      </div>
    </article>
  )
}

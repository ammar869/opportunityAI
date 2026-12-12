import type { EligibilityStatus, OpportunityStatus } from '../types'
import { titleCase } from '../lib/format'

const base =
  'inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide ring-1 ring-inset'

export function TypeBadge({ value }: { value: string | null }) {
  return (
    <span className={`${base} bg-[#FAF8F2] text-[#141414] ring-slate-200`}>
      {titleCase(value)}
    </span>
  )
}

export function OpportunityStatusBadge({ value }: { value: OpportunityStatus }) {
  const styles =
    value === 'active'
      ? 'bg-emerald-50 text-emerald-700 ring-emerald-200'
      : value === 'expired'
        ? 'bg-rose-50 text-rose-700 ring-rose-200'
        : 'bg-amber-50 text-amber-700 ring-amber-200'
  return <span className={`${base} ${styles}`}>{value}</span>
}

export function EligibilityBadge({ value }: { value: EligibilityStatus }) {
  const styles =
    value === 'eligible'
      ? 'bg-emerald-50 text-emerald-700 ring-emerald-200'
      : value === 'ineligible'
        ? 'bg-rose-50 text-rose-700 ring-rose-200'
        : 'bg-amber-50 text-amber-700 ring-amber-200'
  return <span className={`${base} ${styles}`}>{value}</span>
}

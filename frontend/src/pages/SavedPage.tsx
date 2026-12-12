import type {
  Opportunity,
  PageKey,
  SavedOpportunity,
  Student,
} from '../types'
import OpportunityCard from '../components/OpportunityCard'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '../components/States'

interface SavedPageProps {
  student: Student | null
  items: SavedOpportunity[]
  loading: boolean
  error: string | null
  saveBusyIds: Set<string>
  onRefresh: () => Promise<void>
  onToggleSave: (opportunity: Opportunity) => Promise<void>
  onNavigate: (page: PageKey) => void
}

export default function SavedPage({
  student,
  items,
  loading,
  error,
  saveBusyIds,
  onRefresh,
  onToggleSave,
  onNavigate,
}: SavedPageProps) {
  if (!student) {
    return (
      <>
        <PageHeader
          eyebrow="Saved"
          title="Saved opportunities"
          description="Bookmarks are attached to a student profile. Load a profile to view and manage them."
        />
        <EmptyState
          title="No student profile loaded"
          message="Create or load your profile, then save opportunities from Explore or Recommendations."
          actionLabel="Go to My Profile"
          onAction={() => onNavigate('profile')}
        />
      </>
    )
  }

  return (
    <>
      <PageHeader
        eyebrow="Saved"
        title="Your saved opportunities"
        description="Bookmarked opportunities for the currently loaded profile. Removing an item here does not delete the opportunity itself."
      />

      <div className="mb-5 flex items-center justify-between gap-3">
        <p className="text-sm font-medium text-[#7A7A7A]">
          {items.length} saved {items.length === 1 ? 'item' : 'items'}
        </p>
        <button
          type="button"
          onClick={() => void onRefresh()}
          className="rounded-lg border border-[#EAE8E1] bg-white px-3.5 py-2 text-sm font-semibold text-[#7A7A7A] transition hover:border-indigo-300 hover:text-[#141414]"
        >
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState title="Loading saved items" message="Fetching your bookmarks from the backend." />
      ) : error ? (
        <ErrorState
          title="Could not load saved opportunities"
          message={error}
          actionLabel="Retry"
          onAction={() => void onRefresh()}
        />
      ) : items.length === 0 ? (
        <EmptyState
          title="Nothing saved yet"
          message="Open Explore and use Save on any opportunity. Ineligible items can also be saved for later review."
          actionLabel="Explore opportunities"
          onAction={() => onNavigate('explore')}
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2 2xl:grid-cols-3">
          {items.map(
            (item, index) =>
              item.opportunity && (
                <OpportunityCard
                  imageIndex={index}
                  key={item.id}
                  opportunity={item.opportunity}
                  saved
                  saveBusy={saveBusyIds.has(item.opportunity.id)}
                  onToggleSave={(opportunity) => void onToggleSave(opportunity)}
                />
              ),
          )}
        </div>
      )}
    </>
  )
}

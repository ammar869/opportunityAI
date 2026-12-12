import type { ReactNode } from 'react'
import type { PageKey, Student } from '../types'

interface LayoutProps {
  page: PageKey
  onNavigate: (page: PageKey) => void
  student: Student | null
  children: ReactNode
}

const NAV_ITEMS: Array<{ key: PageKey; label: string; hint: string }> = [
  { key: 'dashboard', label: 'Dashboard', hint: 'Overview' },
  { key: 'profile', label: 'My Profile', hint: 'Student details' },
  { key: 'explore', label: 'Explore All', hint: 'Every opportunity' },
  { key: 'recommendations', label: 'AI Recommendations', hint: 'Eligible matches' },
  { key: 'saved', label: 'Saved', hint: 'Bookmarks' },
  { key: 'activity', label: 'Agent Activity', hint: 'Pipeline events' },
]

export default function Layout({ page, onNavigate, student, children }: LayoutProps) {
  return (
    <div className="min-h-screen bg-[#f6f7fb]">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col lg:flex-row">
        <aside className="border-b border-slate-200 bg-white lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-72 lg:shrink-0 lg:flex-col lg:border-b-0 lg:border-r">
          <div className="flex items-center justify-between gap-4 px-5 py-5">
            <div>
              <p className="text-lg font-bold tracking-tight text-slate-950">
                OpportunityAI
              </p>
              <p className="mt-0.5 text-xs font-medium text-slate-500">
                Discover. Match. Apply.
              </p>
            </div>
            <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide text-indigo-700 lg:hidden">
              MVP
            </span>
          </div>

          <nav
            aria-label="Primary"
            className="flex gap-2 overflow-x-auto px-4 pb-4 lg:flex-col lg:overflow-visible lg:px-3 lg:pb-0"
          >
            {NAV_ITEMS.map((item) => {
              const active = page === item.key
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => onNavigate(item.key)}
                  className={`min-w-max rounded-xl px-3.5 py-2.5 text-left transition lg:w-full ${
                    active
                      ? 'bg-indigo-600 text-white shadow-sm shadow-indigo-600/20'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="block text-sm font-semibold">{item.label}</span>
                  <span
                    className={`mt-0.5 hidden text-xs lg:block ${
                      active ? 'text-indigo-100' : 'text-slate-400'
                    }`}
                  >
                    {item.hint}
                  </span>
                </button>
              )
            })}
          </nav>

          <div className="mt-auto hidden border-t border-slate-100 p-5 lg:block">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Current student
            </p>
            {student ? (
              <div className="mt-2">
                <p className="truncate text-sm font-semibold text-slate-900">
                  {student.name || 'Student profile'}
                </p>
                <p className="truncate text-xs text-slate-500">{student.email}</p>
              </div>
            ) : (
              <div className="mt-2">
                <p className="text-sm font-medium text-slate-700">No profile loaded</p>
                <button
                  type="button"
                  onClick={() => onNavigate('profile')}
                  className="mt-2 text-sm font-semibold text-indigo-700 hover:text-indigo-800"
                >
                  Create or load profile
                </button>
              </div>
            )}
            <p className="mt-4 rounded-lg bg-slate-50 px-3 py-2 text-[11px] leading-4 text-slate-500">
              Login is deferred for the hackathon MVP. API keys stay on the
              backend.
            </p>
          </div>
        </aside>

        <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-9 lg:py-8">
          {children}
        </main>
      </div>
    </div>
  )
}

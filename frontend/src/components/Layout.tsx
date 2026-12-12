import type { ReactNode } from 'react'
import type { PageKey, Student } from '../types'

interface LayoutProps {
  page: PageKey
  onNavigate: (page: PageKey) => void
  student: Student | null
  onBackToLanding?: () => void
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

export default function Layout({
  page,
  onNavigate,
  student,
  onBackToLanding,
  children,
}: LayoutProps) {
  return (
    <div className="min-h-screen bg-[#FAF8F2] text-[#141414] flex flex-col lg:flex-row">
      <aside className="w-full lg:w-[250px] shrink-0 bg-white border-b lg:border-b-0 lg:border-r border-[#EAE8E1] p-5 flex flex-col justify-between lg:sticky lg:top-0 lg:h-screen">
        <div>
          <button
            type="button"
            onClick={onBackToLanding}
            className="text-left mb-7 group cursor-pointer"
          >
            <div className="text-[19px] font-bold tracking-tight text-[#141414] group-hover:opacity-75 transition-opacity">
              OpportunityAI
            </div>
            <div className="text-[11px] text-[#7A7A7A] mt-0.5">
              Discover. Match. Apply.
            </div>
          </button>

          <nav
            aria-label="Primary"
            className="flex lg:flex-col gap-1.5 overflow-x-auto pb-2 lg:pb-0"
          >
            {NAV_ITEMS.map((item) => {
              const active = page === item.key
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => onNavigate(item.key)}
                  className={`text-left px-3.5 py-2.5 rounded-xl transition-colors shrink-0 ${
                    active
                      ? 'bg-[#141414] text-white'
                      : 'hover:bg-[#FAF8F2] text-[#141414]'
                  }`}
                >
                  <div className="text-[13px] font-semibold leading-tight">
                    {item.label}
                  </div>
                  <div
                    className={`text-[11px] mt-0.5 ${
                      active ? 'text-white/70' : 'text-[#7A7A7A]'
                    }`}
                  >
                    {item.hint}
                  </div>
                </button>
              )
            })}
          </nav>
        </div>

        <div className="mt-auto hidden pt-5 border-t border-[#EAE8E1] lg:block">
          <div className="text-[10px] font-bold uppercase tracking-wider text-[#7A7A7A]">
            Current student
          </div>
          {student ? (
            <div className="mt-1.5">
              <div className="truncate text-[13px] font-semibold text-[#141414]">
                {student.name || 'Student profile'}
              </div>
              <div className="truncate text-[11px] text-[#7A7A7A]">{student.email}</div>
            </div>
          ) : (
            <div className="mt-1.5">
              <div className="text-[13px] font-medium text-[#141414]">No profile loaded</div>
              <button
                type="button"
                onClick={() => onNavigate('profile')}
                className="mt-1.5 text-[12px] font-semibold text-[#141414] underline underline-offset-2 hover:opacity-75"
              >
                Create or load profile
              </button>
            </div>
          )}
          <p className="mt-3 rounded-lg bg-[#FAF8F2] border border-[#EAE8E1] px-3 py-2 text-[11px] leading-4 text-[#7A7A7A]">
            Login is deferred for the hackathon MVP. API keys stay on the backend.
          </p>
        </div>
      </aside>

      <main className="min-w-0 flex-1 p-5 sm:p-8 lg:p-10 max-w-[1200px]">
        {children}
      </main>
    </div>
  )
}

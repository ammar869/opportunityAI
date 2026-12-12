import { useState } from 'react'

const SIDEBAR_ITEMS = [
  { id: 'dashboard', title: 'Dashboard', subtitle: 'Overview' },
  { id: 'profile', title: 'My Profile', subtitle: 'Student details' },
  { id: 'explore', title: 'Explore All', subtitle: 'Every opportunity' },
  { id: 'recommendations', title: 'AI Recommendations', subtitle: 'Eligible matches' },
  { id: 'saved', title: 'Saved', subtitle: 'Bookmarks' },
  { id: 'activity', title: 'Agent Activity', subtitle: 'Pipeline events' },
]

const RECOMMENDATIONS = [
  {
    title: 'Cambridge Scholarship',
    country: 'United Kingdom',
    countryBg: 'bg-white/80 text-[#141414]',
    funding: 'Full Tuition + Stipend',
    status: 'Awaiting Match',
    statusBg: 'bg-white/90 text-[#141414]',
    cardBg: 'bg-[#99D5FF]',
    image: '/assets/bali.jpg',
  },
  {
    title: 'AI Research Fellowship',
    country: 'United States',
    countryBg: 'bg-[#E9E4FF] text-[#4C3D99]',
    funding: 'Fully Funded',
    status: 'Eligible',
    statusBg: 'bg-[#D1FAE5] text-[#065F46]',
    cardBg: 'bg-[#F8F7F4]',
    image: '/assets/bg.jpg',
  },
  {
    title: 'Global Innovation Grant',
    country: 'Europe',
    countryBg: 'bg-[#E0F2FE] text-[#0369A1]',
    funding: '€15,000 Award',
    status: 'Saved',
    statusBg: 'bg-[#F3F4F6] text-[#374151]',
    cardBg: 'bg-[#F8F7F4]',
    image: '/assets/sprout.jpg',
  },
]

export default function Dashboard({ onBackToLanding }) {
  const [activeNav, setActiveNav] = useState('dashboard')
  const [scanDepth, setScanDepth] = useState('standard')
  const [isRunning, setIsRunning] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const handleRunDiscovery = () => {
    setIsRunning(true)
    setTimeout(() => setIsRunning(false), 1200)
  }

  return (
    <div className="min-h-screen bg-[#FAF8F2] text-[#141414] flex flex-col lg:flex-row">
      {/* LEFT SIDEBAR */}
      <aside className="w-full lg:w-[250px] shrink-0 bg-white border-b lg:border-b-0 lg:border-r border-[#EAE8E1] p-5 flex flex-col justify-between">
        <div>
          {/* Brand */}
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

          {/* Navigation */}
          <nav className="flex lg:flex-col gap-1.5 overflow-x-auto pb-2 lg:pb-0">
            {SIDEBAR_ITEMS.map((item) => {
              const isActive = activeNav === item.id
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveNav(item.id)}
                  className={`text-left px-3.5 py-2.5 rounded-xl transition-colors shrink-0 ${
                    isActive
                      ? 'bg-[#141414] text-white'
                      : 'hover:bg-[#FAF8F2] text-[#141414]'
                  }`}
                >
                  <div className="text-[13px] font-semibold leading-tight">
                    {item.title}
                  </div>
                  <div
                    className={`text-[11px] mt-0.5 ${
                      isActive ? 'text-white/70' : 'text-[#7A7A7A]'
                    }`}
                  >
                    {item.subtitle}
                  </div>
                </button>
              )
            })}
          </nav>
        </div>

        {/* Bottom Student Card */}
        <div className="hidden lg:block pt-6 mt-6 border-t border-[#EAE8E1]">
          <div className="text-[10px] font-semibold tracking-[0.08em] uppercase text-[#7A7A7A]">
            CURRENT STUDENT
          </div>
          <div className="text-[13px] font-semibold text-[#141414] mt-1.5">
            Ammar Hassan
          </div>
          <div className="text-[11px] text-[#7A7A7A] truncate">
            ammarhassan1131318@gmail.com
          </div>

          <div className="mt-4 p-3 rounded-xl bg-[#FAF8F2] border border-[#EAE8E1] text-[11px] leading-relaxed text-[#6B6B6B]">
            Login is deferred for the hackathon MVP. API keys stay on the
            backend.
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="flex-1 p-6 sm:p-8 lg:p-10 max-w-[1280px]">
        {/* Top Bar */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
          <div>
            <div className="text-[11px] font-semibold tracking-[0.08em] uppercase text-[#7A7A7A]">
              DASHBOARD
            </div>
            <h1 className="text-[28px] sm:text-[32px] font-bold tracking-[-0.02em] text-[#141414] mt-0.5">
              Welcome, Ammar Hassan
            </h1>
            <p className="text-[13px] text-[#6B6B6B] mt-1">
              A live view of discovered opportunities, personalized eligibility,
              and the discovery agent&apos;s real activity.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <div className="relative">
              <svg
                className="w-4 h-4 text-[#7A7A7A] absolute left-3.5 top-1/2 -translate-y-1/2"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <circle cx="11" cy="11" r="7" />
                <line x1="20" y1="20" x2="16.65" y2="16.65" />
              </svg>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search opportunities..."
                className="pl-9 pr-4 py-2 w-[220px] sm:w-[250px] rounded-xl bg-white border border-[#EAE8E1] text-[13px] text-[#141414] placeholder:text-[#9A9A9A] focus:outline-none focus:border-[#141414]"
              />
            </div>

            <button
              type="button"
              aria-label="Notifications"
              className="w-9 h-9 rounded-full bg-[#141414] text-white flex items-center justify-center shrink-0"
            >
              <svg
                className="w-4 h-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                <path d="M13.73 21a2 2 0 0 1-3.46 0" />
              </svg>
            </button>

            <div className="w-9 h-9 rounded-full overflow-hidden border border-[#EAE8E1] shrink-0">
              <img
                src="/assets/bg.jpg"
                alt="Ammar Hassan"
                className="w-full h-full object-cover"
              />
            </div>
          </div>
        </div>

        {/* 4 STAT CARDS */}
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-2xl p-5 border border-[#EAE8E1]">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold tracking-[0.06em] uppercase text-[#7A7A7A]">
                TOTAL DISCOVERED
              </span>
              <span className="w-7 h-7 rounded-lg bg-[#FEF3C7] text-[#B45309] flex items-center justify-center text-xs">
                🎓
              </span>
            </div>
            <div className="text-[30px] font-bold text-[#141414] mt-2">5</div>
            <p className="text-[11.5px] text-[#7A7A7A] mt-1">
              Every stored opportunity, regardless of eligibility.
            </p>
          </div>

          <div className="bg-white rounded-2xl p-5 border border-[#EAE8E1]">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold tracking-[0.06em] uppercase text-[#7A7A7A]">
                ELIGIBLE FOR YOU
              </span>
              <span className="w-7 h-7 rounded-lg bg-[#E0F2FE] text-[#0369A1] flex items-center justify-center text-xs">
                ✓
              </span>
            </div>
            <div className="text-[30px] font-bold text-[#141414] mt-2">0</div>
            <p className="text-[11.5px] text-[#7A7A7A] mt-1">
              Deterministic mandatory requirements passed.
            </p>
          </div>

          <div className="bg-white rounded-2xl p-5 border border-[#EAE8E1]">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold tracking-[0.06em] uppercase text-[#7A7A7A]">
                UPCOMING DEADLINES
              </span>
              <span className="w-7 h-7 rounded-lg bg-[#EDE9FE] text-[#6D28D9] flex items-center justify-center text-xs">
                📅
              </span>
            </div>
            <div className="text-[30px] font-bold text-[#141414] mt-2">3</div>
            <p className="text-[11.5px] text-[#7A7A7A] mt-1">
              Active opportunities with a future deadline.
            </p>
          </div>

          <div className="bg-white rounded-2xl p-5 border border-[#EAE8E1]">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold tracking-[0.06em] uppercase text-[#7A7A7A]">
                SAVED
              </span>
              <span className="w-7 h-7 rounded-lg bg-[#D1FAE5] text-[#047857] flex items-center justify-center text-xs">
                🔖
              </span>
            </div>
            <div className="text-[30px] font-bold text-[#141414] mt-2">0</div>
            <p className="text-[11.5px] text-[#7A7A7A] mt-1">
              Your bookmarked opportunities.
            </p>
          </div>
        </div>

        {/* MAIN 2-COLUMN GRID */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* LEFT: Top recommendations */}
          <div className="lg:col-span-8 bg-white rounded-2xl p-6 border border-[#EAE8E1] flex flex-col justify-between">
            <div>
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
                <div>
                  <h2 className="text-[17px] font-bold text-[#141414]">
                    Top recommendations
                  </h2>
                  <p className="text-[12px] text-[#7A7A7A] mt-0.5">
                    Eligible matches ranked by relevance score.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setActiveNav('recommendations')}
                  className="px-4 py-2 rounded-xl bg-[#FAD02C] hover:bg-[#f2c518] text-[#141414] text-[12.5px] font-semibold transition-colors self-start sm:self-auto"
                >
                  View recommendations
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {RECOMMENDATIONS.map((rec) => (
                  <div
                    key={rec.title}
                    className={`${rec.cardBg} rounded-2xl p-3 flex flex-col justify-between border border-[#EAE8E1]/60`}
                  >
                    <div>
                      <div className="h-[115px] rounded-xl overflow-hidden mb-3">
                        <img
                          src={rec.image}
                          alt={rec.title}
                          className="w-full h-full object-cover"
                        />
                      </div>
                      <h3 className="text-[14px] font-bold text-[#141414] leading-snug">
                        {rec.title}
                      </h3>
                      <span
                        className={`inline-block mt-2 px-2.5 py-0.5 rounded-full text-[11px] font-medium ${rec.countryBg}`}
                      >
                        {rec.country}
                      </span>
                      <p className="text-[12px] text-[#141414]/80 mt-2">
                        {rec.funding}
                      </p>
                    </div>

                    <div className="mt-3 pt-1">
                      <span
                        className={`inline-block px-2.5 py-0.5 rounded-md text-[11px] font-semibold ${rec.statusBg}`}
                      >
                        {rec.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="mt-5 p-3.5 rounded-xl bg-[#FAF8F2] border border-[#EAE8E1] text-[12px] text-[#6B6B6B]">
              No stored eligible matches yet. Open Recommendations and generate
              matches against the currently stored opportunities.
            </div>
          </div>

          {/* RIGHT: Quick discovery + Upcoming deadlines */}
          <div className="lg:col-span-4 flex flex-col gap-6">
            <div className="bg-white rounded-2xl p-6 border border-[#EAE8E1]">
              <h2 className="text-[17px] font-bold text-[#141414]">
                Quick discovery
              </h2>
              <p className="text-[12px] text-[#7A7A7A] mt-1 leading-relaxed">
                Generate queries from your profile, then run search, scraping,
                extraction, validation, and storage through the backend.
              </p>

              <div className="mt-4">
                <label className="block text-[10.5px] font-semibold tracking-[0.06em] uppercase text-[#7A7A7A] mb-1.5">
                  SCAN DEPTH
                </label>
                <select
                  value={scanDepth}
                  onChange={(e) => setScanDepth(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-[#FAF8F2] border border-[#EAE8E1] text-[12.5px] text-[#141414] focus:outline-none focus:border-[#141414]"
                >
                  <option value="quick">Quick scan (fast)</option>
                  <option value="standard">Standard scan (balanced)</option>
                  <option value="deep">Deep scan (exhaustive)</option>
                </select>
              </div>

              <button
                type="button"
                onClick={handleRunDiscovery}
                className="mt-4 w-full py-2.5 rounded-xl bg-[#141414] hover:bg-[#141414]/90 text-white text-[13px] font-semibold transition-colors"
              >
                {isRunning ? 'Running discovery...' : 'Run discovery for my profile'}
              </button>

              <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                <div className="py-1.5 px-2 rounded-lg bg-[#FAF8F2] border border-[#EAE8E1] text-[10.5px] text-[#555555]">
                  Olostep Search
                </div>
                <div className="py-1.5 px-2 rounded-lg bg-[#FAF8F2] border border-[#EAE8E1] text-[10.5px] text-[#555555]">
                  Olostep Scrape
                </div>
                <div className="py-1.5 px-2 rounded-lg bg-[#FAF8F2] border border-[#EAE8E1] text-[10.5px] text-[#555555]">
                  Groq Extract
                </div>
              </div>
            </div>

            <div className="bg-white rounded-2xl p-6 border border-[#EAE8E1]">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-[16px] font-bold text-[#141414]">
                  Upcoming deadlines
                </h2>
                <button
                  type="button"
                  onClick={() => setActiveNav('explore')}
                  className="text-[12px] font-medium text-[#555555] hover:text-[#141414]"
                >
                  Explore all
                </button>
              </div>

              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl overflow-hidden shrink-0 bg-[#FAF8F2]">
                    <img
                      src="/assets/bali.jpg"
                      alt="Gates Cambridge"
                      className="w-full h-full object-cover"
                    />
                  </div>
                  <div className="text-[13px] font-semibold text-[#141414] leading-snug">
                    Gates Cambridge (international round)
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="text-[12px] font-semibold text-[#141414]">
                    6 Jan 2027
                  </div>
                  <span className="inline-block mt-0.5 px-2 py-0.5 rounded-full bg-[#FEF3C7] text-[#B45309] text-[10px] font-medium">
                    Deadline
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

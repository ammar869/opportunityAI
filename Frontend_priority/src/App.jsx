import { useState } from 'react'
import Dashboard from './Dashboard.jsx'

const STORIES = [
  {
    category: 'SCHOLARSHIPS',
    color: '#99D5FF',
    time: 'Verified · Jan 15, 2027',
    title: 'Hertie School Data for Good Scholarship 2027',
    image: '/assets/sprout.jpg',
  },
  {
    category: 'FELLOWSHIPS',
    color: '#B8A9FF',
    time: 'Verified · 12 min ago',
    title: 'AI Policy & Research Fellowship — Europe',
    image: '/assets/bg.jpg',
  },
  {
    category: 'GRANTS',
    color: '#B7F0AD',
    time: 'Verified · Full Funding',
    title: 'Open-Source Student Builder Grant 2026',
    image: '/assets/bali.jpg',
  },
  {
    category: 'INTERNSHIPS',
    color: '#FFA8D5',
    time: 'Verified · Stipend',
    title: 'Machine Learning Summer Research Internship',
    image: '/assets/sprout.jpg',
  },
]

const NAV_LINKS = [
  { label: 'Dashboard', href: '#dashboard', active: true },
  { label: 'Explore', href: '#opportunities', active: false },
  { label: 'Matches', href: '#overview', active: false },
  { label: 'Activity', href: '#overview', active: false },
]

const FOCUS_TAGS = ['#SCHOLARSHIPS', '#ELIGIBILITY', '#GLOBALOPPS']

const CLOUD_PATH =
  'M24 22C12 22 4 30 6 41C2 50 9 62 22 61C31 69 49 70 61 63C74 71 96 71 110 63C124 71 146 70 159 62C173 68 193 65 201 54C214 51 218 37 209 27C214 16 203 6 189 10C178 2 158 3 147 11C134 3 112 3 99 11C85 3 63 4 51 12C39 7 25 12 24 22Z'

const HIGHLIGHTS = [
  {
    title: 'More Than Just A\nSearch Engine',
    subtitle: 'Olostep Search + Scrape + Groq Extraction',
    image: '/assets/bali.jpg',
  },
  {
    title: 'Deterministic\nEligibility',
    subtitle: 'Pure Python Rules, Never Guessed',
    image: '/assets/bg.jpg',
  },
  {
    title: 'Personalized\nRelevance Score',
    subtitle: 'Field, Degree, Country, Skills & Funding',
    image: '/assets/sprout.jpg',
  },
]

const FEATURES = ['Evidence-Backed', 'Deterministic Eligibility', 'Zero Hallucinations']

const SYSTEM_META = [
  { label: 'Engine', value: 'Olostep + Groq' },
  { label: 'Database', value: 'Supabase PostgreSQL' },
  { label: 'Matching', value: '0–100 Deterministic' },
]

const OPPORTUNITIES = [
  {
    id: 1,
    location: 'Berlin, Germany',
    title: 'Hertie School Data for Good Scholarship 2027',
    deadline: 'Jan 15, 2027',
    funding: 'Full Tuition',
    match: '94%',
    reviews: 'Verified',
    image: '/assets/bg.jpg',
    hasDots: true,
    bestSeller: true,
    eligible: true,
  },
  {
    id: 2,
    location: 'Munich, Germany',
    title: 'DAAD Research Grants for Doctoral Candidates',
    deadline: 'Oct 15, 2026',
    funding: '€1,300/mo',
    match: '91%',
    reviews: 'Verified',
    image: '/assets/bali.jpg',
    hasDots: false,
    bestSeller: true,
    eligible: true,
  },
  {
    id: 3,
    location: 'Brussels, Belgium',
    title: 'Erasmus Mundus Joint Master Scholarship',
    deadline: 'Jan 30, 2027',
    funding: 'Full Funding',
    match: '89%',
    reviews: 'Verified',
    image: '/assets/sprout.jpg',
    hasDots: false,
    bestSeller: false,
    eligible: true,
  },
  {
    id: 4,
    location: 'Zurich, Switzerland',
    title: 'ETH Zurich Excellence Scholarship & Opportunity',
    deadline: 'Dec 15, 2026',
    funding: 'CHF 12,000',
    match: '87%',
    reviews: 'Verified',
    image: '/assets/bg.jpg',
    hasDots: false,
    bestSeller: false,
    eligible: false,
  },
  {
    id: 5,
    location: 'London, United Kingdom',
    title: 'Chevening Global Masters Scholarship 2026',
    deadline: 'Nov 04, 2026',
    funding: 'Full Funding',
    match: '92%',
    reviews: 'Verified',
    image: '/assets/bali.jpg',
    hasDots: false,
    bestSeller: false,
    eligible: true,
  },
  {
    id: 6,
    location: 'Cambridge, United Kingdom',
    title: 'Gates Cambridge Postgraduate Fellowship',
    deadline: 'Dec 03, 2026',
    funding: 'Full Funding',
    match: '88%',
    reviews: 'Verified',
    image: '/assets/sprout.jpg',
    hasDots: false,
    bestSeller: false,
    eligible: true,
  },
  {
    id: 7,
    location: 'Tokyo, Japan',
    title: 'MEXT Research Student Scholarship Program',
    deadline: 'May 20, 2026',
    funding: '¥144,000/mo',
    match: '85%',
    reviews: 'Verified',
    image: '/assets/bg.jpg',
    hasDots: false,
    bestSeller: false,
    eligible: true,
  },
  {
    id: 8,
    location: 'Remote / Global',
    title: 'Google DeepMind AI Research Student Grant',
    deadline: 'Mar 01, 2027',
    funding: '$15,000',
    match: '95%',
    reviews: 'Verified',
    image: '/assets/bali.jpg',
    hasDots: false,
    bestSeller: true,
    eligible: true,
  },
]

const POPULAR_FIELDS = [
  ['Computer Science', 'Data Science', 'AI & ML', 'Cybersecurity', 'Software Eng'],
  ['Public Policy', 'Economics', 'Law & Ethics', 'International Rel', 'Sustainability'],
  ['Biotech', 'Bioinformatics', 'Neuroscience', 'Climate Science', 'Clean Energy'],
  ['Mechanical Eng', 'Robotics', 'Aerospace', 'Electrical Eng', 'Materials'],
  ['Design & HCI', 'Digital Media', 'Architecture', 'Urban Planning', 'Fine Arts'],
  ['Entrepreneurship', 'FinTech', 'Product Mgmt', 'Social Impact', 'Venture'],
  ['Mathematics', 'Physics', 'Statistics', 'Quantum Comp', 'Chemistry'],
]

const TOP_COUNTRIES = [
  ['Germany', 'United Kingdom', 'United States', 'Canada', 'Australia'],
  ['Switzerland', 'Netherlands', 'Sweden', 'Denmark', 'Norway'],
  ['France', 'Belgium', 'Austria', 'Italy', 'Spain'],
  ['Japan', 'Singapore', 'South Korea', 'Taiwan', 'Hong Kong'],
  ['Finland', 'Ireland', 'New Zealand', 'Portugal', 'Poland'],
  ['Remote / Global', 'EU-Wide', 'Nordic Region', 'Asia-Pacific', 'North America'],
  ['Bachelor', 'Master', 'PhD / Doctoral', 'Postdoc', 'Undergraduate'],
]

const FOOTER_LINKS = [
  'Dashboard',
  'My Profile',
  'Explore',
  'AI Matches',
  'Agent Activity',
]

export default function App() {
  const [currentIndex, setCurrentIndex] = useState(0)
  const [isAnimating, setIsAnimating] = useState(false)
  const [slideIndex, setSlideIndex] = useState(0)
  const [likedOpps, setLikedOpps] = useState({})
  const [view, setView] = useState('landing')

  if (view === 'dashboard') {
    return <Dashboard onBackToLanding={() => setView('landing')} />
  }

  const toggleLike = (id) =>
    setLikedOpps((prev) => ({ ...prev, [id]: !prev[id] }))

  const activeStory = STORIES[currentIndex]
  const currentSlide = HIGHLIGHTS[slideIndex]

  const selectCategory = (index) => {
    const nextIndex = (index + STORIES.length) % STORIES.length
    setIsAnimating(true)
    setTimeout(() => {
      setCurrentIndex(nextIndex)
      setIsAnimating(false)
    }, 120)
  }

  const handleNext = () => selectCategory(currentIndex + 1)

  const prevSlide = () =>
    setSlideIndex((prev) => (prev - 1 + HIGHLIGHTS.length) % HIGHLIGHTS.length)
  const nextSlide = () =>
    setSlideIndex((prev) => (prev + 1) % HIGHLIGHTS.length)

  return (
    <div className="text-[#141414] overflow-x-hidden">
      {/* SECTION 1: OPPORTUNITYAI NAVBAR + HERO */}
      <div
        id="dashboard"
        className="hero-bg min-h-screen flex flex-col justify-between selection:bg-[#99D5FF] selection:text-[#141414]"
      >
        {/* TOP NAVBAR */}
        <header className="w-full px-6 sm:px-8 lg:px-14 pt-6 pb-2 flex items-center justify-between gap-4 relative z-50">
          <div className="flex items-center">
            <a
              href="#dashboard"
              className="inline-flex items-center justify-center bg-[#141414] text-[#FAF8F2] rounded-sm px-2 py-1.5 -rotate-3 shadow-sm hover:rotate-0 transition-transform duration-200"
              aria-label="OpportunityAI Home"
            >
              <div className="flex flex-col leading-none items-start">
                <span className="font-sans text-[10px] font-semibold tracking-tight lowercase leading-[0.95]">
                  opp
                </span>
                <span className="font-display text-[15px] font-extrabold tracking-tight uppercase leading-[0.88]">
                  AI
                </span>
              </div>
            </a>
            <span className="ml-4 font-display text-[13px] font-bold tracking-[0.02em] uppercase text-[#141414] hidden sm:inline-block">
              HACKATHON MVP · 2026
            </span>
          </div>

          <nav
            aria-label="Primary Navigation"
            className="hidden md:flex items-center bg-[#141414] text-white rounded-full px-6 py-2.5 gap-6 shadow-sm"
          >
            {NAV_LINKS.map((item) => (
              <a
                key={item.label}
                href={item.href}
                onClick={(e) => {
                  if (item.label === 'Dashboard') {
                    e.preventDefault()
                    setView('dashboard')
                  }
                }}
                className={`text-[13px] font-medium hover:text-[#FAD02C] transition-colors ${
                  item.active ? 'text-white' : 'text-white/90'
                }`}
              >
                {item.label}
              </a>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <button
              type="button"
              aria-label="Search opportunities"
              className="w-9 h-9 rounded-full bg-[#141414] text-white flex items-center justify-center hover:bg-[#141414]/85 transition-colors"
            >
              <svg
                className="w-4 h-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="11" cy="11" r="7" />
                <line x1="20" y1="20" x2="16.65" y2="16.65" />
              </svg>
            </button>
            <button
              type="button"
              aria-label="Student Profile"
              className="w-9 h-9 rounded-full bg-[#141414] text-white flex items-center justify-center hover:bg-[#141414]/85 transition-colors"
            >
              <svg
                className="w-4 h-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="12" cy="7" r="4" />
              </svg>
            </button>
          </div>
        </header>

        {/* Mobile Pill Nav */}
        <div className="flex md:hidden justify-center px-6 pt-3">
          <nav
            aria-label="Mobile Navigation"
            className="flex items-center bg-[#141414] text-white rounded-full px-5 py-2 gap-4 text-[12px] font-medium"
          >
            {NAV_LINKS.map((item) => (
              <a key={item.label} href={item.href} className="hover:text-[#FAD02C]">
                {item.label}
              </a>
            ))}
          </nav>
        </div>

        {/* HERO SECTION */}
        <main className="flex-1 w-full px-6 sm:px-8 lg:px-14 py-8 lg:py-0 flex items-center">
          <div className="w-full grid grid-cols-1 lg:grid-cols-12 items-center gap-12 lg:gap-6">
            {/* LEFT COLUMN */}
            <div className="lg:col-span-4 flex flex-col items-start justify-center z-20">
              <h1 className="font-display-tight text-[#141414] text-[clamp(4.5rem,8vw,7.5rem)] select-none">
                FIND
                <br />
                YOURS
              </h1>
              <a
                href="#opportunities"
                className="mt-6 inline-flex items-center gap-3 bg-[#FAD02C] hover:bg-[#f2c518] rounded-full pl-5 pr-1.5 py-1.5 transition-transform duration-200 hover:scale-[1.02] active:scale-[0.98] shadow-sm"
              >
                <span className="text-[14px] font-medium text-[#141414]">
                  Explore opportunities
                </span>
                <span className="w-8 h-8 rounded-full bg-[#141414] text-white flex items-center justify-center text-sm leading-none">
                  →
                </span>
              </a>
            </div>

            {/* CENTER COLUMN: Interactive Fanned Card Deck */}
            <div className="lg:col-span-5 flex items-center justify-center py-6 lg:py-0">
              <div className="relative w-[310px] sm:w-[345px] h-[425px] sm:h-[440px]">
                <div
                  onClick={handleNext}
                  className="deck-card absolute inset-0 rounded-2xl bg-[#FFA8D5] rotate-[10deg] translate-x-7 translate-y-2 z-0 shadow-md cursor-pointer"
                  title="Switch opportunity"
                />
                <div
                  onClick={handleNext}
                  className="deck-card absolute inset-0 rounded-2xl bg-[#FFA8D5] rotate-[-16deg] -translate-x-10 translate-y-2 z-10 shadow-md cursor-pointer"
                  title="Switch opportunity"
                />
                <div
                  onClick={handleNext}
                  className="deck-card absolute inset-0 rounded-2xl bg-[#B7F0AD] rotate-[-10deg] -translate-x-6 translate-y-1 z-20 shadow-md cursor-pointer"
                  title="Switch opportunity"
                />
                <div
                  onClick={handleNext}
                  className="deck-card absolute inset-0 rounded-2xl bg-[#B8A9FF] rotate-[-5deg] -translate-x-3 z-30 shadow-lg cursor-pointer"
                  title="Switch opportunity"
                />

                <article
                  style={{
                    backgroundColor: activeStory.color,
                    transform: isAnimating
                      ? 'scale(0.97) rotate(1.5deg)'
                      : 'scale(1) rotate(0deg)',
                  }}
                  className="deck-card relative w-full h-full rounded-2xl p-3.5 shadow-xl z-40 flex flex-col justify-between"
                >
                  <div className="h-[250px] w-full rounded-xl overflow-hidden bg-[#141414]/10">
                    <img
                      src={activeStory.image}
                      alt={activeStory.title}
                      className="w-full h-full object-cover object-center"
                    />
                  </div>

                  <div className="flex flex-col justify-between flex-1 pt-3 px-1 pb-1.5">
                    <span className="text-[12px] font-medium text-[#141414]/75">
                      {activeStory.time}
                    </span>

                    <div className="mt-1.5 flex items-end justify-between gap-3">
                      <h2 className="text-[20px] font-bold leading-snug text-[#141414] tracking-[-0.01em]">
                        {activeStory.title}
                      </h2>
                      <button
                        type="button"
                        onClick={handleNext}
                        aria-label="Next opportunity"
                        className="w-9 h-9 rounded-full bg-[#141414] text-white shrink-0 flex items-center justify-center hover:scale-105 transition-transform text-sm"
                      >
                        →
                      </button>
                    </div>
                  </div>
                </article>
              </div>
            </div>

            {/* RIGHT COLUMN: Category Selector */}
            <div className="lg:col-span-3 flex flex-col items-start lg:items-end justify-center">
              <div className="flex flex-col items-start lg:items-end gap-0.5 select-none">
                {STORIES.map((story, idx) => {
                  const isActive = idx === currentIndex
                  return (
                    <button
                      key={story.category}
                      type="button"
                      onClick={() => selectCategory(idx)}
                      className={`category-btn relative px-3 py-0.5 font-display-tight text-[clamp(2.4rem,3.8vw,3.6rem)] leading-[0.95] cursor-pointer ${
                        isActive
                          ? 'text-[#141414]'
                          : 'text-[#CFCBC2] hover:text-[#141414]/65'
                      }`}
                    >
                      <svg
                        className={`cloud-highlight pointer-events-none absolute -inset-x-3 -inset-y-1 w-[calc(100%+24px)] h-[calc(100%+8px)] -z-10 ${
                          isActive
                            ? 'opacity-100 scale-100'
                            : 'opacity-0 scale-90'
                        }`}
                        viewBox="0 0 220 76"
                        fill="none"
                        preserveAspectRatio="none"
                        aria-hidden="true"
                      >
                        <path d={CLOUD_PATH} fill={story.color} />
                      </svg>
                      <span className="relative z-10">{story.category}</span>
                    </button>
                  )
                })}
              </div>
            </div>
          </div>
        </main>

        {/* HERO FOOTER STRIP */}
        <footer className="w-full px-6 sm:px-8 lg:px-14 pb-8 pt-4 flex flex-col sm:flex-row justify-between items-start sm:items-end gap-6">
          <div>
            <p className="text-[11px] text-[#141414]/70 mb-1.5">In focus</p>
            <div className="flex flex-wrap items-center gap-3 font-display text-[13px] font-bold tracking-tight uppercase underline underline-offset-4 text-[#141414]">
              {FOCUS_TAGS.map((tag) => (
                <a
                  key={tag}
                  href="#opportunities"
                  className="hover:opacity-70 transition-opacity"
                >
                  {tag}
                </a>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="font-display text-[13px] font-bold uppercase tracking-tight text-[#141414]">
              JOIN US
            </span>
            <div className="flex items-center gap-2">
              <a
                href="#youtube"
                aria-label="YouTube"
                className="w-8 h-8 rounded-full bg-[#141414] text-white flex items-center justify-center hover:scale-105 transition-transform"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31.3 31.3 0 0 0 0 12a31.3 31.3 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31.3 31.3 0 0 0 24 12a31.3 31.3 0 0 0-.5-5.8zM9.6 15.6V8.4l6.3 3.6-6.3 3.6z" />
                </svg>
              </a>
              <a
                href="#tiktok"
                aria-label="TikTok"
                className="w-8 h-8 rounded-full bg-[#141414] text-white flex items-center justify-center hover:scale-105 transition-transform"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-2.88 2.5 2.89 2.89 0 0 1-2.89-2.89 2.89 2.89 0 0 1 2.89-2.89c.28 0 .54.04.79.1V9.01a6.33 6.33 0 0 0-.79-.05 6.34 6.34 0 0 0-6.34 6.34 6.34 6.34 0 0 0 6.34 6.34 6.34 6.34 0 0 0 6.33-6.34V8.69a8.18 8.18 0 0 0 4.78 1.52V6.76a4.85 4.85 0 0 1-1.01-.07z" />
                </svg>
              </a>
              <a
                href="#x"
                aria-label="X"
                className="w-8 h-8 rounded-full bg-[#141414] text-white flex items-center justify-center hover:scale-105 transition-transform"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
                </svg>
              </a>
              <a
                href="#instagram"
                aria-label="Instagram"
                className="w-8 h-8 rounded-full bg-[#141414] text-white flex items-center justify-center hover:scale-105 transition-transform"
              >
                <svg
                  className="w-3.5 h-3.5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <rect x="2" y="2" width="20" height="20" rx="5" ry="5" />
                  <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
                  <line x1="17.5" y1="6.5" x2="17.51" y2="6.5" />
                </svg>
              </a>
              <a
                href="#linkedin"
                aria-label="LinkedIn"
                className="w-8 h-8 rounded-full bg-[#141414] text-white flex items-center justify-center hover:scale-105 transition-transform"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z" />
                  <rect x="2" y="9" width="4" height="12" />
                  <circle cx="4" cy="4" r="2" />
                </svg>
              </a>
            </div>
          </div>
        </footer>
      </div>

      {/* SECTION 2: OPPORTUNITYAI OVERVIEW */}
      <section
        id="overview"
        className="w-full bg-[#F6F6F4] text-[#141414] flex items-center justify-center px-6 sm:px-10 lg:px-16 py-16 lg:py-24"
      >
        <div className="w-full max-w-[1220px] grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-8 items-stretch">
          {/* LEFT COLUMN */}
          <div className="lg:col-span-4 flex flex-col justify-between py-2">
            <div>
              <div className="flex items-center gap-2 mb-7">
                <svg
                  className="w-3.5 h-3.5 text-[#9EE02C]"
                  viewBox="0 0 24 24"
                  fill="currentColor"
                  aria-hidden="true"
                >
                  <path d="M12 1.5l2.6 5.8 6.2.7-4.6 4.3 1.3 6.2L12 15.4l-5.5 3.1 1.3-6.2L3.2 8l6.2-.7L12 1.5z" />
                </svg>
                <span className="text-[11px] font-medium tracking-[0.08em] uppercase text-[#555555]">
                  OVERVIEW
                </span>
              </div>

              <h2 className="text-[36px] sm:text-[42px] font-normal leading-[1.14] tracking-[-0.02em] text-[#141414]">
                Discover Verified
                <br />
                Opportunities Tailored
                <br />
                To Your Profile - <span className="text-[#9E9E9E]">AI</span>
              </h2>

              <div className="flex flex-wrap items-center gap-4 mt-7">
                {FEATURES.map((item) => (
                  <div
                    key={item}
                    className="flex items-center gap-1.5 text-[12px] text-[#4A4A4A]"
                  >
                    <svg
                      className="w-3.5 h-3.5 text-[#7A7A7A]"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                    <span>{item}</span>
                  </div>
                ))}
              </div>

              <p className="mt-6 text-[13px] leading-[1.65] text-[#7A7A7A] max-w-[340px]">
                OpportunityAI Combines Olostep Search &amp; Scrape With Groq
                Structured Extraction To Discover Official Scholarships, Grants,
                And Fellowships. Every Listing Keeps Its Source URL, Verbatim
                Evidence, And Deterministic Eligibility Verdict.
              </p>
            </div>

            <div className="mt-10 lg:mt-0 pt-6">
              <a
                href="#opportunities"
                className="inline-flex items-center gap-3 group"
              >
                <span className="text-[15px] font-medium text-[#141414]">
                  Run Discovery
                </span>
                <span className="w-8 h-8 rounded-full bg-[#EBEBE9] group-hover:bg-[#E0E0DD] flex items-center justify-center transition-colors text-[#141414] text-sm">
                  ↗
                </span>
              </a>
            </div>
          </div>

          {/* CENTER COLUMN: Tall Rounded Photo Card */}
          <div className="lg:col-span-4 flex items-stretch">
            <div className="relative w-full min-h-[460px] lg:min-h-[510px] rounded-[24px] overflow-hidden shadow-sm bg-[#141414]/10">
              <img
                src={currentSlide.image}
                alt="OpportunityAI pipeline highlight"
                className="absolute inset-0 w-full h-full object-cover object-center transition-all duration-500"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/15 to-transparent" />

              <div className="relative z-10 flex items-center justify-between p-4">
                <span className="px-3.5 py-1.5 rounded-full bg-white/20 backdrop-blur-md text-white text-[12px] font-medium">
                  Core Pipeline
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={prevSlide}
                    aria-label="Previous highlight"
                    className="w-8 h-8 rounded-full bg-white/20 backdrop-blur-md hover:bg-white/30 text-white flex items-center justify-center transition-colors text-sm"
                  >
                    ‹
                  </button>
                  <button
                    type="button"
                    onClick={nextSlide}
                    aria-label="Next highlight"
                    className="w-8 h-8 rounded-full bg-white/20 backdrop-blur-md hover:bg-white/30 text-white flex items-center justify-center transition-colors text-sm"
                  >
                    ›
                  </button>
                </div>
              </div>

              <div className="absolute bottom-0 left-0 right-0 z-10 p-6">
                <h3 className="text-[24px] sm:text-[26px] font-normal leading-[1.2] text-white whitespace-pre-line">
                  {currentSlide.title}
                </h3>
                <p className="mt-2 text-[12px] text-white/80">
                  {currentSlide.subtitle}
                </p>
              </div>
            </div>
          </div>

          {/* RIGHT COLUMN: Metadata + Story Card */}
          <div className="lg:col-span-4 flex flex-col justify-between gap-6">
            <div className="flex flex-col">
              {SYSTEM_META.map((row) => (
                <div
                  key={row.label}
                  className="flex items-center justify-between py-3.5 border-b border-[#E5E5E3] text-[13px]"
                >
                  <span className="text-[#8A8A8A]">{row.label}</span>
                  <span className="font-medium text-[#141414]">{row.value}</span>
                </div>
              ))}
            </div>

            <div className="bg-white rounded-[22px] p-6 shadow-[0_2px_12px_rgba(0,0,0,0.03)] flex flex-col justify-between flex-1">
              <div>
                <div className="w-11 h-11 rounded-full overflow-hidden mb-6 bg-[#141414]/10">
                  <img
                    src="/assets/bg.jpg"
                    alt="Student profile avatar"
                    className="w-full h-full object-cover"
                  />
                </div>

                <h3 className="text-[17px] font-medium leading-[1.35] text-[#141414]">
                  Some opportunities are hidden behind cluttered pages. We surface them with proof.
                </h3>

                <p className="mt-3 text-[12px] leading-[1.6] text-[#8A8A8A]">
                  Every opportunity stores its official source URL, verbatim
                  evidence quotes, and last-verified timestamp.
                </p>
              </div>

              <div className="mt-8 pt-2 flex items-center justify-between">
                <a
                  href="#opportunities"
                  className="text-[13px] font-medium text-[#141414] hover:opacity-75 transition-opacity"
                >
                  View Agent Activity
                </a>
                <a
                  href="#opportunities"
                  aria-label="View Agent Activity"
                  className="w-8 h-8 rounded-full bg-[#F2F2F0] hover:bg-[#E6E6E3] flex items-center justify-center transition-colors text-[#141414] text-sm"
                >
                  ↗
                </a>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 3: ALL DISCOVERED OPPORTUNITIES GRID */}
      <section
        id="opportunities"
        className="w-full bg-white text-[#141414] px-6 sm:px-10 lg:px-16 py-16"
      >
        <div className="w-full max-w-[1220px] mx-auto">
          <h2 className="text-[22px] sm:text-[26px] font-bold tracking-[-0.01em] text-[#141414]">
            All Discovered Opportunities in 2026
          </h2>

          <div className="flex items-center justify-between mt-3 mb-6 text-[13px]">
            <span className="font-semibold text-[#141414]">
              1,000+ verified listings
            </span>
            <button
              type="button"
              className="inline-flex items-center gap-1.5 text-[#555555] hover:text-[#141414] transition-colors"
            >
              <span>Sort by:</span>
              <span className="font-semibold text-[#141414]">Relevance</span>
              <svg
                className="w-3.5 h-3.5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-5 gap-y-8">
            {OPPORTUNITIES.map((opp) => {
              const isLiked = Boolean(likedOpps[opp.id])
              return (
                <article key={opp.id} className="group flex flex-col">
                  <div className="relative aspect-[4/3.5] w-full rounded-xl overflow-hidden bg-[#F3F4F6]">
                    <img
                      src={opp.image}
                      alt={opp.title}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />

                    {opp.bestSeller && (
                      <span className="absolute top-2.5 left-2.5 bg-[#10B981] text-white text-[11px] font-semibold px-2.5 py-0.5 rounded-md shadow-sm">
                        Top Match
                      </span>
                    )}

                    <button
                      type="button"
                      onClick={() => toggleLike(opp.id)}
                      aria-label="Save opportunity"
                      className="absolute top-2.5 right-2.5 w-8 h-8 rounded-full bg-white/95 hover:bg-white shadow-sm flex items-center justify-center transition-transform active:scale-95"
                    >
                      <svg
                        className={`w-4 h-4 ${
                          isLiked
                            ? 'fill-[#EF4444] stroke-[#EF4444]'
                            : 'fill-none stroke-[#141414]'
                        }`}
                        viewBox="0 0 24 24"
                        strokeWidth="1.8"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
                      </svg>
                    </button>

                    {opp.hasDots && (
                      <div className="absolute bottom-2.5 left-1/2 -translate-x-1/2 flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-white" />
                        <span className="w-1.5 h-1.5 rounded-full bg-white/60" />
                        <span className="w-1.5 h-1.5 rounded-full bg-white/60" />
                        <span className="w-1.5 h-1.5 rounded-full bg-white/60" />
                      </div>
                    )}
                  </div>

                  <div className="mt-2.5 flex items-center gap-1.5 text-[11.5px] text-[#6B7280]">
                    <svg
                      className="w-3.5 h-3.5 shrink-0"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.8"
                    >
                      <circle cx="12" cy="12" r="10" />
                      <line x1="2" y1="12" x2="22" y2="12" />
                      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
                    </svg>
                    <span>{opp.location}</span>
                  </div>

                  <h3 className="mt-1 text-[14px] font-bold leading-[1.35] text-[#141414]">
                    {opp.title}
                  </h3>

                  <div className="mt-1.5 flex items-center gap-3 text-[11.5px] text-[#4B5563]">
                    <span className="inline-flex items-center gap-1">
                      <svg
                        className="w-3.5 h-3.5"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.8"
                      >
                        <circle cx="12" cy="12" r="10" />
                        <polyline points="12 6 12 12 16 14" />
                      </svg>
                      {opp.deadline}
                    </span>
                    {opp.eligible && (
                      <span className="inline-flex items-center gap-1">
                        <svg
                          className="w-3.5 h-3.5"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="1.8"
                        >
                          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                          <polyline points="9 12 11 14 15 10" />
                        </svg>
                        Eligible
                      </span>
                    )}
                  </div>

                  <div className="mt-2 text-[12px] text-[#4B5563]">
                    award{' '}
                    <span className="text-[15px] font-bold text-[#141414]">
                      {opp.funding}
                    </span>{' '}
                    /student
                  </div>

                  <div className="mt-1.5 flex items-center gap-1 text-[12px]">
                    <svg
                      className="w-3.5 h-3.5 text-[#10B981]"
                      viewBox="0 0 24 24"
                      fill="currentColor"
                    >
                      <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
                    </svg>
                    <span className="font-semibold text-[#141414]">
                      {opp.match}
                    </span>
                    <span className="text-[#6B7280]">({opp.reviews})</span>
                  </div>
                </article>
              )
            })}
          </div>
        </div>
      </section>

      {/* SECTION 4: OPPORTUNITYAI FOOTER */}
      <footer className="w-full">
        <div className="bg-[#22103B] text-white px-6 sm:px-10 lg:px-16 pt-12 pb-14">
          <div className="w-full max-w-[1220px] mx-auto">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 pb-8 border-b border-white/10">
              <a href="#dashboard" className="flex flex-col leading-none">
                <span className="text-[26px] font-extrabold tracking-tight text-white">
                  OpportunityAI
                </span>
                <span className="text-[8px] tracking-[0.22em] uppercase text-white/60 mt-1">
                  DISCOVER WITH PROOF
                </span>
              </a>

              <nav
                aria-label="Footer Navigation"
                className="flex flex-wrap items-center gap-6 text-[13px] font-medium text-white/90"
              >
                {FOOTER_LINKS.map((link) => (
                  <a
                    key={link}
                    href={`#${link.toLowerCase().replace(/\s+/g, '-')}`}
                    className="hover:text-white transition-colors"
                  >
                    {link}
                  </a>
                ))}
              </nav>
            </div>

            <div className="mt-10">
              <h3 className="text-[13px] font-semibold text-white mb-4">
                Popular Fields
              </h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-x-4 gap-y-6">
                {POPULAR_FIELDS.map((col, colIdx) => (
                  <ul key={colIdx} className="space-y-2 text-[12px] text-white/65">
                    {col.map((field, idx) => (
                      <li key={`${colIdx}-${idx}`}>
                        <a
                          href="#opportunities"
                          className="hover:text-white transition-colors"
                        >
                          {field}
                        </a>
                      </li>
                    ))}
                  </ul>
                ))}
              </div>
            </div>

            <div className="mt-10">
              <h3 className="text-[13px] font-semibold text-white mb-4">
                Top Study Destinations
              </h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-x-4 gap-y-6">
                {TOP_COUNTRIES.map((col, colIdx) => (
                  <ul key={colIdx} className="space-y-2 text-[12px] text-white/65">
                    {col.map((country, idx) => (
                      <li key={`${colIdx}-${idx}`}>
                        <a
                          href="#opportunities"
                          className="hover:text-white transition-colors"
                        >
                          {country}
                        </a>
                      </li>
                    ))}
                  </ul>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white text-[#6B7280] px-6 sm:px-10 lg:px-16 py-4">
          <div className="w-full max-w-[1220px] mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
            <p className="text-[12px]">
              © 2026 OpportunityAI. Powered by Olostep, Groq &amp; Supabase
            </p>
            <div className="flex items-center gap-2.5">
              <a
                href="#facebook"
                aria-label="Facebook"
                className="w-8 h-8 rounded-full bg-[#F3F4F6] text-[#4B5563] hover:bg-[#E5E7EB] flex items-center justify-center transition-colors"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z" />
                </svg>
              </a>
              <a
                href="#instagram"
                aria-label="Instagram"
                className="w-8 h-8 rounded-full bg-[#F3F4F6] text-[#4B5563] hover:bg-[#E5E7EB] flex items-center justify-center transition-colors"
              >
                <svg
                  className="w-3.5 h-3.5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <rect x="2" y="2" width="20" height="20" rx="5" ry="5" />
                  <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
                  <line x1="17.5" y1="6.5" x2="17.51" y2="6.5" />
                </svg>
              </a>
              <a
                href="#youtube"
                aria-label="YouTube"
                className="w-8 h-8 rounded-full bg-[#F3F4F6] text-[#4B5563] hover:bg-[#E5E7EB] flex items-center justify-center transition-colors"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31.3 31.3 0 0 0 0 12a31.3 31.3 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31.3 31.3 0 0 0 24 12a31.3 31.3 0 0 0-.5-5.8zM9.6 15.6V8.4l6.3 3.6-6.3 3.6z" />
                </svg>
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}

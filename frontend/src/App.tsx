import { useCallback, useEffect, useMemo, useState } from 'react'
import Layout from './components/Layout'
import { api } from './lib/api'
import { errorText } from './lib/format'
import AgentActivityPage from './pages/AgentActivityPage'
import DashboardPage from './pages/DashboardPage'
import ExplorePage from './pages/ExplorePage'
import LandingPage from './pages/LandingPage.jsx'
import ProfilePage from './pages/ProfilePage'
import RecommendationsPage from './pages/RecommendationsPage'
import SavedPage from './pages/SavedPage'
import type { Opportunity, PageKey, SavedOpportunity, Student } from './types'

const STUDENT_STORAGE_KEY = 'opportunityai_student_id'

export default function App() {
  const [showLanding, setShowLanding] = useState(true)
  const [page, setPage] = useState<PageKey>('dashboard')
  const [student, setStudent] = useState<Student | null>(null)
  const [savedItems, setSavedItems] = useState<SavedOpportunity[]>([])
  const [savedLoading, setSavedLoading] = useState(false)
  const [savedError, setSavedError] = useState<string | null>(null)
  const [saveBusyIds, setSaveBusyIds] = useState<Set<string>>(new Set())

  const savedIds = useMemo(
    () => new Set(savedItems.map((item) => item.opportunity_id)),
    [savedItems],
  )

  const handleStudentChange = useCallback((next: Student | null) => {
    setStudent(next)
    if (next) {
      window.localStorage.setItem(STUDENT_STORAGE_KEY, next.id)
    } else {
      window.localStorage.removeItem(STUDENT_STORAGE_KEY)
      setSavedItems([])
      setSavedError(null)
    }
  }, [])

  useEffect(() => {
    const storedId = window.localStorage.getItem(STUDENT_STORAGE_KEY)
    if (!storedId) return

    let cancelled = false
    void (async () => {
      try {
        const loaded = await api.getStudent(storedId)
        if (!cancelled) setStudent(loaded)
      } catch {
        if (!cancelled) window.localStorage.removeItem(STUDENT_STORAGE_KEY)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const refreshSaved = useCallback(async () => {
    if (!student) {
      setSavedItems([])
      setSavedError(null)
      return
    }
    setSavedLoading(true)
    setSavedError(null)
    try {
      setSavedItems(await api.listSaved(student.id))
    } catch (err) {
      setSavedItems([])
      setSavedError(errorText(err))
    } finally {
      setSavedLoading(false)
    }
  }, [student])

  useEffect(() => {
    if (!student) return
    const timer = window.setTimeout(() => {
      void refreshSaved()
    }, 0)
    return () => window.clearTimeout(timer)
  }, [refreshSaved, student])

  const handleToggleSave = useCallback(
    async (opportunity: Opportunity) => {
      if (!student) {
        throw new Error(
          'Create or load your profile first, then you can save opportunities.',
        )
      }

      setSaveBusyIds((current) => new Set(current).add(opportunity.id))
      try {
        const existing = savedItems.find(
          (item) => item.opportunity_id === opportunity.id,
        )
        if (existing) {
          await api.deleteSaved(existing.id)
          setSavedItems((current) =>
            current.filter((item) => item.id !== existing.id),
          )
        } else {
          const created = await api.createSaved(student.id, opportunity.id)
          setSavedItems((current) => [
            { ...created, opportunity: created.opportunity ?? opportunity },
            ...current,
          ])
        }
      } finally {
        setSaveBusyIds((current) => {
          const next = new Set(current)
          next.delete(opportunity.id)
          return next
        })
      }
    },
    [savedItems, student],
  )

  function navigate(nextPage: PageKey) {
    setPage(nextPage)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  if (showLanding) {
    return (
      <LandingPage
        onOpenDashboard={() => {
          setShowLanding(false)
          window.scrollTo({ top: 0, behavior: 'smooth' })
        }}
      />
    )
  }

  return (
    <Layout
      page={page}
      onNavigate={navigate}
      student={student}
      onBackToLanding={() => setShowLanding(true)}
    >
      {page === 'dashboard' ? (
        <DashboardPage
          student={student}
          savedIds={savedIds}
          saveBusyIds={saveBusyIds}
          onNavigate={navigate}
          onToggleSave={handleToggleSave}
        />
      ) : page === 'profile' ? (
        <ProfilePage student={student} onStudentChange={handleStudentChange} />
      ) : page === 'explore' ? (
        <ExplorePage
          student={student}
          savedIds={savedIds}
          saveBusyIds={saveBusyIds}
          onToggleSave={handleToggleSave}
        />
      ) : page === 'recommendations' ? (
        <RecommendationsPage
          student={student}
          savedIds={savedIds}
          saveBusyIds={saveBusyIds}
          onNavigate={navigate}
          onToggleSave={handleToggleSave}
        />
      ) : page === 'saved' ? (
        <SavedPage
          student={student}
          items={savedItems}
          loading={savedLoading}
          error={savedError}
          saveBusyIds={saveBusyIds}
          onRefresh={refreshSaved}
          onToggleSave={handleToggleSave}
          onNavigate={navigate}
        />
      ) : (
        <AgentActivityPage student={student} />
      )}
    </Layout>
  )
}

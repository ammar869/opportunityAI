import type { ComponentType } from 'react'

interface LandingPageProps {
  onOpenDashboard?: () => void
}

declare const LandingPage: ComponentType<LandingPageProps>
export default LandingPage

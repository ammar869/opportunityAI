export type PageKey =
  | 'dashboard'
  | 'profile'
  | 'explore'
  | 'recommendations'
  | 'saved'
  | 'activity'

export type OpportunityType =
  | 'scholarship'
  | 'fellowship'
  | 'internship'
  | 'grant'
  | 'other'

export type OpportunityStatus = 'active' | 'expired' | 'closed'

export type EligibilityStatus = 'eligible' | 'ineligible' | 'uncertain'

export interface Student {
  id: string
  email: string
  name: string | null
  nationality: string | null
  current_country: string | null
  degree: string | null
  field_of_study: string | null
  cgpa: number | null
  graduation_year: number | null
  skills: string[]
  preferred_countries: string[]
  funding_preferences: string[]
  opportunity_preferences: string[]
  created_at: string | null
  updated_at: string | null
}

export interface StudentPayload {
  email: string
  name?: string | null
  nationality?: string | null
  current_country?: string | null
  degree?: string | null
  field_of_study?: string | null
  cgpa?: number | null
  graduation_year?: number | null
  skills?: string[]
  preferred_countries?: string[]
  funding_preferences?: string[]
  opportunity_preferences?: string[]
}

export interface Opportunity {
  id: string
  title: string
  organization: string | null
  opportunity_type: OpportunityType | null
  description: string | null
  country: string | null
  funding_type: string | null
  funding_details: string | null
  accepted_nationalities: string[]
  eligible_degrees: string[]
  eligible_fields: string[]
  min_cgpa: number | null
  min_age: number | null
  max_age: number | null
  application_deadline: string | null
  required_documents: string[]
  application_url: string | null
  source_url: string
  evidence: string | null
  status: OpportunityStatus
  last_verified_at: string | null
  created_at: string | null
  updated_at: string | null
}

export interface Match {
  id: string
  student_id: string
  opportunity_id: string
  eligibility_status: EligibilityStatus
  relevance_score: number | null
  score_breakdown: Record<string, unknown>
  reasons: string[]
  created_at: string | null
  updated_at: string | null
  opportunity: Opportunity | null
}

export interface SavedOpportunity {
  id: string
  student_id: string
  opportunity_id: string
  created_at: string | null
  opportunity: Opportunity | null
}

export interface AgentLog {
  id: string
  student_id: string | null
  event_type: string
  message: string | null
  metadata: Record<string, unknown>
  created_at: string | null
}

export interface HealthStatus {
  status: string
  olostep_api_key_configured: boolean
  supabase_configured: boolean
  groq_configured: boolean
  llm_configured: boolean
  /** @deprecated Use groq_configured/llm_configured. */
  openai_configured: boolean
  llm_provider: string
  llm_model: string
}

export interface MatchingRunResponse {
  student_id: string
  opportunities_evaluated: number
  eligible_count: number
  ineligible_count: number
  uncertain_count: number
  failures: number
  top_recommendations: Match[]
}

export interface DiscoveryRunResponse {
  status: 'completed' | 'completed_with_errors'
  student_id: string | null
  queries_used: string[]
  urls_discovered: number
  urls_scraped: number
  opportunities_saved: number
  duplicates_skipped: number
  failures: number
  saved_opportunity_ids: string[]
  errors: string[]
}

export interface OpportunityFilters {
  opportunity_type?: string
  country?: string
  funding_type?: string
  status?: string
  q?: string
  limit?: number
  offset?: number
}

export interface OpportunityListResponse {
  items: Opportunity[]
  total: number
  limit: number
  offset: number
}

export type ScanDepthKey = 'quick' | 'standard' | 'deep'

export interface ScanDepthOption {
  label: string
  max_results_per_query: number
  max_scrapes: number
  target_saved: number
}

export const SCAN_DEPTHS: Record<ScanDepthKey, ScanDepthOption> = {
  quick: {
    label: 'Quick scan (fast, few pages)',
    max_results_per_query: 10,
    max_scrapes: 5,
    target_saved: 2,
  },
  standard: {
    label: 'Standard scan (balanced)',
    max_results_per_query: 15,
    max_scrapes: 25,
    target_saved: 8,
  },
  deep: {
    label: 'Deep scan (maximum coverage, uses more credits)',
    max_results_per_query: 25,
    max_scrapes: 60,
    target_saved: 20,
  },
}

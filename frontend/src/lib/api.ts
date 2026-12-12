import type {
  AgentLog,
  DiscoveryRunResponse,
  HealthStatus,
  Match,
  MatchingRunResponse,
  OpportunityFilters,
  OpportunityListResponse,
  SavedOpportunity,
  Student,
  StudentPayload,
} from '../types'

const API_BASE_URL = (
  import.meta.env.VITE_API_URL?.trim() || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function errorMessage(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== 'object') return fallback
  const detail = (payload as { detail?: unknown }).detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        if (item && typeof item === 'object') {
          const record = item as { msg?: unknown; loc?: unknown }
          const path = Array.isArray(record.loc) ? record.loc.join('.') : ''
          return `${path ? `${path}: ` : ''}${String(record.msg ?? 'Invalid request')}`
        }
        return String(item)
      })
      .join(' ')
  }
  const message = (payload as { message?: unknown }).message
  return typeof message === 'string' && message.trim() ? message : fallback
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: {
        Accept: 'application/json',
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...init?.headers,
      },
      ...init,
    })
  } catch {
    throw new ApiError(
      0,
      `Could not reach the backend at ${API_BASE_URL}. Start it with “uv run python -m app.main”.`,
    )
  }

  if (response.status === 204) return undefined as T

  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(
      response.status,
      errorMessage(payload, `Backend request failed with HTTP ${response.status}.`),
    )
  }
  return payload as T
}

function queryString(params: Record<string, string | number | undefined>): string {
  const query = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') query.set(key, String(value))
  })
  const value = query.toString()
  return value ? `?${value}` : ''
}

export const api = {
  getHealth() {
    return request<HealthStatus>('/health')
  },

  createStudent(payload: StudentPayload) {
    return request<Student>('/students', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  getStudentByEmail(email: string) {
    return request<Student>(`/students/by-email${queryString({ email })}`)
  },

  getStudent(studentId: string) {
    return request<Student>(`/students/${encodeURIComponent(studentId)}`)
  },

  updateStudent(studentId: string, payload: Partial<StudentPayload>) {
    return request<Student>(`/students/${encodeURIComponent(studentId)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  listOpportunities(filters: OpportunityFilters = {}) {
    return request<OpportunityListResponse>(`/opportunities${queryString({ ...filters })}`)
  },

  getMatches(studentId: string) {
    return request<Match[]>(`/students/${encodeURIComponent(studentId)}/matches`)
  },

  generateMatches(studentId: string, limit = 100, onlyActive = true) {
    return request<MatchingRunResponse>(
      `/students/${encodeURIComponent(studentId)}/matches/generate`,
      {
        method: 'POST',
        body: JSON.stringify({ limit, only_active: onlyActive }),
      },
    )
  },

  getRecommendations(studentId: string, limit = 20) {
    return request<Match[]>(
      `/students/${encodeURIComponent(studentId)}/recommendations${queryString({ limit })}`,
    )
  },

  createSaved(studentId: string, opportunityId: string) {
    return request<SavedOpportunity>('/saved-opportunities', {
      method: 'POST',
      body: JSON.stringify({
        student_id: studentId,
        opportunity_id: opportunityId,
      }),
    })
  },

  listSaved(studentId: string) {
    return request<SavedOpportunity[]>(
      `/students/${encodeURIComponent(studentId)}/saved-opportunities`,
    )
  },

  deleteSaved(savedId: string) {
    return request<void>(`/saved-opportunities/${encodeURIComponent(savedId)}`, {
      method: 'DELETE',
    })
  },

  listAgentLogs(studentId?: string | null, limit = 100) {
    return request<AgentLog[]>(
      `/agent-logs${queryString({ student_id: studentId ?? undefined, limit })}`,
    )
  },

  runDiscovery(payload: {
    student_id?: string
    queries?: string[]
    max_results_per_query?: number
    max_scrapes?: number
    target_saved?: number
  }) {
    return request<DiscoveryRunResponse>('/discovery/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
}

export function parseCsv(value: string): string[] {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

export function toCsv(values: string[] | null | undefined): string {
  return (values ?? []).join(', ')
}

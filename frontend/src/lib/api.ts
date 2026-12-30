import { getCopy } from '@/lib/i18n'
import type { AppLanguage } from '@/stores/language-store'

export type Level = 'low_budget' | 'standard_budget' | 'sufficient_budget'
export type LegacyLevel = 'free' | 'low' | 'advanced'
export type PlanLevel = Level | LegacyLevel

export const DEFAULT_LEVEL: Level = 'standard_budget'

export const LEVEL_OPTIONS: { key: Level; label: string; en: string }[] = [
  { key: 'low_budget', label: '低预算', en: 'LOW BUDGET' },
  { key: 'standard_budget', label: '标准预算', en: 'STANDARD' },
  { key: 'sufficient_budget', label: '预算充足', en: 'FULL BUDGET' },
]

const LEVEL_ALIASES: Record<string, Level> = {
  low_budget: 'low_budget',
  standard_budget: 'standard_budget',
  sufficient_budget: 'sufficient_budget',
  free: 'low_budget',
  low: 'standard_budget',
  advanced: 'sufficient_budget',
}

const LEGACY_KEYS: Record<Level, LegacyLevel[]> = {
  low_budget: ['free'],
  standard_budget: ['low'],
  sufficient_budget: ['advanced'],
}

export function normalizeLevel(value?: string | null): Level {
  return value ? LEVEL_ALIASES[value] || DEFAULT_LEVEL : DEFAULT_LEVEL
}

export interface ApiResponse<T> {
  success: boolean
  data?: T
  error?: string
  message?: string
}

export interface UserData {
  id: string
  displayName: string
  email?: string
  avatarUrl?: string
  profileSummary?: string
  longTermMemoryPath?: string
  createdAt?: string
  updatedAt?: string
}

export interface Job { jobId: string; status: 'running' | 'failed' | 'done'; kind: 'image' | 'letter' }
export interface SessionData {
  savedLevels?: Level[]
  imageJob?: string
  sessionId: string
  spaceId: string
  userId: string
  status: string
  shortTermMemory: string
  spaceAnalysis: {
    summary?: string
    display_summary?: string
    questions?: Question[]
    images?: string[]
    [key: string]: unknown
  }
  interventionPlan?: InterventionPlan
  feedback?: {
    selected_level?: PlanLevel
    completion_status?: string
    user_feeling?: string
    after_images?: string[]
    unfinished_steps?: string[]
    [key: string]: unknown
  }
  questions: Question[]
  letter?: string | null
  createdAt: string
  updatedAt: string
}

export interface Question {
  q: string
  options: string[]
}

export interface InterventionItem {
  generic?: boolean
  id?: string
  level: PlanLevel
  title: string
  afterImage?: string
  changes: string[]
  diagnosis: string
  firstSteps: string[]
  recommendations: Array<string | { name: string; price: string }>
  estimatedTime: string
  costRange: string
  imagePrompts?: {
    axonometric?: string
    render1?: string
    render2?: string
    negative?: string
    [key: string]: string | undefined
  }
  generatedImages?: Record<string, string>
}

export type InterventionPlan = Partial<Record<PlanLevel, InterventionItem>> & {
  core_intent?: string
}

export function getPlanItem(plan: InterventionPlan | undefined | null, level?: string | null): InterventionItem | undefined {
  if (!plan) return undefined
  const normalized = normalizeLevel(level)
  return plan[normalized] || LEGACY_KEYS[normalized].map((key) => plan[key]).find(Boolean)
}

export function hasAllBudgetLevels(plan: InterventionPlan | undefined | null): boolean {
  return LEVEL_OPTIONS.every(({ key }) => Boolean(getPlanItem(plan, key)))
}

export interface NextActionData {
  id: string
  title: string
  spaceName: string
  lifestyleGoal: string
  firstStep: string
  estimatedTime: string
  costRange: string
  previewImage: string
  completed: boolean
  progress?: string
  interventionId: string
  level: Level | string
  sceneId: string
  sessionId?: string
}

export interface FeedItemData {
  id: string
  sessionId?: string
  userId?: string
  userName?: string
  userAvatar?: string
  title: string
  description: string
  image: string
  location: string
  lifestyleKeywords: string[]
  createdAt?: string
}

export interface SessionListData {
  sessions: SessionData[]
  feed: FeedItemData[]
  nextActions: NextActionData[]
}

export interface Note {
  kind: 'daily' | 'keep' | 'works'
  text: string
  scope: string
}
export interface Attempt {
  stage: 'trying' | 'later' | 'helped' | 'hard' | 'partial'
  step: number
  day: string
  asked: boolean
}
export interface Notebook {
  revision: number
  paused: boolean
  notes: Note[]
  attempts: Record<string, Attempt>
}

const DEFAULT_API_BASE_URL = import.meta.env.PROD ? 'https://nestai-74ae.onrender.com' : ''
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE_URL).replace(/\/+$/, '')

function currentLanguage(): AppLanguage {
  if (typeof window === 'undefined') return 'zh'
  return window.localStorage.getItem('nestai.language') === 'en' ? 'en' : 'zh'
}

export function apiUrl(path: string): string {
  if (!API_BASE_URL) return path
  return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
}

export async function authFetch(url: string, init?: RequestInit) {
  const token = sessionStorage.getItem('nestai.token')
  const headers = new Headers(init?.headers)
  if (token) headers.set('Authorization', 'Bearer ' + token)
  const res = await fetch(url, { ...init, headers })
  if (res.status === 401 && token && token === sessionStorage.getItem('nestai.token')) {
    sessionStorage.removeItem('nestai.token')
    sessionStorage.removeItem('nestai.currentUser')
    window.location.replace('/login')
  }
  return res
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await authFetch(apiUrl(path), {
      ...init,
      headers: {
        ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
        ...init?.headers,
      },
    })
  } catch (error) {
    const detail = error instanceof Error ? error.message : String(error)
    const target = API_BASE_URL || (typeof window === 'undefined' ? 'same-origin API proxy' : `${window.location.origin}/api`)
    throw new Error(`${getCopy(currentLanguage(), 'apiNetworkFailed')} ${target}. ${detail}`)
  }

  const payload = (await res.json()) as ApiResponse<T>

  if (!res.ok || !payload.success) {
    throw new Error(payload.error || payload.message || `Request failed: ${res.status}`)
  }

  if (payload.data === undefined) {
    throw new Error('Empty response from API')
  }

  return payload.data
}

export const api = {
  localLogin(displayName: string) {
    return request<UserData & { token: string }>('/api/dev/local-session', {
      method: 'POST', body: JSON.stringify({ displayName }),
    })
  },
  sendCode(email: string) {
    return request('/api/users/code', { method: 'POST', body: JSON.stringify({ email }) })
  },
  logout() {
    return request('/api/users/logout', { method: 'POST' })
  },
  loginUser(payload: { displayName: string; email: string; code: string }) {
    return request<UserData & { token: string }>('/api/users/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  getUser(userId: string) {
    return request<UserData>(`/api/users/${encodeURIComponent(userId)}`)
  },

  listSessions(userId = 'dev_user') {
    return request<SessionListData>(`/api/sessions/?userId=${encodeURIComponent(userId)}`)
  },

  getSession(sessionId: string) {
    return request<SessionData>(`/api/sessions/${sessionId}`)
  },

  generateIntervention(
    sessionId: string,
    payload: {
      aspiration: string[]
      current_state: string[]
      constraints: Record<string, string>
    },
  ) {
    return request<{ interventionPlan: InterventionPlan }>(`/api/sessions/${sessionId}/intervention`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  saveAction(sessionId: string, level: Level) {
    return request<NextActionData>(`/api/sessions/${sessionId}/next`, {
      method: 'POST', body: JSON.stringify({ level }),
    })
  },

  submitFeedback(sessionId: string, payload: {
    selected_level: Level; progress: string; user_feeling: string
    after_images: string[]; unfinished_steps: string[]
  }) {
    return request<Job>(`/api/sessions/${sessionId}/feedback`, {
      method: 'POST', body: JSON.stringify(payload),
    })
  },

  async waitForJob(sessionId: string, jobId: string, signal?: AbortSignal) {
    while (!signal?.aborted) {
      const job = await request<Job>(`/api/sessions/${sessionId}/jobs/${jobId}`, { signal })
      if (job.status === 'done') return
      if (job.status === 'failed') throw new Error('Generation failed')
      await new Promise(resolve => window.setTimeout(resolve, 2000))
    }
    throw new Error('Cancelled')
  },

  generateImages(sessionId: string, level: Level) {
    return request<Job>(`/api/sessions/${sessionId}/generate-images`, {
      method: 'POST', body: JSON.stringify({ level, tabs: ['render1'] }),
    })
  },

  publishToGrow(
    sessionId: string,
    payload: {
      level?: Level | string
      title?: string
      description?: string
      image?: string
      lifestyle_keywords?: string[]
    } = {},
  ) {
    return request<FeedItemData>(`/api/sessions/${sessionId}/publish-feed`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  deleteGrowPost(feedId: string) {
    return request<{ deleted: boolean; feedId: string }>(`/api/sessions/feed/${encodeURIComponent(feedId)}`, {
      method: 'DELETE',
    })
  },

  dismissNextAction(payload: {
    user_id?: string
    next_action_id: string
    session_id?: string
    intervention_id?: string
    reason?: string
  }) {
    return request<{ dismissed: boolean; nextActionId: string }>('/api/sessions/next/dismiss', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  clearNextActions(userId = 'dev_user') {
    return request<{ cleared: boolean; count: number }>(`/api/sessions/next/clear?userId=${encodeURIComponent(userId)}`, {
      method: 'POST',
    })
  },

  saveBook(book: Notebook) {
    return request<Notebook>('/api/memory/long-term', {method: 'PUT', body: JSON.stringify(book)})
  },
  getLongTermMemory(userId = 'dev_user') {
    return request<Notebook>(`/api/memory/long-term?userId=${encodeURIComponent(userId)}`)
  },
}

import axios, { AxiosInstance } from 'axios'
import type {
  Token,
  LoginPayload,
  RegisterPayload,
  ResearchSession,
  ResearchDetail,
  ResearchStartPayload,
  Source,
  Report,
  Metrics,
  AgentMetrics,
} from '@/types'

const BASE_URL = import.meta.env.VITE_API_URL || '/api'

function createApiClient(): AxiosInstance {
  const client = axios.create({
    baseURL: BASE_URL,
    headers: { 'Content-Type': 'application/json' },
    timeout: 30_000,
  })

  client.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  })

  client.interceptors.response.use(
    (res) => res,
    (error) => {
      if (error.response?.status === 401) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('user')
        window.location.href = '/login'
      }
      return Promise.reject(error)
    },
  )

  return client
}

const api = createApiClient()

// ── Auth ──────────────────────────────────────────────────────────────────────

export const authApi = {
  register: (payload: RegisterPayload) =>
    api.post<Token>('/auth/register', payload).then((r) => r.data),

  login: (payload: LoginPayload) =>
    api.post<Token>('/auth/login', payload).then((r) => r.data),

  logout: () => api.post('/auth/logout').then((r) => r.data),

  me: () => api.get('/auth/me').then((r) => r.data),
}

// ── Research ──────────────────────────────────────────────────────────────────

export const researchApi = {
  start: (payload: ResearchStartPayload) =>
    api.post<ResearchSession>('/research/start', payload).then((r) => r.data),

  list: (skip = 0, limit = 20) =>
    api.get<ResearchSession[]>('/research', { params: { skip, limit } }).then((r) => r.data),

  get: (id: string) =>
    api.get<ResearchDetail>(`/research/${id}`).then((r) => r.data),

  getStatus: (id: string) =>
    api.get<ResearchSession>(`/research/${id}/status`).then((r) => r.data),

  getSources: (id: string) =>
    api.get<Source[]>(`/research/${id}/sources`).then((r) => r.data),

  getReport: (id: string) =>
    api.get<Report>(`/research/${id}/report`).then((r) => r.data),

  delete: (id: string) =>
    api.delete(`/research/${id}`).then((r) => r.data),
}

// ── Metrics ───────────────────────────────────────────────────────────────────

export const metricsApi = {
  get: () => api.get<Metrics>('/metrics').then((r) => r.data),
  agents: () => api.get<AgentMetrics[]>('/agents').then((r) => r.data),
  health: () => api.get('/health').then((r) => r.data),
}

// ── WebSocket ─────────────────────────────────────────────────────────────────

export function createResearchWebSocket(researchId: string): WebSocket {
  const wsBase = import.meta.env.VITE_WS_URL || `ws://${window.location.host}`
  return new WebSocket(`${wsBase}/ws/research/${researchId}`)
}

export default api

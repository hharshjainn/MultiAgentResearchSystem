import { create } from 'zustand'
import type { ProgressEvent, AgentName, AgentStatus } from '@/types'

interface AgentState {
  name: AgentName
  status: AgentStatus
  message: string
  progress: number
  startedAt?: number
  completedAt?: number
}

interface ResearchProgressState {
  researchId: string | null
  agentStates: Record<AgentName, AgentState>
  overallProgress: number
  statusMessage: string
  isConnected: boolean
  isComplete: boolean
  hasFailed: boolean

  setResearchId: (id: string) => void
  handleProgressEvent: (event: ProgressEvent) => void
  setConnected: (connected: boolean) => void
  reset: () => void
}

const AGENTS: AgentName[] = ['planner', 'search', 'retrieval', 'research', 'verification', 'citation', 'report']

function makeDefaultAgentStates(): Record<AgentName, AgentState> {
  const states: Partial<Record<AgentName, AgentState>> = {}
  for (const name of [...AGENTS, 'system' as AgentName]) {
    states[name] = { name, status: 'pending', message: '', progress: 0 }
  }
  return states as Record<AgentName, AgentState>
}

export const useResearchProgressStore = create<ResearchProgressState>((set, get) => ({
  researchId: null,
  agentStates: makeDefaultAgentStates(),
  overallProgress: 0,
  statusMessage: 'Initializing...',
  isConnected: false,
  isComplete: false,
  hasFailed: false,

  setResearchId: (id) => set({ researchId: id, agentStates: makeDefaultAgentStates(), overallProgress: 0, isComplete: false, hasFailed: false }),

  handleProgressEvent: (event) => {
    const { agent, status, message, progress } = event
    const now = Date.now()

    set((state) => {
      const prev = state.agentStates[agent] || { name: agent, status: 'pending', message: '', progress: 0 }
      const updated: AgentState = {
        ...prev,
        status,
        message,
        progress,
        startedAt: status === 'running' && !prev.startedAt ? now : prev.startedAt,
        completedAt: (status === 'completed' || status === 'failed') ? now : prev.completedAt,
      }

      const isComplete = agent === 'system' && status === 'completed'
      const hasFailed = agent === 'system' && status === 'failed'

      return {
        agentStates: { ...state.agentStates, [agent]: updated },
        overallProgress: Math.max(state.overallProgress, progress),
        statusMessage: message || state.statusMessage,
        isComplete,
        hasFailed,
      }
    })
  },

  setConnected: (connected) => set({ isConnected: connected }),

  reset: () => set({
    researchId: null,
    agentStates: makeDefaultAgentStates(),
    overallProgress: 0,
    statusMessage: 'Initializing...',
    isConnected: false,
    isComplete: false,
    hasFailed: false,
  }),
}))

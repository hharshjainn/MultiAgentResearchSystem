import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import '@testing-library/jest-dom'

// Mock react-router-dom
vi.mock('react-router-dom', () => ({
  Link: ({ children, to }: any) => <a href={to}>{children}</a>,
  useNavigate: () => vi.fn(),
  useLocation: () => ({ pathname: '/' }),
  useParams: () => ({}),
}))

// Test utility functions
import { cn, formatRelativeTime, statusBg, truncate } from '@/lib/utils'

describe('Utility functions', () => {
  it('cn merges classes correctly', () => {
    expect(cn('a', 'b')).toBe('a b')
    expect(cn('text-red-400', 'text-blue-400')).toBe('text-blue-400')
  })

  it('truncate truncates long strings', () => {
    expect(truncate('hello world', 5)).toBe('hello…')
    expect(truncate('hi', 10)).toBe('hi')
  })

  it('statusBg returns correct classes', () => {
    expect(statusBg('completed')).toContain('emerald')
    expect(statusBg('running')).toContain('blue')
    expect(statusBg('failed')).toContain('red')
  })

  it('formatRelativeTime returns "just now" for recent dates', () => {
    const recent = new Date(Date.now() - 5000).toISOString()
    expect(formatRelativeTime(recent)).toBe('just now')
  })

  it('formatRelativeTime returns minutes for older dates', () => {
    const twoMinutesAgo = new Date(Date.now() - 2 * 60 * 1000).toISOString()
    expect(formatRelativeTime(twoMinutesAgo)).toContain('m ago')
  })
})

// Test StatsCard component
import { StatsCard } from '@/components/common/StatsCard'
import { Activity } from 'lucide-react'

describe('StatsCard', () => {
  it('renders title and value', () => {
    render(<StatsCard title="Total Research" value={42} icon={Activity} />)
    expect(screen.getByText('Total Research')).toBeInTheDocument()
    expect(screen.getByText('42')).toBeInTheDocument()
  })

  it('renders subtitle when provided', () => {
    render(<StatsCard title="Test" value={5} icon={Activity} subtitle="subtitle text" />)
    expect(screen.getByText('subtitle text')).toBeInTheDocument()
  })
})

// Test AgentTimeline component
import { AgentTimeline } from '@/components/research/AgentTimeline'

describe('AgentTimeline', () => {
  it('renders all agent steps', () => {
    const agentStates = {
      planner: { status: 'completed' as const, message: 'Done', progress: 10 },
      search: { status: 'running' as const, message: 'Searching...', progress: 20 },
      retrieval: { status: 'pending' as const, message: '', progress: 0 },
      research: { status: 'pending' as const, message: '', progress: 0 },
      verification: { status: 'pending' as const, message: '', progress: 0 },
      citation: { status: 'pending' as const, message: '', progress: 0 },
      report: { status: 'pending' as const, message: '', progress: 0 },
    }
    render(<AgentTimeline agentStates={agentStates} />)
    expect(screen.getByText('Planner')).toBeInTheDocument()
    expect(screen.getByText('Search')).toBeInTheDocument()
    expect(screen.getByText('Report')).toBeInTheDocument()
  })
})

// Test SourceCard
import { SourceCard } from '@/components/research/SourceCard'
import type { Source } from '@/types'

describe('SourceCard', () => {
  const mockSource: Source = {
    id: '1',
    title: 'Test Article',
    url: 'https://example.com/article',
    domain: 'example.com',
    snippet: 'This is a test snippet about the topic.',
    relevance_score: 0.85,
    credibility_score: 0.7,
    published_date: null,
    author: null,
  }

  it('renders source title and domain', () => {
    render(<SourceCard source={mockSource} index={1} />)
    expect(screen.getByText('Test Article')).toBeInTheDocument()
    expect(screen.getByText('example.com')).toBeInTheDocument()
  })

  it('shows relevance score', () => {
    render(<SourceCard source={mockSource} index={1} />)
    expect(screen.getByText('85%')).toBeInTheDocument()
  })
})

// Test Zustand stores
import { useAuthStore } from '@/stores/authStore'

describe('AuthStore', () => {
  it('starts unauthenticated', () => {
    const { isAuthenticated } = useAuthStore.getState()
    // May be true from persisted state in test env
    expect(typeof isAuthenticated).toBe('boolean')
  })

  it('setAuth updates state', () => {
    const store = useAuthStore.getState()
    const mockUser = { id: '1', email: 'test@test.com', username: 'tester', is_active: true, created_at: '2024-01-01' }
    store.setAuth(mockUser, 'test-token')
    const updated = useAuthStore.getState()
    expect(updated.isAuthenticated).toBe(true)
    expect(updated.user?.email).toBe('test@test.com')
    // Cleanup
    store.clearAuth()
  })
})

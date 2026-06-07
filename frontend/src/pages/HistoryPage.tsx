import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Search, Trash2, ChevronRight, Clock, Filter } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input, Badge } from '@/components/ui/index'
import { ResearchCardSkeleton } from '@/components/common/Skeleton'
import { researchApi } from '@/services/api'
import { formatRelativeTime, statusBg, cn } from '@/lib/utils'
import type { ResearchSession, ResearchStatus } from '@/types'

const STATUS_FILTERS: { value: ResearchStatus | 'all'; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'completed', label: 'Completed' },
  { value: 'running', label: 'Running' },
  { value: 'failed', label: 'Failed' },
]

export function HistoryPage() {
  const queryClient = useQueryClient()
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<ResearchStatus | 'all'>('all')

  const { data: sessions = [], isLoading } = useQuery({
    queryKey: ['research', 'list'],
    queryFn: () => researchApi.list(0, 50),
    refetchInterval: 15_000,
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => researchApi.delete(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['research'] }),
  })

  const filtered = sessions.filter((s) => {
    const matchQuery = !query || s.topic.toLowerCase().includes(query.toLowerCase())
    const matchStatus = statusFilter === 'all' || s.status === statusFilter
    return matchQuery && matchStatus
  })

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="font-display font-bold text-3xl text-foreground">Research History</h1>
        <p className="text-muted-foreground mt-1">All your past and active research sessions</p>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search topics..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="pl-9"
          />
        </div>
        <div className="flex items-center gap-1.5">
          <Filter className="w-4 h-4 text-muted-foreground" />
          {STATUS_FILTERS.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => setStatusFilter(value)}
              className={cn(
                'text-xs px-3 py-1.5 rounded-md border transition-all',
                statusFilter === value
                  ? 'border-primary/60 bg-primary/10 text-primary'
                  : 'border-border text-muted-foreground hover:text-foreground hover:border-primary/30'
              )}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => <ResearchCardSkeleton key={i} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          <p className="text-sm">No research sessions found</p>
          {query && <p className="text-xs mt-1">Try a different search term</p>}
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.map((session) => (
            <HistoryRow
              key={session.id}
              session={session}
              onDelete={() => {
                if (confirm('Delete this research?')) deleteMutation.mutate(session.id)
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}

function HistoryRow({ session, onDelete }: { session: ResearchSession; onDelete: () => void }) {
  return (
    <div className="group flex items-center gap-3 p-4 rounded-lg border border-border hover:border-primary/30 bg-card/50 hover:bg-card transition-all">
      {/* Status dot */}
      <div className={cn('w-2 h-2 rounded-full shrink-0',
        session.status === 'completed' ? 'bg-emerald-400' :
        session.status === 'running' ? 'bg-blue-400 animate-pulse' :
        session.status === 'failed' ? 'bg-red-400' : 'bg-muted-foreground/30'
      )} />

      {/* Content */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-foreground truncate">{session.topic}</p>
        <div className="flex items-center gap-2 mt-0.5 text-xs text-muted-foreground">
          <Clock className="w-3 h-3" />
          <span>{formatRelativeTime(session.created_at)}</span>
          <span>·</span>
          <span className="capitalize">{session.depth}</span>
          <span>·</span>
          <span className="uppercase">{session.citation_style}</span>
        </div>
        {session.status === 'running' && (
          <div className="mt-2 h-1 w-32 rounded-full bg-muted overflow-hidden">
            <div className="h-full rounded-full bg-blue-400 transition-all" style={{ width: `${session.progress}%` }} />
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
        <button
          onClick={(e) => { e.stopPropagation(); onDelete() }}
          className="p-1.5 rounded hover:bg-destructive/10 text-muted-foreground hover:text-destructive transition-colors"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
        <Link to={`/research/${session.id}`}>
          <Button variant="ghost" size="icon" className="h-8 w-8">
            <ChevronRight className="w-4 h-4" />
          </Button>
        </Link>
      </div>
    </div>
  )
}

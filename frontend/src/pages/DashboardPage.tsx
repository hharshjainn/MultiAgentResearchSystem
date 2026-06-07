import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Plus, FileText, Database, CheckCircle2, Activity, TrendingUp, Zap, Clock } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/index'
import { StatsCard } from '@/components/common/StatsCard'
import { ResearchCardSkeleton } from '@/components/common/Skeleton'
import { researchApi, metricsApi } from '@/services/api'
import { useAuthStore } from '@/stores/authStore'
import { formatRelativeTime, statusBg, truncate } from '@/lib/utils'
import type { ResearchSession } from '@/types'

function ResearchSessionCard({ session }: { session: ResearchSession }) {
  return (
    <Link
      to={`/research/${session.id}`}
      className="block p-4 rounded-lg border border-border hover:border-primary/30 bg-card/50 hover:bg-card transition-all group"
    >
      <div className="flex items-start justify-between gap-3 mb-2">
        <h3 className="text-sm font-medium text-foreground group-hover:text-primary transition-colors line-clamp-2 flex-1">
          {session.topic}
        </h3>
        <span className={`shrink-0 text-[10px] font-medium px-2 py-0.5 rounded-full border ${statusBg(session.status)}`}>
          {session.status}
        </span>
      </div>

      {session.status === 'running' && (
        <div className="mb-2">
          <div className="flex justify-between text-xs text-muted-foreground mb-1">
            <span>Progress</span>
            <span>{session.progress}%</span>
          </div>
          <div className="h-1 rounded-full bg-muted overflow-hidden">
            <div
              className="h-full rounded-full bg-primary transition-all duration-500"
              style={{ width: `${session.progress}%` }}
            />
          </div>
        </div>
      )}

      <div className="flex items-center gap-3 text-xs text-muted-foreground">
        <span className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {formatRelativeTime(session.created_at)}
        </span>
        <span className="capitalize">{session.depth}</span>
        <span className="uppercase">{session.citation_style}</span>
      </div>
    </Link>
  )
}

export function DashboardPage() {
  const { user } = useAuthStore()

  const { data: sessions, isLoading: sessionsLoading } = useQuery({
    queryKey: ['research', 'list'],
    queryFn: () => researchApi.list(0, 10),
    refetchInterval: 10_000,
  })

  const { data: metrics } = useQuery({
    queryKey: ['metrics'],
    queryFn: metricsApi.get,
    refetchInterval: 30_000,
  })

  const running = sessions?.filter((s) => s.status === 'running') ?? []
  const recent = sessions?.slice(0, 6) ?? []

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-8">
      {/* Header */}
      <div className="flex items-end justify-between">
        <div>
          <p className="text-sm text-muted-foreground">Welcome back</p>
          <h1 className="font-display font-bold text-3xl text-foreground mt-0.5">
            {user?.username ?? 'Researcher'}
          </h1>
        </div>
        <Link to="/research/new">
          <Button className="gap-2">
            <Plus className="w-4 h-4" />
            New Research
          </Button>
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatsCard
          title="Total Research"
          value={metrics?.total_sessions ?? 0}
          icon={Activity}
          color="emerald"
        />
        <StatsCard
          title="Completed"
          value={metrics?.completed_sessions ?? 0}
          subtitle={metrics?.total_sessions ? `${Math.round((metrics.completed_sessions / metrics.total_sessions) * 100)}% success rate` : undefined}
          icon={CheckCircle2}
          color="violet"
        />
        <StatsCard
          title="Sources Analyzed"
          value={metrics?.total_sources?.toLocaleString() ?? 0}
          icon={Database}
          color="amber"
        />
        <StatsCard
          title="Reports Generated"
          value={metrics?.total_reports ?? 0}
          icon={FileText}
          color="blue"
        />
      </div>

      {/* Active research */}
      {running.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />
            <h2 className="font-display font-semibold text-foreground text-sm">Active Research</h2>
          </div>
          <div className="grid gap-3">
            {running.map((s) => <ResearchSessionCard key={s.id} session={s} />)}
          </div>
        </div>
      )}

      {/* Recent research */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-display font-semibold text-foreground text-sm">Recent Research</h2>
          <Link to="/history" className="text-xs text-primary hover:underline">View all →</Link>
        </div>

        {sessionsLoading ? (
          <div className="grid gap-3">
            {Array.from({ length: 3 }).map((_, i) => <ResearchCardSkeleton key={i} />)}
          </div>
        ) : recent.length === 0 ? (
          <div className="rounded-lg border border-dashed border-border p-12 text-center space-y-3">
            <div className="w-12 h-12 rounded-full bg-muted mx-auto flex items-center justify-center">
              <Zap className="w-5 h-5 text-muted-foreground" />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">No research yet</p>
              <p className="text-xs text-muted-foreground mt-1">Start your first multi-agent research session</p>
            </div>
            <Link to="/research/new">
              <Button size="sm" className="mt-2">Start researching</Button>
            </Link>
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {recent.map((s) => <ResearchSessionCard key={s.id} session={s} />)}
          </div>
        )}
      </div>
    </div>
  )
}

import { useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Wifi, WifiOff, Trash2, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress, Tabs, TabsList, TabsTrigger, TabsContent, Badge } from '@/components/ui/index'
import { AgentTimeline } from '@/components/research/AgentTimeline'
import { SourceCard } from '@/components/research/SourceCard'
import { CitationCard } from '@/components/research/CitationCard'
import { ReportViewer } from '@/components/research/ReportViewer'
import { ReportSkeleton } from '@/components/common/Skeleton'
import { researchApi } from '@/services/api'
import { useResearchProgressStore } from '@/stores/researchStore'
import { useResearchWebSocket } from '@/hooks/useResearchWebSocket'
import { statusBg, formatRelativeTime, cn } from '@/lib/utils'
import { useState } from 'react'

export function ResearchDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState('progress')

  const { agentStates, overallProgress, isConnected, isComplete, hasFailed } = useResearchProgressStore()

  // Fetch research detail
  const { data: research, isLoading } = useQuery({
    queryKey: ['research', id],
    queryFn: () => researchApi.get(id!),
    enabled: !!id,
    refetchInterval: (data) => {
      const status = data?.state?.data?.status
      return status === 'running' || status === 'pending' ? 5000 : false
    },
  })

  // Connect WebSocket for live updates
  const isActive = research?.status === 'running' || research?.status === 'pending'
  useResearchWebSocket(id ?? null, isActive)

  // Invalidate on completion
  useEffect(() => {
    if (isComplete || hasFailed) {
      queryClient.invalidateQueries({ queryKey: ['research', id] })
      queryClient.invalidateQueries({ queryKey: ['research', 'list'] })
    }
  }, [isComplete, hasFailed, id])

  // Switch to report tab when done
  useEffect(() => {
    if (research?.status === 'completed' && research.report) {
      setTab('report')
    }
  }, [research?.status])

  const handleDelete = async () => {
    if (!confirm('Delete this research session?')) return
    await researchApi.delete(id!)
    queryClient.invalidateQueries({ queryKey: ['research'] })
    navigate('/history')
  }

  if (isLoading) {
    return (
      <div className="p-8 max-w-6xl mx-auto">
        <ReportSkeleton />
      </div>
    )
  }

  if (!research) {
    return (
      <div className="p-8 text-center text-muted-foreground">
        Research session not found.
        <Link to="/history" className="block mt-2 text-primary hover:underline">Go to history</Link>
      </div>
    )
  }

  const displayProgress = isActive ? Math.max(overallProgress, research.progress) : research.progress
  const displayAgentStates = isActive ? agentStates : buildAgentStatesFromRuns(research.agent_runs)

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <Link to="/history">
          <Button variant="ghost" size="icon" className="h-8 w-8 mt-0.5">
            <ArrowLeft className="w-4 h-4" />
          </Button>
        </Link>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-xs font-medium px-2 py-0.5 rounded-full border ${statusBg(research.status)}`}>
              {research.status}
            </span>
            {isActive && (
              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                {isConnected
                  ? <><Wifi className="w-3 h-3 text-emerald-400" /> Live</>
                  : <><WifiOff className="w-3 h-3 text-muted-foreground" /> Connecting...</>
                }
              </span>
            )}
            <span className="text-xs text-muted-foreground">{formatRelativeTime(research.created_at)}</span>
          </div>
          <h1 className="font-display font-bold text-xl text-foreground leading-tight">
            {research.topic}
          </h1>
          <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
            <span className="capitalize">{research.depth} depth</span>
            <span>·</span>
            <span>{research.citation_style.toUpperCase()} citations</span>
            {research.sources.length > 0 && (
              <><span>·</span><span>{research.sources.length} sources</span></>
            )}
          </div>
        </div>
        <Button variant="ghost" size="icon" onClick={handleDelete} className="text-muted-foreground hover:text-destructive h-8 w-8">
          <Trash2 className="w-4 h-4" />
        </Button>
      </div>

      {/* Progress bar */}
      {(isActive || research.status === 'completed') && (
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>{isActive ? 'Research in progress...' : 'Completed'}</span>
            <span>{displayProgress}%</span>
          </div>
          <Progress value={displayProgress} className="h-1.5" />
        </div>
      )}

      {/* Main content */}
      <Tabs value={tab} onValueChange={setTab} className="space-y-4">
        <TabsList>
          <TabsTrigger value="progress">Agent Progress</TabsTrigger>
          <TabsTrigger value="sources">
            Sources {research.sources.length > 0 && `(${research.sources.length})`}
          </TabsTrigger>
          <TabsTrigger value="citations">
            Citations {research.citations.length > 0 && `(${research.citations.length})`}
          </TabsTrigger>
          <TabsTrigger value="report">
            Report {research.report && '✓'}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="progress">
          <div className="grid md:grid-cols-2 gap-6">
            {/* Timeline */}
            <div className="rounded-lg border border-border bg-card/50 p-5">
              <h2 className="font-semibold text-sm text-foreground mb-5">Agent Execution Timeline</h2>
              <AgentTimeline agentStates={displayAgentStates as any} />
            </div>

            {/* Info panel */}
            <div className="space-y-4">
              {research.status === 'failed' && research.error_message && (
                <div className="p-4 rounded-lg border border-destructive/30 bg-destructive/10">
                  <p className="text-sm font-medium text-destructive mb-1">Research Failed</p>
                  <p className="text-xs text-destructive/80">{research.error_message}</p>
                </div>
              )}
              {isActive && (
                <div className="p-4 rounded-lg border border-blue-500/20 bg-blue-500/5 space-y-2">
                  <div className="flex items-center gap-2">
                    <RefreshCw className="w-4 h-4 text-blue-400 animate-spin" />
                    <span className="text-sm font-medium text-blue-300">Processing</span>
                  </div>
                  <p className="text-xs text-blue-400/70">
                    AI agents are actively researching your topic. Live updates are streamed via WebSocket.
                  </p>
                </div>
              )}
              {research.status === 'completed' && (
                <div className="p-4 rounded-lg border border-emerald-500/20 bg-emerald-500/5 space-y-2">
                  <p className="text-sm font-semibold text-emerald-300">Research Complete</p>
                  <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                    <span>{research.sources.length} sources analyzed</span>
                    <span>{research.citations.length} citations generated</span>
                    {research.report && (
                      <>
                        <span>{research.report.word_count.toLocaleString()} words</span>
                        <span>{Math.round(research.report.confidence_score * 100)}% confidence</span>
                      </>
                    )}
                  </div>
                </div>
              )}
              {/* Agent stats */}
              {research.agent_runs.length > 0 && (
                <div className="rounded-lg border border-border bg-card/50 p-4 space-y-3">
                  <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Agent Runs</h3>
                  {research.agent_runs.map((run) => (
                    <div key={run.id} className="flex items-center justify-between text-xs">
                      <span className="capitalize text-foreground/80">{run.agent_name}</span>
                      <span className={cn('font-medium',
                        run.status === 'completed' ? 'text-emerald-400' :
                        run.status === 'failed' ? 'text-red-400' : 'text-muted-foreground'
                      )}>
                        {run.status}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </TabsContent>

        <TabsContent value="sources">
          {research.sources.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground text-sm">
              {isActive ? 'Sources will appear as they are found...' : 'No sources found'}
            </div>
          ) : (
            <div className="space-y-2">
              {research.sources.map((source, i) => (
                <SourceCard key={source.id} source={source} index={i + 1} />
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="citations">
          {research.citations.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground text-sm">
              {isActive ? 'Citations will appear when the Citation agent completes...' : 'No citations generated'}
            </div>
          ) : (
            <div className="space-y-2">
              {research.citations.map((citation, i) => (
                <CitationCard key={citation.id} citation={citation} index={i + 1} />
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="report">
          {!research.report ? (
            <div className="text-center py-12 text-muted-foreground text-sm">
              {isActive ? 'The report is being synthesized...' : 'No report generated yet'}
            </div>
          ) : (
            <ReportViewer report={research.report} />
          )}
        </TabsContent>
      </Tabs>
    </div>
  )
}

function buildAgentStatesFromRuns(runs: any[]) {
  const states: Record<string, any> = {}
  for (const run of runs) {
    states[run.agent_name] = {
      name: run.agent_name,
      status: run.status,
      message: run.error_message ?? '',
      progress: run.status === 'completed' ? 100 : 0,
    }
  }
  return states
}

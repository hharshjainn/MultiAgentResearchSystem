import { cn } from '@/lib/utils'
import { Check, Loader2, X, Clock, Brain, Search, Database, FlaskConical, ShieldCheck, Quote, FileText } from 'lucide-react'
import type { AgentName, AgentStatus } from '@/types'

interface AgentStep {
  name: AgentName
  label: string
  description: string
  icon: React.ElementType
}

const AGENT_STEPS: AgentStep[] = [
  { name: 'planner', label: 'Planner', description: 'Breaking down research into subtasks', icon: Brain },
  { name: 'search', label: 'Search', description: 'Gathering sources from the web', icon: Search },
  { name: 'retrieval', label: 'Retrieval', description: 'Fetching and chunking documents', icon: Database },
  { name: 'research', label: 'Analysis', description: 'Extracting facts and claims', icon: FlaskConical },
  { name: 'verification', label: 'Verification', description: 'Cross-checking sources', icon: ShieldCheck },
  { name: 'citation', label: 'Citation', description: 'Generating references', icon: Quote },
  { name: 'report', label: 'Report', description: 'Synthesizing final report', icon: FileText },
]

interface AgentTimelineProps {
  agentStates: Record<string, { status: AgentStatus; message: string; progress: number }>
  className?: string
}

function StatusIcon({ status }: { status: AgentStatus }) {
  if (status === 'completed') return <Check className="w-3.5 h-3.5 text-emerald-400" />
  if (status === 'running') return <Loader2 className="w-3.5 h-3.5 text-blue-400 animate-spin" />
  if (status === 'failed') return <X className="w-3.5 h-3.5 text-red-400" />
  return <Clock className="w-3.5 h-3.5 text-muted-foreground/40" />
}

function statusRing(status: AgentStatus) {
  if (status === 'completed') return 'border-emerald-500/60 bg-emerald-500/10'
  if (status === 'running') return 'border-blue-500/60 bg-blue-500/10 shadow-[0_0_12px_rgba(59,130,246,0.3)]'
  if (status === 'failed') return 'border-red-500/60 bg-red-500/10'
  return 'border-border bg-muted/30'
}

export function AgentTimeline({ agentStates, className }: AgentTimelineProps) {
  return (
    <div className={cn('space-y-1', className)}>
      {AGENT_STEPS.map((step, i) => {
        const state = agentStates[step.name]
        const status: AgentStatus = state?.status ?? 'pending'
        const message = state?.message ?? step.description
        const isLast = i === AGENT_STEPS.length - 1

        return (
          <div key={step.name} className="relative flex gap-4">
            {/* Line connector */}
            {!isLast && (
              <div className="absolute left-[19px] top-[38px] bottom-[-4px] w-px bg-gradient-to-b from-border to-transparent" />
            )}

            {/* Icon circle */}
            <div className={cn('relative z-10 flex items-center justify-center w-10 h-10 rounded-full border-2 shrink-0 transition-all duration-300', statusRing(status))}>
              <step.icon className={cn('w-4 h-4',
                status === 'completed' ? 'text-emerald-400' :
                status === 'running' ? 'text-blue-400' :
                status === 'failed' ? 'text-red-400' :
                'text-muted-foreground/40'
              )} />
            </div>

            {/* Content */}
            <div className="flex-1 pb-6 min-w-0">
              <div className="flex items-center gap-2 h-10">
                <span className={cn('text-sm font-semibold',
                  status === 'completed' ? 'text-foreground' :
                  status === 'running' ? 'text-blue-300' :
                  status === 'failed' ? 'text-red-300' :
                  'text-muted-foreground/50'
                )}>
                  {step.label}
                </span>
                <div className="shrink-0">
                  <StatusIcon status={status} />
                </div>
              </div>
              <p className={cn('text-xs mt-0 leading-relaxed truncate',
                status === 'running' ? 'text-blue-400/80' :
                status === 'completed' ? 'text-muted-foreground' :
                'text-muted-foreground/40'
              )}>
                {status === 'running' ? message : step.description}
              </p>
            </div>
          </div>
        )
      })}
    </div>
  )
}

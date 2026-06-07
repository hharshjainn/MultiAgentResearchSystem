import { ExternalLink, Globe, Star } from 'lucide-react'
import { cn, truncate } from '@/lib/utils'
import type { Source } from '@/types'

interface SourceCardProps {
  source: Source
  index: number
}

export function SourceCard({ source, index }: SourceCardProps) {
  const relevance = Math.round(source.relevance_score * 100)
  const domain = source.domain || new URL(source.url).hostname.replace('www.', '')

  return (
    <div className="group flex gap-3 p-3 rounded-lg border border-border hover:border-primary/30 bg-card/50 hover:bg-card transition-all duration-200">
      {/* Index */}
      <div className="shrink-0 w-6 h-6 rounded bg-muted flex items-center justify-center text-xs font-mono text-muted-foreground mt-0.5">
        {index}
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0 space-y-1">
        <div className="flex items-start gap-2">
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-foreground/90 hover:text-primary line-clamp-2 leading-snug flex-1"
          >
            {source.title}
          </a>
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
          >
            <ExternalLink className="w-3.5 h-3.5 text-muted-foreground hover:text-primary" />
          </a>
        </div>

        <div className="flex items-center gap-2">
          <Globe className="w-3 h-3 text-muted-foreground/50 shrink-0" />
          <span className="text-xs text-muted-foreground truncate">{domain}</span>
        </div>

        {source.snippet && (
          <p className="text-xs text-muted-foreground/70 leading-relaxed line-clamp-2">
            {source.snippet}
          </p>
        )}
      </div>

      {/* Score */}
      <div className="shrink-0 flex flex-col items-end gap-1">
        <div className={cn('flex items-center gap-1 text-xs font-medium',
          relevance >= 70 ? 'text-emerald-400' : relevance >= 40 ? 'text-amber-400' : 'text-muted-foreground'
        )}>
          <Star className="w-3 h-3" />
          {relevance}%
        </div>
      </div>
    </div>
  )
}

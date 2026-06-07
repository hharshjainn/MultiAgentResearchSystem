import { useState } from 'react'
import { Copy, CheckCheck, ExternalLink } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { Citation } from '@/types'

interface CitationCardProps {
  citation: Citation
  index: number
}

export function CitationCard({ citation, index }: CitationCardProps) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    await navigator.clipboard.writeText(citation.formatted_text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="group flex gap-3 p-3 rounded-lg border border-border hover:border-primary/20 bg-card/50 transition-all">
      <span className="shrink-0 text-xs font-mono text-muted-foreground mt-1 w-5 text-right">
        [{index}]
      </span>
      <div className="flex-1 min-w-0 space-y-1">
        <p className="text-sm text-foreground/80 leading-relaxed font-mono text-xs">
          {citation.formatted_text}
        </p>
        <a
          href={citation.source.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
        >
          <ExternalLink className="w-3 h-3" />
          {citation.source.domain || citation.source.url.slice(0, 50)}
        </a>
      </div>
      <button
        onClick={handleCopy}
        className={cn(
          'shrink-0 opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded hover:bg-muted',
          copied && 'opacity-100'
        )}
      >
        {copied
          ? <CheckCheck className="w-3.5 h-3.5 text-emerald-400" />
          : <Copy className="w-3.5 h-3.5 text-muted-foreground" />
        }
      </button>
    </div>
  )
}

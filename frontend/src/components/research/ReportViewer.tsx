import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Download, Copy, CheckCheck, BookOpen, BarChart3 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { Report } from '@/types'

interface ReportViewerProps {
  report: Report
}

export function ReportViewer({ report }: ReportViewerProps) {
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    await navigator.clipboard.writeText(report.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleDownload = () => {
    const blob = new Blob([report.content], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'research-report.md'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-4">
      {/* Meta bar */}
      <div className="flex items-center justify-between gap-4 p-3 rounded-lg border border-border bg-muted/30">
        <div className="flex items-center gap-4 text-sm text-muted-foreground">
          <span className="flex items-center gap-1.5">
            <BookOpen className="w-3.5 h-3.5" />
            {report.word_count.toLocaleString()} words
          </span>
          <span className="flex items-center gap-1.5">
            <BarChart3 className="w-3.5 h-3.5" />
            {Math.round(report.confidence_score * 100)}% confidence
          </span>
          <span>{report.source_count} sources analyzed</span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={handleCopy} className="h-7 text-xs gap-1.5">
            {copied ? <CheckCheck className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? 'Copied' : 'Copy'}
          </Button>
          <Button variant="ghost" size="sm" onClick={handleDownload} className="h-7 text-xs gap-1.5">
            <Download className="w-3.5 h-3.5" />
            .md
          </Button>
        </div>
      </div>

      {/* Markdown content */}
      <div className="markdown-report rounded-lg border border-border bg-card/50 p-6 max-h-[70vh] overflow-y-auto">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {report.content}
        </ReactMarkdown>
      </div>
    </div>
  )
}

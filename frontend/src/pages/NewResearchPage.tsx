import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Loader2, Sparkles, Zap, BarChart3, Microscope, Brain } from 'lucide-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Label, Textarea, Select } from '@/components/ui/index'
import { researchApi } from '@/services/api'
import { cn } from '@/lib/utils'
import type { ResearchDepth, CitationStyle } from '@/types'

const DEPTH_OPTIONS: { value: ResearchDepth; label: string; description: string; icon: React.ElementType; time: string }[] = [
  { value: 'quick', label: 'Quick', description: '3 queries · 5 sources · ~2 min', icon: Zap, time: '~2 min' },
  { value: 'standard', label: 'Standard', description: '5 queries · 10 sources · ~5 min', icon: BarChart3, time: '~5 min' },
  { value: 'deep', label: 'Deep Dive', description: '8 queries · 15 sources · ~10 min', icon: Microscope, time: '~10 min' },
]

const CITATION_OPTIONS: { value: CitationStyle; label: string; example: string }[] = [
  { value: 'apa', label: 'APA 7th', example: 'Author, A. (2024). Title. Journal.' },
  { value: 'mla', label: 'MLA 9th', example: 'Author, A. "Title." Journal, 2024.' },
  { value: 'ieee', label: 'IEEE', example: '[1] A. Author, "Title," Journal, 2024.' },
]

const EXAMPLE_TOPICS = [
  'The impact of large language models on software engineering',
  'Climate change adaptation strategies in coastal cities',
  'Quantum computing applications in cryptography',
  'CRISPR gene editing in cancer treatment',
]

export function NewResearchPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [topic, setTopic] = useState('')
  const [depth, setDepth] = useState<ResearchDepth>('standard')
  const [citationStyle, setCitationStyle] = useState<CitationStyle>('apa')

  const { mutate, isPending, error } = useMutation({
    mutationFn: () => researchApi.start({ topic: topic.trim(), depth, citation_style: citationStyle }),
    onSuccess: (session) => {
      queryClient.invalidateQueries({ queryKey: ['research'] })
      navigate(`/research/${session.id}`)
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!topic.trim()) return
    mutate()
  }

  return (
    <div className="p-8 max-w-3xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 text-primary mb-2">
          <Brain className="w-5 h-5" />
          <span className="text-sm font-medium">Multi-Agent Research</span>
        </div>
        <h1 className="font-display font-bold text-3xl text-foreground">Start New Research</h1>
        <p className="text-muted-foreground mt-1.5">
          Seven specialized AI agents will collaborate to research your topic, verify sources, and generate a comprehensive report.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Topic */}
        <div className="space-y-2">
          <Label htmlFor="topic">Research Topic</Label>
          <Textarea
            id="topic"
            placeholder="Describe what you want to research..."
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="min-h-[100px] text-sm resize-none"
            required
          />
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_TOPICS.map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTopic(t)}
                className="text-xs px-2.5 py-1 rounded-full border border-border hover:border-primary/40 text-muted-foreground hover:text-foreground transition-all"
              >
                {t.length > 45 ? t.slice(0, 45) + '…' : t}
              </button>
            ))}
          </div>
        </div>

        {/* Depth */}
        <div className="space-y-3">
          <Label>Research Depth</Label>
          <div className="grid grid-cols-3 gap-3">
            {DEPTH_OPTIONS.map(({ value, label, description, icon: Icon }) => (
              <button
                key={value}
                type="button"
                onClick={() => setDepth(value)}
                className={cn(
                  'p-4 rounded-lg border text-left transition-all space-y-2',
                  depth === value
                    ? 'border-primary/60 bg-primary/10 shadow-[0_0_0_1px_hsl(var(--primary)/0.3)]'
                    : 'border-border hover:border-primary/30 bg-card/50'
                )}
              >
                <Icon className={cn('w-5 h-5', depth === value ? 'text-primary' : 'text-muted-foreground')} />
                <div>
                  <div className="text-sm font-semibold text-foreground">{label}</div>
                  <div className="text-xs text-muted-foreground mt-0.5">{description}</div>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Citation style */}
        <div className="space-y-3">
          <Label>Citation Style</Label>
          <div className="grid grid-cols-3 gap-3">
            {CITATION_OPTIONS.map(({ value, label, example }) => (
              <button
                key={value}
                type="button"
                onClick={() => setCitationStyle(value)}
                className={cn(
                  'p-3 rounded-lg border text-left transition-all',
                  citationStyle === value
                    ? 'border-primary/60 bg-primary/10'
                    : 'border-border hover:border-primary/30 bg-card/50'
                )}
              >
                <div className="text-sm font-semibold text-foreground mb-1">{label}</div>
                <div className="text-[10px] text-muted-foreground font-mono leading-relaxed">{example}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Error */}
        {error && (
          <p className="text-xs text-destructive bg-destructive/10 border border-destructive/20 rounded-md px-3 py-2">
            {(error as any)?.response?.data?.detail ?? 'Failed to start research. Please try again.'}
          </p>
        )}

        {/* Submit */}
        <Button
          type="submit"
          disabled={isPending || !topic.trim()}
          className="w-full h-11 gap-2 text-base"
        >
          {isPending ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Starting research...</>
          ) : (
            <><Sparkles className="w-4 h-4" /> Start Research</>
          )}
        </Button>
      </form>
    </div>
  )
}

import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

export function formatRelativeTime(dateStr: string): string {
  const now = Date.now()
  const then = new Date(dateStr).getTime()
  const diff = now - then

  if (diff < 60_000) return 'just now'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)}m ago`
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)}h ago`
  return formatDate(dateStr)
}

export function truncate(str: string, max: number): string {
  return str.length > max ? str.slice(0, max) + '…' : str
}

export function statusColor(status: string): string {
  switch (status) {
    case 'completed': return 'text-emerald-400'
    case 'running': return 'text-blue-400'
    case 'failed': return 'text-red-400'
    case 'pending': return 'text-muted-foreground'
    default: return 'text-muted-foreground'
  }
}

export function statusBg(status: string): string {
  switch (status) {
    case 'completed': return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
    case 'running': return 'bg-blue-500/10 text-blue-400 border-blue-500/20'
    case 'failed': return 'bg-red-500/10 text-red-400 border-red-500/20'
    case 'pending': return 'bg-muted/50 text-muted-foreground border-border'
    default: return 'bg-muted/50 text-muted-foreground border-border'
  }
}

import { useEffect, useRef } from 'react'
import { createResearchWebSocket } from '@/services/api'
import { useResearchProgressStore } from '@/stores/researchStore'
import type { ProgressEvent } from '@/types'

export function useResearchWebSocket(researchId: string | null, enabled: boolean = true) {
  const wsRef = useRef<WebSocket | null>(null)
  const { handleProgressEvent, setConnected, setResearchId } = useResearchProgressStore()

  useEffect(() => {
    if (!researchId || !enabled) return

    setResearchId(researchId)

    const ws = createResearchWebSocket(researchId)
    wsRef.current = ws

    ws.onopen = () => {
      setConnected(true)
      console.log(`[WS] Connected: ${researchId}`)
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as ProgressEvent
        if (data.type === 'ping') return
        handleProgressEvent(data)
      } catch (e) {
        console.warn('[WS] Parse error:', e)
      }
    }

    ws.onerror = (error) => {
      console.error('[WS] Error:', error)
      setConnected(false)
    }

    ws.onclose = () => {
      setConnected(false)
      console.log(`[WS] Disconnected: ${researchId}`)
    }

    return () => {
      if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
        ws.close()
      }
    }
  }, [researchId, enabled])

  const disconnect = () => {
    wsRef.current?.close()
    setConnected(false)
  }

  return { disconnect }
}

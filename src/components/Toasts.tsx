import { useEffect, useRef } from 'react'

export type Toast = { id: number; text: string; tone: 'ok' | 'warn' | 'info' }

const TTL_MS = 3500

type Timer = { start: number; remaining: number; handle: ReturnType<typeof setTimeout> | null; held: boolean }

/** Live feedback region; hover pauses the dismissal timer and leaving resumes the remainder (sonner). */
export default function Toasts({ items, onDismiss }: { items: Toast[]; onDismiss(id: number): void }) {
  const timers = useRef(new Map<number, Timer>())

  useEffect(() => {
    const map = timers.current
    for (const t of items) if (!map.has(t.id)) map.set(t.id, { start: Date.now(), remaining: TTL_MS, handle: null, held: false })
    for (const [id, rec] of [...map]) {
      if (!items.some(t => t.id === id)) {
        if (rec.handle !== null) clearTimeout(rec.handle)
        map.delete(id)
      }
    }
    for (const t of items) {
      const rec = map.get(t.id)
      if (rec !== undefined && rec.handle === null && !rec.held) rec.handle = setTimeout(() => onDismiss(t.id), rec.remaining)
    }
    return () => {
      for (const rec of map.values()) {
        if (rec.handle !== null) {
          clearTimeout(rec.handle)
          rec.handle = null
          rec.remaining = Math.max(200, rec.remaining - (Date.now() - rec.start))
          rec.start = Date.now()
        }
      }
    }
  }, [items, onDismiss])

  const hold = (id: number) => {
    const rec = timers.current.get(id)
    if (rec === undefined || rec.handle === null) return
    clearTimeout(rec.handle)
    rec.handle = null
    rec.held = true
    rec.remaining = Math.max(200, rec.remaining - (Date.now() - rec.start))
  }
  const release = (id: number) => {
    const rec = timers.current.get(id)
    if (rec === undefined || rec.handle !== null || !rec.held) return
    rec.held = false
    rec.start = Date.now()
    rec.handle = setTimeout(() => onDismiss(id), rec.remaining)
  }

  const holdAll = () => { for (const id of timers.current.keys()) hold(id) }
  const releaseAll = () => { for (const id of timers.current.keys()) release(id) }

  return (
    <div className="toasts" role="status" aria-live="polite" onMouseEnter={holdAll} onMouseLeave={releaseAll}>
      {items.map(t => (
        <p key={t.id} className={`toast toast--${t.tone}`}>
          {t.text}
        </p>
      ))}
    </div>
  )
}
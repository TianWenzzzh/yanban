import { useState, type FormEvent, type KeyboardEvent } from 'react'

const MAX_QUERY_CHARS = 120

type Props = {
  loading: boolean
  /** One-line receipt for the `role="status"` region (running / success / cached wording). */
  statusText: string
  onSubmit(query: string): void
  initialQuery?: string
  /** After a conversation starts the composer collapses to a single-row bottom-center input. */
  compact?: boolean
}

export default function TopicSearch({ loading, statusText, onSubmit, initialQuery = '', compact = false }: Props) {
  const [value, setValue] = useState(initialQuery)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = value.trim()
    if (query === '') return
    onSubmit(query)
  }

  // Enter is handled here so a deliberate new query can still supersede a running search
  // while the submit button itself stays disabled against double clicks.
  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.nativeEvent.isComposing || event.key !== 'Enter' || event.shiftKey || event.ctrlKey || event.metaKey) return
    event.preventDefault()
    const query = value.trim()
    if (query === '') return
    onSubmit(query)
  }

  return (
    <form className={`topic-search ask${compact ? ' topic-search--compact' : ''}`} onSubmit={handleSubmit}>
      <div className="ask__field">
        <label className="visually-hidden" htmlFor="topic-query">课题关键词</label>
        <textarea
          id="topic-query"
          name="q"
          rows={compact ? 1 : 2}
          value={value}
          maxLength={MAX_QUERY_CHARS}
          autoComplete="off"
          placeholder={compact ? '继续追问或输入新课题…' : '用一句话描述你的课题，例如：比较推理型与工具调用型 agent 的方法差异'}
          onChange={event => setValue(event.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button type="submit" className="btn--primary" disabled={loading || value.trim() === ''}>发送</button>
      </div>
      <p role="status" aria-live="polite" data-state={loading ? 'loading' : 'idle'} className={compact ? 'visually-hidden' : undefined}>{statusText}</p>
    </form>
  )
}

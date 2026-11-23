import { useState, type FormEvent, type KeyboardEvent } from 'react'

const MAX_QUERY_CHARS = 120

type Props = {
  loading: boolean
  /** One-line receipt for the `role="status"` region (running / success / cached wording). */
  statusText: string
  onSubmit(query: string): void
}

export default function TopicSearch({ loading, statusText, onSubmit }: Props) {
  const [value, setValue] = useState('')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = value.trim()
    if (query === '') return
    onSubmit(query)
  }

  // Enter is handled here so a deliberate new query can still supersede a running search
  // while the submit button itself stays disabled against double clicks.
  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key !== 'Enter' || event.ctrlKey || event.metaKey) return
    event.preventDefault()
    const query = value.trim()
    if (query === '') return
    onSubmit(query)
  }

  return (
    <form className="topic-search" onSubmit={handleSubmit}>
      <div className="topic-search__row">
        <label htmlFor="topic-query">课题关键词</label>
        <input
          id="topic-query"
          name="q"
          type="text"
          value={value}
          maxLength={MAX_QUERY_CHARS}
          autoComplete="off"
          placeholder="例如：language agents"
          onChange={event => setValue(event.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button type="submit" disabled={loading}>检索</button>
      </div>
      <p className="topic-search__hint">检索词会送往本站文献 Function，结果只保存在这台设备。</p>
      <p role="status" aria-live="polite" data-state={loading ? 'loading' : 'idle'}>{statusText}</p>
    </form>
  )
}

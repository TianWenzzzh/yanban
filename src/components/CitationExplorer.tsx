import { useEffect, useRef, useState } from 'react'
import { CITATIONS_ERROR_TEXT, fetchCitations } from '../lib/api'
import { selectCitationsToAdd, type CitationWork } from '../../functions/core/citations'
import { MAX_COMPARE_PAPERS } from '../../functions/shared/config/limits'
import './CitationExplorer.css'

type Props = {
  /** OpenAlex id of the source paper whose referenced_works are explored. */
  workId: string
  /** Ids of the papers currently selected for comparison (to mark already-added rows). */
  selectedIds: string[]
  selectedCount: number
  onAdd(work: CitationWork): void
}

type State =
  | { phase: 'loading' }
  | { phase: 'error'; text: string }
  | { phase: 'ready'; citations: CitationWork[] }

export default function CitationExplorer({ workId, selectedIds, selectedCount, onAdd }: Props) {
  const [state, setState] = useState<State>({ phase: 'loading' })
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    abortRef.current = controller
    setState({ phase: 'loading' })
    void fetchCitations(workId, controller.signal).then(outcome => {
      if (controller.signal.aborted) return
      if (outcome.kind === 'ok') setState({ phase: 'ready', citations: outcome.citations })
      else if (outcome.kind === 'error') setState({ phase: 'error', text: CITATIONS_ERROR_TEXT[outcome.code] })
    })
    return () => controller.abort()
  }, [workId])

  if (state.phase === 'loading') return <p className="citations__status" role="status">正在探索相关文献…</p>
  if (state.phase === 'error') return <p className="citations__status" role="status">{state.text}</p>
  if (state.citations.length === 0) return <p className="citations__status" role="status">这篇文献暂无可探索的参考文献。</p>

  const full = selectedCount >= MAX_COMPARE_PAPERS
  return (
    <div className="citations">
      <p className="citations__hint">参考文献 · 按被引次数排序（数据来自 OpenAlex，非实时模型生成）</p>
      <ol className="citations__list">
        {state.citations.map(work => {
          const already = selectedIds.includes(work.id)
          const addable = selectCitationsToAdd([work], selectedIds, selectedCount).length > 0
          const label = already ? '已加入' : full ? '比较已满' : '加入比较'
          const ariaLabel = already
            ? `《${work.title}》已加入比较`
            : full ? `比较已满，无法加入《${work.title}》` : `把《${work.title}》加入比较`
          return (
            <li key={work.id} className="citations__item">
              <span className="citations__title">
                <a href={work.url} target="_blank" rel="noreferrer noopener">{work.title}</a>
              </span>
              <span className="citations__meta">被引 {work.citedByCount}{work.year !== null ? ` · ${work.year}` : ''}</span>
              <button
                type="button"
                disabled={!addable}
                onClick={() => onAdd(work)}
                aria-label={ariaLabel}
              >
                {label}
              </button>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
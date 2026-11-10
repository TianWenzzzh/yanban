import type { ChangeEvent } from 'react'

import type { PaperFilter } from '../../functions/core/export'
import type { Paper, PaperSource, PaperStatus } from '../../functions/core/paper'

const STATUS_OPTIONS: { value: PaperStatus; label: string }[] = [
  { value: 'unread', label: '未读' },
  { value: 'read', label: '已读' },
  { value: 'favorite', label: '收藏' },
  { value: 'excluded', label: '已排除' },
]

const FILTER_OPTIONS: { value: PaperFilter; label: string }[] = [
  { value: 'all', label: '全部（不含已排除）' },
  { value: 'unread', label: '未读' },
  { value: 'read', label: '已读' },
  { value: 'favorite', label: '收藏' },
  { value: 'excluded', label: '已排除' },
]

const SOURCE_LABELS: Record<PaperSource, string> = {
  crossref: 'Crossref', openalex: 'OpenAlex', arxiv: 'arXiv', sample: '冻结示例',
}

export type PendingExclusion = { key: string; reason: string } | null

type Props = {
  /** Already filtered by `visiblePapers`, the same array the export path consumes. */
  papers: Paper[]
  filter: PaperFilter
  pending: PendingExclusion
  emptyText: string
  loading: boolean
  sourceNote: string | null
  onFilterChange(filter: PaperFilter): void
  onStatusChange(key: string, status: PaperStatus): void
  onReasonChange(key: string, reason: string): void
  onExcludeCommit(key: string, reason: string): void
  onExcludeCancel(): void
  onRestore(key: string): void
}

export default function PaperLibrary({
  papers, filter, pending, emptyText, loading, sourceNote,
  onFilterChange, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
}: Props) {
  return (
    <section className="library" aria-labelledby="library-title" aria-busy={loading}>
      <div className="library__bar">
        <h2 id="library-title">文献库</h2>
        <div className="library__filter">
          <label htmlFor="paper-filter">论文筛选</label>
          <select
            id="paper-filter"
            value={filter}
            onChange={(event: ChangeEvent<HTMLSelectElement>) => onFilterChange(event.target.value as PaperFilter)}
          >
            {FILTER_OPTIONS.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
          </select>
        </div>
        <p className="library__count">当前 {papers.length} 篇</p>
        {sourceNote !== null && <p className="library__note">{sourceNote}</p>}
      </div>

      {papers.length === 0
        ? <p className="library__empty">{emptyText}</p>
        : (
          <ul className="library__list">
            {papers.map(paper => (
              <li key={paper.key}>
                <PaperItem
                  paper={paper}
                  pending={pending}
                  onStatusChange={onStatusChange}
                  onReasonChange={onReasonChange}
                  onExcludeCommit={onExcludeCommit}
                  onExcludeCancel={onExcludeCancel}
                  onRestore={onRestore}
                />
              </li>
            ))}
          </ul>
        )}
    </section>
  )
}

function PaperItem({
  paper, pending, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
}: { paper: Paper } & Pick<Props,
'pending' | 'onStatusChange' | 'onReasonChange' | 'onExcludeCommit' | 'onExcludeCancel' | 'onRestore'>) {
  const isPending = pending?.key === paper.key
  const selectedStatus: PaperStatus = isPending ? 'excluded' : paper.status
  const reason = isPending ? (pending?.reason ?? '') : paper.exclusionReason
  const showReason = isPending || paper.status === 'excluded'
  const selectId = `status-${paper.key}`
  const reasonId = `reason-${paper.key}`
  const titleId = `paper-${paper.key}`

  return (
    <article className="paper" aria-labelledby={titleId}>
      <h3 id={titleId} className="paper__title">
        <a href={paper.url} target="_blank" rel="noreferrer noopener">{paper.title}</a>
      </h3>
      <p className="paper__meta">
        {paper.authors.length > 0 ? paper.authors.join('、') : '作者未知'}
        {' · '}{paper.year ?? '年份未知'}
        {' · '}{SOURCE_LABELS[paper.source]}
      </p>
      {paper.doi !== null && paper.doi !== '' && <p className="paper__doi">DOI：{paper.doi}</p>}
      <p className="paper__abstract">{paper.abstract === '' ? '暂无摘要。' : paper.abstract}</p>

      <div className="paper__actions">
        <label htmlFor={selectId}>
          阅读状态<span className="visually-hidden">（《{paper.title}》）</span>
        </label>
        <select
          id={selectId}
          value={selectedStatus}
          onChange={event => onStatusChange(paper.key, event.target.value as PaperStatus)}
        >
          {STATUS_OPTIONS.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>

        {showReason && (
          <div className="paper__exclusion">
            <label htmlFor={reasonId}>
              排除理由<span className="visually-hidden">（《{paper.title}》）</span>
            </label>
            <input
              id={reasonId}
              type="text"
              value={reason}
              maxLength={200}
              placeholder="例如：不相关"
              onChange={event => onReasonChange(paper.key, event.target.value)}
            />
            <button type="button" onClick={() => onExcludeCommit(paper.key, reason.trim())}>保存排除理由</button>
            {isPending && <button type="button" onClick={onExcludeCancel}>取消</button>}
            {paper.status === 'excluded' && (
              <button type="button" aria-label={`恢复《${paper.title}》为未读`} onClick={() => onRestore(paper.key)}>
                恢复
              </button>
            )}
            {isPending && paper.status !== 'excluded' && (
              <span className="paper__pending">保存后这篇会移到「已排除」。</span>
            )}
          </div>
        )}
      </div>
    </article>
  )
}

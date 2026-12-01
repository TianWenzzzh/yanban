import { useEffect, useMemo, useState, type ChangeEvent } from 'react'

import { relevanceScore } from '../../functions/core/rank'
import { isRetractedOrUpdated } from '../../functions/core/evalcard'
import type { PaperFilter } from '../../functions/core/export'
import type { Paper, PaperSource, PaperStatus } from '../../functions/core/paper'
import type { CitationWork } from '../../functions/core/citations'
import Skeleton from './Skeleton'
import CitationExplorer from './CitationExplorer'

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

const SORT_OPTIONS = [
  { value: 'relevance', label: '相关度' },
  { value: 'year', label: '年份（新→旧）' },
  { value: 'source', label: '来源' },
] as const
type SortKey = typeof SORT_OPTIONS[number]['value']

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
  query: string
  showSampleCta: boolean
  onFilterChange(filter: PaperFilter): void
  onStatusChange(key: string, status: PaperStatus): void
  onReasonChange(key: string, reason: string): void
  onExcludeCommit(key: string, reason: string): void
  onExcludeCancel(): void
  onRestore(key: string): void
  onOpenSample(): void
  onDeepRead(paper: Paper): void
  onOpenReading(paper: Paper): void
  onBulkPick(keys: string[]): void
  onAddCitation(work: CitationWork): void
  selectedIds: string[]
  selectedCount: number
}

export default function PaperLibrary({
  papers, filter, pending, emptyText, loading, sourceNote, query, showSampleCta,
  onFilterChange, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
  onOpenSample, onDeepRead, onOpenReading, onBulkPick, onAddCitation, selectedIds, selectedCount,
}: Props) {
  const [sort, setSort] = useState<SortKey>('relevance')
  const [picked, setPicked] = useState<Set<string>>(new Set())

  useEffect(() => {
    setPicked(prev => {
      const next = new Set([...prev].filter(key => papers.some(paper => paper.key === key)))
      return next.size === prev.size ? prev : next
    })
  }, [papers])

  const sorted = useMemo(() => {
    const list = [...papers]
    if (sort === 'year') list.sort((a, b) => (b.year ?? 0) - (a.year ?? 0))
    else if (sort === 'source') list.sort((a, b) => a.source.localeCompare(b.source))
    else list.sort((a, b) => relevanceScore(b, query) - relevanceScore(a, query))
    return list
  }, [papers, sort, query])

  const togglePick = (key: string) => setPicked(prev => {
    const next = new Set(prev)
    if (next.has(key)) next.delete(key)
    else next.add(key)
    return next
  })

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
        <div className="library__filter">
          <label htmlFor="paper-sort">排序</label>
          <select id="paper-sort" value={sort} onChange={(event: ChangeEvent<HTMLSelectElement>) => setSort(event.target.value as SortKey)}>
            {SORT_OPTIONS.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
          </select>
        </div>
        <p className="library__count">当前 {papers.length} 篇</p>
        <button
          type="button"
          disabled={picked.size === 0}
          onClick={() => { onBulkPick([...picked]); setPicked(new Set()) }}
        >
          加入比较
        </button>
        {sourceNote !== null && <p className="library__note">{sourceNote}</p>}
      </div>

      {loading && papers.length === 0
        ? (
          <ul className="library__list" aria-hidden="true">
            {[0, 1, 2].map(i => (
              <li key={i} className="paper">
                <Skeleton className="skeleton--title" />
                <Skeleton className="skeleton--meta" />
                <Skeleton className="skeleton--line" />
                <Skeleton className="skeleton--line" />
              </li>
            ))}
          </ul>
        )
        : papers.length === 0
          ? (
            <div className="empty-state">
              <p className="library__empty">{emptyText}</p>
              {showSampleCta && <button type="button" aria-label="从文献库空态打开示例课题" onClick={onOpenSample}>打开示例课题</button>}
            </div>
          )
          : (
            <ul className="library__list">
              {sorted.map(paper => (
                <li key={paper.key}>
                  <PaperItem
                    paper={paper}
                    pending={pending}
                    picked={picked.has(paper.key)}
                    onPick={() => togglePick(paper.key)}
                    onStatusChange={onStatusChange}
                    onReasonChange={onReasonChange}
                    onExcludeCommit={onExcludeCommit}
                    onExcludeCancel={onExcludeCancel}
                    onRestore={onRestore}
                    onDeepRead={onDeepRead}
                    onOpenReading={onOpenReading}
                    onAddCitation={onAddCitation}
                    selectedIds={selectedIds}
                    selectedCount={selectedCount}
                  />
                </li>
              ))}
            </ul>
          )}
    </section>
  )
}

function PaperItem({
  paper, pending, picked, onPick, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
  onDeepRead, onOpenReading, onAddCitation, selectedIds, selectedCount,
}: {
  paper: Paper
  pending: PendingExclusion
  picked: boolean
  onPick(): void
} & Pick<Props,
'onStatusChange' | 'onReasonChange' | 'onExcludeCommit' | 'onExcludeCancel' | 'onRestore' | 'onDeepRead' | 'onOpenReading' | 'onAddCitation' | 'selectedIds' | 'selectedCount'>) {
  const [abstractOpen, setAbstractOpen] = useState(false)
  const [citationsOpen, setCitationsOpen] = useState(false)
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
        <input
          type="checkbox"
          className="paper__pick"
          checked={picked}
          onChange={onPick}
          disabled={isRetractedOrUpdated(paper)}
          aria-label={`选择《${paper.title}》加入比较`}
        />
        <a
          className="paper__title-link"
          href={paper.url}
          target="_blank"
          rel="noreferrer noopener"
          onClick={event => { event.preventDefault(); onOpenReading(paper) }}
        >{paper.title}</a>
        {isRetractedOrUpdated(paper) && <span className="badge badge--retracted">{paper.retracted === true ? '已撤稿' : '有撤稿/更正通知'}</span>}
      </h3>
      <p className="paper__meta">
        {paper.authors.length > 0 ? paper.authors.join('、') : '作者未知'}
        {' · '}{paper.year ?? '年份未知'}
        {' · '}{SOURCE_LABELS[paper.source]}
        {' · '}被引 {paper.citedBy ?? '未知'}
        {' · '}FWCI {paper.fwci ?? '未知'}
        {' · '}{paper.venue ?? 'venue 未知'}
        {' · '}OA {paper.oa === true ? '是' : paper.oa === false ? '否' : '未知'}
      </p>
      {paper.doi !== null && paper.doi !== '' && <p className="paper__doi">DOI：{paper.doi}</p>}
      <p className={abstractOpen ? 'paper__abstract' : 'paper__abstract paper__abstract--clamped'}>{paper.abstract === '' ? '暂无摘要。' : paper.abstract}</p>
      {paper.abstract !== '' && (
        <button
          type="button"
          aria-expanded={abstractOpen}
          aria-label={`${abstractOpen ? '收起' : '展开'}摘要：《${paper.title}》`}
          onClick={() => setAbstractOpen(open => !open)}
        >
          {abstractOpen ? '收起摘要' : '展开摘要'}
        </button>
      )}
      {paper.abstract !== '' && (
        <button type="button" aria-label={`逐句精读《${paper.title}》`} onClick={() => onDeepRead(paper)}>
          逐句精读
        </button>
      )}

      {paper.source === 'openalex' && (
        <>
          <button
            type="button"
            aria-expanded={citationsOpen}
            aria-controls={`citations-${paper.key}`}
            aria-label={`${citationsOpen ? '收起' : '探索'}《${paper.title}》的相关文献`}
            onClick={() => setCitationsOpen(open => !open)}
          >
            {citationsOpen ? '收起相关文献' : '找相关文献'}
          </button>
          <div id={`citations-${paper.key}`} hidden={!citationsOpen}>
            {citationsOpen && (
              <CitationExplorer
                workId={paper.id}
                selectedIds={selectedIds}
                selectedCount={selectedCount}
                onAdd={onAddCitation}
              />
            )}
          </div>
        </>
      )}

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
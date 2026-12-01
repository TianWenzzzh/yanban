import { useState, type ReactNode } from 'react'

import type { ComparisonMatrix } from '../../functions/core/matrix'
import type { Paper, PaperSource } from '../../functions/core/paper'
import type { Project } from '../../functions/core/project'

export type ConversationThreadProps = {
  project: Project
  attemptQuery: string
  loading: boolean
  statusText: string
  failureContent: ReactNode
  recommendations: Paper[]
  matrix: ComparisonMatrix | null
  matrixStatus: string
  failedSources?: PaperSource[]
  onAdopt?(keys: string[]): void
  onOpenMatrix?(): void
  onSuggestion?(text: string): void
  onOpenReading(paper: Paper): void
  library: ReactNode
}

const LIVE_SOURCES: PaperSource[] = ['crossref', 'openalex', 'arxiv']
const SOURCE_LABELS: Record<PaperSource, string> = {
  crossref: 'Crossref', openalex: 'OpenAlex', arxiv: 'arXiv', sample: '冻结示例',
}

/** A persistent multi-turn projection: earlier rounds stay frozen; the latest round is live. */
export default function ConversationThread({
  project, attemptQuery, loading, statusText, failureContent, recommendations, matrix, matrixStatus, failedSources = [], onAdopt, onOpenMatrix, onSuggestion, onOpenReading, library,
}: ConversationThreadProps) {
  const query = attemptQuery
  const [processOpen, setProcessOpen] = useState(false)
  const previousResults = project.pendingQuery !== undefined && project.papers.length > 0
  if (query.trim() === '') return null
  // A frozen sample never sends a comparison, so it must not offer an adoption action either.
  const canAdopt = project.mode !== 'sample' && !loading && failureContent === null && !previousResults && recommendations.length >= 2
  const highlight = (recommendations.length > 0 ? recommendations : project.papers).slice(0, 6)

  const turns = project.turns ?? []
  const last = turns[turns.length - 1]
  const lastIsCurrent = !loading && failureContent === null && last !== undefined && last.query === query && project.query === query
  const frozen = lastIsCurrent ? turns.slice(0, -1) : turns

  return (
    <ol className="conversation__messages" aria-label="当前课题会话">
      {frozen.map(turn => (
        <li key={turn.id} className="conversation__turn">
          <div className="message-row message-row--user">
            <p className="message__sender">你</p>
            <div className="message message--user-frozen">{turn.query}</div>
          </div>
          <div className="message message--agent-frozen" aria-label="研伴上一轮">
            <p className="conversation__role">研伴 · 上一轮</p>
            <p className="message__summary">{turn.summary}</p>
            {turn.refs.length > 0 && (
              <details className="message__refs">
                <summary>研伴这轮参考了 {turn.paperKeys.length} 条记录（点开看是哪几条）</summary>
                <ul>
                  {turn.refs.map(ref => <li key={ref.key}>《{ref.title}》</li>)}
                </ul>
              </details>
            )}
            {onSuggestion !== undefined && turn.suggestions.length > 0 && (
              <div className="message__chips" role="group" aria-label="追问建议">
                {turn.suggestions.map(text => (
                  <button key={text} type="button" className="chip" onClick={() => onSuggestion(text)}>{text}</button>
                ))}
              </div>
            )}
          </div>
        </li>
      ))}
      <li className="message-row message-row--user">
        <p className="message__sender">你</p>
        <div className="message message--user">{query}</div>
      </li>
      <li className="message message--agent" aria-label="研伴">
        <p className="conversation__role">研伴 · 检索与筛选结果</p>
        {loading && <p className="message__status"><span className="message__grip" aria-hidden="true">⠿</span>正在检索三源文献</p>}
        {statusText !== '' && <p className="message__status"><span className="message__grip" aria-hidden="true">⠿</span>{statusText}</p>}
        {!loading && project.mode !== 'sample' && project.papers.length > 0 && (
          <div className="message__process-wrap">
            <button type="button" className="message__process-toggle" aria-expanded={processOpen} onClick={() => setProcessOpen(open => !open)}>
              <span className="message__grip" aria-hidden="true">⠿</span>检索过程 · 三源<span className={`message__chevron${processOpen ? ' open' : ''}`} aria-hidden="true">›</span>
            </button>
            {processOpen && (
              <ul className="message__process-list">
                {LIVE_SOURCES.map(source => (
                  <li key={source}>{source}：{failedSources.includes(source) ? '未返回' : '已返回'}</li>
                ))}
              </ul>
            )}
          </div>
        )}
        {failureContent}
        {!loading && failureContent === null && project.papers.length > 0 && (
          <p className="message__recommendation">
            {previousResults
              ? (recommendations.length >= 2
                ? `旧课题「${project.query}」的缓存推荐 ${recommendations.length} 篇论文，仅供核对。`
                : `旧课题「${project.query}」的缓存中，可比较论文不足 2 篇。`)
              : (recommendations.length >= 2
                ? `按当前课题相关度推荐 ${recommendations.length} 篇论文，可在文献详情中核对。`
                : '有摘要且未撤稿、未排除的论文不足 2 篇，暂无法形成比较建议。')}
          </p>
        )}
        {!loading && matrix !== null && (
          <p className="message__matrix">{matrixStatus}</p>
        )}
        <div className="message__actions">
          {canAdopt && onAdopt !== undefined && (
            <button type="button" className="message__adopt" onClick={() => onAdopt(recommendations.map(paper => paper.key))}>
              采用推荐并比较
            </button>
          )}
          {!loading && matrix !== null && onOpenMatrix !== undefined && (
            <button type="button" className="message__open-matrix" onClick={onOpenMatrix}>查看矩阵和证据</button>
          )}
          <button
            type="button"
            className="message__copy"
            aria-label="复制研伴回复"
            onClick={event => {
              const node = event.currentTarget.closest('.message--agent') as HTMLElement | null
              if (node && navigator.clipboard) void navigator.clipboard.writeText(node.innerText)
            }}
          >复制</button>
        </div>
        {!loading && failureContent === null && project.papers.length > 0 && (
          <div className="message__papers">
            <p className="message__papers-label">检索到 {project.papers.length} 篇文献 · 点标题进入阅读窗精读批注</p>
            <ul className="message__papers-list">
              {highlight.map(paper => (
                <li key={paper.key} className="message__paper">
                  <button type="button" className="message__paper-title" onClick={() => onOpenReading(paper)}>{paper.title}</button>
                  <span className="message__paper-meta">{SOURCE_LABELS[paper.source]} · {paper.year ?? '年份未知'}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <details className="message__library">
          <summary>文献详情（{project.papers.length} 篇）</summary>
          <div id="library" className="conversation__answer">{library}</div>
        </details>
      </li>
    </ol>
  )
}

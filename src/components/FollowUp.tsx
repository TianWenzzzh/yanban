import type { Paper, PaperSource } from '../../functions/core/paper'

/** The follow-up list never shows more than this many rows; the rest collapse into 另有 N 篇. */
export const MAX_FRESH_SHOWN = 12

const SOURCE_LABELS: Record<PaperSource, string> = {
  crossref: 'Crossref', openalex: 'OpenAlex', arxiv: 'arXiv', sample: '冻结示例',
}

type Props = {
  /** Sample projects and projects without a query cannot be re-checked. */
  disabled: boolean
  loading: boolean
  /** One-line receipt for the `role="status"` region. */
  statusText: string
  failureText: string | null
  attributionText: string | null
  /** The full fresh list from `applyCheck`; this component caps the rendered rows. */
  fresh: Paper[]
  failedSources: PaperSource[]
  lastCheckedAt: string | null
  diffSummary: { stillVisible: number; excluded: number } | null
  onCheck(): void
}

/**
 * Manual follow-up: the user clicks to re-run the current query and `applyCheck` reports only the
 * papers unseen since the last check. Nothing is pushed automatically and nothing runs on load.
 */
export default function FollowUp({
  disabled, loading, statusText, failureText, attributionText, fresh, failedSources, lastCheckedAt, diffSummary, onCheck,
}: Props) {
  const shown = fresh.slice(0, MAX_FRESH_SHOWN)
  const overflow = fresh.length - shown.length

  return (
    <section className="follow-up" aria-labelledby="follow-up-title" aria-busy={loading}>
      <h2 id="follow-up-title">追新</h2>
      <p className="follow-up__hint">不会自动推送，点击时检查。按当前课题的检索式复查，只报告相对已见集合的新文献。</p>

      <div className="follow-up__submit">
        <button type="button" className="btn--primary" onClick={onCheck} disabled={disabled || loading}>检查新文献</button>
        <p role="status" aria-live="polite" data-state={loading ? 'loading' : 'idle'}>{statusText}</p>
      </div>

      {lastCheckedAt !== null && <p className="follow-up__stamp">上次检查：{lastCheckedAt}</p>}
      {diffSummary !== null && (
        <p className="follow-up__diff" aria-label="追新分组">
          新增 {fresh.length} · 仍可见 {diffSummary.stillVisible} · 已排除 {diffSummary.excluded}
        </p>
      )}
      {failureText !== null && (
        <>
          <p role="alert" className="alert">{failureText}</p>
          {attributionText !== null && <p className="failure-attribution">{attributionText}</p>}
        </>
      )}
      {failedSources.length > 0 && (
        <p className="follow-up__sources">
          部分来源未返回：{failedSources.map(source => SOURCE_LABELS[source]).join('、')}，结果可能不完整。
        </p>
      )}

      {fresh.length === 0
        ? null
        : (
          <>
            <ul className="follow-up__list" aria-label="新文献列表">
              {shown.map(paper => (
                <li key={paper.key} className="follow-up__item">
                  <a href={paper.url} target="_blank" rel="noreferrer noopener">{paper.title}</a>
                </li>
              ))}
            </ul>
            {overflow > 0 && <p className="follow-up__overflow">另有 {overflow} 篇</p>}
          </>
        )}
    </section>
  )
}
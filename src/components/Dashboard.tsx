import type { DashboardStats } from '../../functions/core/dashboard'

const SOURCE_LABEL: Record<string, string> = {
  crossref: 'Crossref', openalex: 'OpenAlex', arxiv: 'arXiv', sample: '冻结示例',
}

function Bar({ label, value, max }: { label: string; value: number; max: number }) {
  const pct = max > 0 ? Math.round((value / max) * 100) : 0
  return (
    <div className="dash__row">
      <span className="dash__label">{label}</span>
      <span className="dash__bar" role="img" aria-label={`${label}：${value}`}>
        <span className="dash__fill" style={{ width: `${pct}%` }} />
      </span>
      <span className="dash__value">{value}</span>
    </div>
  )
}

/** T16 V1: pure CSS bars, zero chart dependency; all values come from dashboardStats(state). */
export default function Dashboard({ stats }: { stats: DashboardStats }) {
  const maxSource = Math.max(1, ...stats.sources.map(s => s.count))
  const maxExclusion = Math.max(1, ...stats.exclusions.map(e => e.count))
  return (
    <section className="dash" aria-label="课题看板">
      <h2>课题看板</h2>
      <p className="dash__meta">
        论文 {stats.paperCount} 篇 · 填格 {stats.filled}/{stats.total}
        {stats.fillRate === null ? '（尚无矩阵）' : `（${Math.round(stats.fillRate * 100)}%）`}
        {' · '}撤稿 {stats.retractedCount} · 无摘要 {stats.noAbstractCount}
      </p>
      <h3>来源贡献</h3>
      {stats.sources.length === 0 ? <p className="dash__empty">尚无文献。</p>
        : stats.sources.map(s => <Bar key={s.name} label={SOURCE_LABEL[s.name] ?? s.name} value={s.count} max={maxSource} />)}
      <h3>排除理由</h3>
      {stats.exclusions.length === 0 ? <p className="dash__empty">尚无排除。</p>
        : stats.exclusions.map(e => <Bar key={e.reason} label={e.reason} value={e.count} max={maxExclusion} />)}
    </section>
  )
}
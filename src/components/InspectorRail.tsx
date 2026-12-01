type ColumnStat = { key: string; label: string; filled: number; unknown: number }
type SourceStat = { name: string; ok: boolean | null }

type Props = {
  projectCount: number
  paperCount: number
  filled: number
  total: number
  columns: ColumnStat[]
  sources: SourceStat[]
  lastCheckedAt: string | null
  quotaLimit: number
  quotaRemaining: number | null
  customProvider?: string
}

const EVIDENCE_HUE = 'var(--site-accent)'

function pct(a: number, b: number): number {
  return b === 0 ? 0 : Math.round((a / b) * 100)
}

/** Right-hand inspector: real counts and per-column evidence coverage, direct-labelled. */
/** G5: an unreadable quota baseline is spelled out as unknown, never rendered as 0 or as the limit. */
export function quotaRemainingText(remaining: number | null, limit: number): string {
  const rest = remaining === null ? '今日剩余未知' : `今日剩余 ${remaining} 次`
  return `真实比较每日上限 ${limit} 次 · ${rest} · 服务端 fail-closed；凭据不进浏览器。`
}

export default function InspectorRail({ projectCount, paperCount, filled, total, columns, sources, lastCheckedAt, quotaLimit, quotaRemaining, customProvider }: Props) {
  const kpis = [
    { label: '本机课题', value: String(projectCount), cap: '仅存此浏览器' },
    { label: '当前论文', value: String(paperCount), cap: '含缓存与示例标识' },
    { label: '证据填格', value: `${pct(filled, total)}%`, cap: `${filled}/${total} 格有连续原文` },
    { label: '上次追新', value: lastCheckedAt === null ? '—' : lastCheckedAt.slice(5, 16).replace('T', ' '), cap: '手动触发，不自动推送' },
  ]
  return (
    <aside className="inspector" aria-label="课题概览">
      <h2 className="inspector__title">课题概览</h2>
      <div className="inspector__kpis">
        {kpis.map(k => (
          <div className="kpi" key={k.label}>
            <span className="kpi__label">{k.label}</span>
            <span className={k.label === '上次追新' ? 'kpi__value kpi__value--time' : 'kpi__value'} title={k.label === '上次追新' ? (lastCheckedAt ?? undefined) : undefined}>{k.value}</span>
            <span className="kpi__cap">{k.cap}</span>
          </div>
        ))}
      </div>
      <section className="inspector__block" aria-label="逐列证据覆盖">
        <h3>逐列证据覆盖</h3>
        {columns.length === 0
          ? <p className="inspector__empty">尚无矩阵；比较后这里按列显示覆盖度。</p>
          : (
            <ul className="coverage">
              {columns.map(c => {
                const sum = c.filled + c.unknown
                return (
                  <li key={c.key} className="coverage__row">
                    <span className="coverage__name">{c.label}</span>
                    <span className="coverage__val">{c.filled}/{sum}</span>
                    <span className="coverage__track">
                      <span className="coverage__fill" style={{ width: `${pct(c.filled, sum)}%`, background: EVIDENCE_HUE }} />
                    </span>
                  </li>
                )
              })}
            </ul>
          )}
      </section>
      <section className="inspector__block" aria-label="检索源状态">
        <h3>检索源</h3>
        <ul className="sources">
          {sources.map(s => (
            <li key={s.name} className="sources__row">
              <span className={`sources__dot sources__dot--${s.ok === null ? 'idle' : s.ok ? 'ok' : 'bad'}`} aria-hidden="true" />
              <span className="sources__name">{s.name}</span>
              <span className="sources__state">{s.ok === null ? '未检索' : s.ok ? '上次成功' : '上次未返回'}</span>
            </li>
          ))}
        </ul>
      </section>
      <p className="inspector__note">{customProvider === undefined
        ? quotaRemainingText(quotaRemaining, quotaLimit)
        : `当前使用 ${customProvider} 自定义 API · 不占本站比较配额 · Key 仅保留在当前标签页。`}</p>
    </aside>
  )
}
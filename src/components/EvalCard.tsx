import { buildEvalCard } from '../../functions/core/evalcard'
import type { Paper } from '../../functions/core/paper'

/** The evaluation card: every metric with provenance + confidence; missing = 未知/未验证. */
export default function EvalCard({ paper, grade }: { paper: Paper; grade?: string }) {
  return (
    <section aria-label="评判卡">
      <h3>评判卡 · 指标×来源×可信度</h3>
      <ul className="evalcard">
        {buildEvalCard(paper, grade).map(d => (
          <li key={d.key}>
            <span className="evalcard__label">{d.label}</span>
            <span className="evalcard__value">{d.value}</span>
            <span className={`evalcard__prov evalcard__prov--${d.confidence}`}>
              {d.provenance === 'none' ? '无来源' : d.provenance}·{d.confidence === 'official' ? '官方' : d.confidence === 'derived' ? '派生' : '未验证'}
            </span>
            {d.note !== undefined && <span className="evalcard__note">{d.note}</span>}
          </li>
        ))}
      </ul>
    </section>
  )
}
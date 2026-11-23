import { screeningCounts } from '../../functions/core/screening'
import type { Paper } from '../../functions/core/paper'

/** PRISMA-style screening boxes with real counts (asreview unlabeled arithmetic). Dedup happens in
 *  the server merge, so no duplicate count is invented here. */
export default function ScreeningFlow({ papers }: { papers: Paper[] }) {
  const c = screeningCounts(papers)
  const boxes = [
    { box: 'identified', label: '检索纳入（去重后）', n: c.identified },
    { box: 'screened', label: '已标记', n: c.screened },
    { box: 'included', label: '纳入（已读/收藏）', n: c.included },
    { box: 'unlabeled', label: '未标记', n: c.unlabeled },
  ]
  return (
    <section className="screening" aria-label="筛选流程计数">
      <h2>筛选流程</h2>
      <ol className="screening__boxes">
        {boxes.map(b => (
          <li key={b.box} className="screening__box" data-box={b.box}>
            <span className="screening__label">{b.label}</span>
            <span className="screening__n tabular-nums">{b.n}</span>
          </li>
        ))}
      </ol>
      {c.excluded.length > 0 && (
        <ul className="screening__excluded" aria-label="排除理由计数">
          {c.excluded.map(e => (
            <li key={e.reason}>
              <span className="screening__reason">{e.reason}</span>
              <span className="screening__n tabular-nums">{e.n}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="screening__note">去重在服务端合并阶段完成，此处不重复计数；未标记＝检索纳入−纳入−排除。</p>
    </section>
  )
}
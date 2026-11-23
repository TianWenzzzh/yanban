import transparency from '../demo/transparency.json'

type FillRow = { arm: string; date: string; query: string; filled: number | null; total: number | null; rate: number | null; receipt: string }

/** T16 V4: public transparency page (#/evidence). Read-only build-injected data; no requests. */
export default function TransparencyView() {
  const data = transparency as {
    generatedAt: string; gateVersion: string
    quota: { dailyCompareLimit: number; failClosed: boolean; sourceTimeoutMs: number }
    fillRateTable: FillRow[]; recall: { baseline: Record<string, number>; bm25: Record<string, number> } | null
    recallProvenance: string
    retraction: { source: string; crossref: string; action: string }
    backfill: { source: string; emptyAbstractsCloud: number; note: string }
    knownLimitations: string[]; evidencePack: string
  }
  return (
    <main className="transparency" aria-label="透明页">
      <h1>透明页 · 闸门与实测全表</h1>
      <p className="transparency__meta">生成于 {data.generatedAt} · 证据闸门 v{data.gateVersion} · 只读，不发起请求</p>

      <section aria-label="配额与 fail-closed">
        <h2>配额与 fail-closed</h2>
        <p>每日真实比较上限 {data.quota.dailyCompareLimit} 次 · 服务端 fail-closed={String(data.quota.failClosed)} · 单源超时 {data.quota.sourceTimeoutMs} ms。基线缺失/损坏记「未知」，不记 0。</p>
      </section>

      <section aria-label="填格率全表">
        <h2>填格率全表（含失败/未知行，不挑两头）</h2>
        {data.fillRateTable.length === 0 ? <p>暂无实测填格记录。</p> : (
          <table className="transparency__table">
            <thead><tr><th>臂</th><th>日期</th><th>query</th><th>filled/total</th><th>率</th></tr></thead>
            <tbody>
              {data.fillRateTable.map((row, i) => (
                <tr key={i}>
                  <td>{row.arm}</td><td>{row.date}</td><td>{row.query}</td>
                  <td>{row.filled ?? '—'}/{row.total ?? '—'}</td>
                  <td>{row.rate === null ? '—' : row.rate.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section aria-label="检索 recall">
        <h2>检索 recall@k（离线）</h2>
        {data.recall === null ? <p>{data.recallProvenance}</p> : (
          <p>baseline r1={data.recall.baseline.r1.toFixed(2)} · BM25 r1={data.recall.bm25.r1.toFixed(2)}。{data.recallProvenance}</p>
        )}
      </section>

      <section aria-label="撤稿与回填">
        <h2>撤稿与回填</h2>
        <p>撤稿来源：{data.retraction.source}；Crossref：{data.retraction.crossref}；处置：{data.retraction.action}。</p>
        <p>摘要回填：{data.backfill.source}；云端 emptyAbstracts={data.backfill.emptyAbstractsCloud}（{data.backfill.note}）。</p>
      </section>

      <section aria-label="已知限制">
        <h2>已知限制</h2>
        <ul>{data.knownLimitations.map((limit, i) => <li key={i}>{limit}</li>)}</ul>
      </section>

      <section aria-label="证据包">
        <h2>证据包</h2>
        <p>{data.evidencePack}</p>
      </section>
    </main>
  )
}
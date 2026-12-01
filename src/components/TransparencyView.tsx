import transparency from '../demo/transparency.json'

/** T16 V5: public transparency page (#/evidence). Read-only build-injected data; no requests. */
export default function TransparencyView() {
  const data = transparency
  return (
    <main className="transparency" aria-label="透明页">
      <button type="button" className="transparency__back" onClick={() => { window.location.hash = '' }}>返回工作台</button>
      <h1>透明页 · 闸门与实测全表</h1>
      <p className="transparency__intro">透明页＝把本产品的自检闸门与真实实测记录公开给你：填格率、失败与未知都照实列出，不挑好看的两头。只读，不发起请求。</p>
      <p className="transparency__meta">生成于 {data.generatedAt} · 证据闸门 v{data.gateVersion} · 只读，不发起请求 · <a href="#/highlights">亮点全景汇报页</a></p>

      <section aria-label="配额与 fail-closed">
        <h2>配额与 fail-closed</h2>
        <p>每日真实比较上限 {data.quota.dailyCompareLimit} 次 · 服务端 fail-closed={String(data.quota.failClosed)} · 单源超时 {data.quota.sourceTimeoutMs} ms。基线缺失/损坏记「未知」，不记 0。</p>
      </section>

      {data.honesty && (
        <section aria-label="未知诚实度">
          <h2>未知诚实度（审计层现读）</h2>
          <p>
            复测 {data.honesty.cells} 格：已填 {data.honesty.filled}，无依据落未知 {data.honesty.unknown}
            （未知率 {(data.honesty.unknownRate * 100).toFixed(1)}%）。
            当前判定器拒填 {data.honesty.rejectedByCurrentGate} 格；
            拒因分布：{Object.entries(data.honesty.rejectionGroups).map(([group, n]) => `${group} ${n}`).join('、') || '无'}。
            已填格中证据区间可复算 {data.honesty.spanCovered}/{data.honesty.filled}
            （{(data.honesty.spanCoverage * 100).toFixed(1)}%）。
          </p>
        </section>
      )}

      <section aria-label="填格率全表">
        <h2>填格率全表（含失败/未知行，不挑两头）</h2>
        {data.fillRateRange && (
          <p>真实比较 {data.fillRateRange.measuredRounds} 次，区间 {(data.fillRateRange.minRate * 100).toFixed(1)}%–{(data.fillRateRange.maxRate * 100).toFixed(1)}%。{data.fillRateRange.note}</p>
        )}
        {data.fillRateTable.length === 0 ? <p>暂无实测填格记录。</p> : (
          <div className="transparency__table-wrap" tabIndex={0} role="region" aria-label="填格率实测全表，可横向滚动">
            <table className="transparency__table">
              <thead><tr><th>轮次</th><th>类型</th><th>filled/total</th><th>未知</th><th>填格率</th><th>回执与证据</th></tr></thead>
              <tbody>
                {data.fillRateTable.map(row => (
                  <tr key={`${row.stamp}-${row.kind}-${row.filled}-${row.total}`}>
                    <td>{row.stamp}</td><td>{row.kind}</td>
                    <td>{row.filled}/{row.total}</td><td>{row.unknown}</td>
                    <td>{(row.rate * 100).toFixed(1)}%</td>
                    <td>{row.receipt}<br /><code>{row.evidencePath}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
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
        <p>摘要回填：{data.backfill.source}；云端 emptyAbstracts={data.backfill.emptyAbstractsCloud ?? '未知'}（{data.backfill.note}）。</p>
      </section>

      <section aria-label="评判系统">
        <h2>评判系统 · 指标×来源×可信度</h2>
        <p>证据卡的每个数字都带来源与可信度标签；源未报告＝「未知」或「未验证」，绝不补 0 或猜值。期刊 IF/分区/预警/录用率无开放权威源（JCR 订阅、中科院分区表 2026-09-30 已关停），一律「未知」＋外链人工核；LetPub 录用率为网友经验（PLoS ONE 页示 88%，PLOS 官方 2023H2 为 30.74%），不得当官方值。遵循 DORA：不以期刊影响因子代替单篇质量。</p>
        <div className="transparency__table-wrap" tabIndex={0} role="region" aria-label="评判系统指标来源表，可横向滚动">
          <table className="transparency__table">
            <thead><tr><th>维度</th><th>来源</th><th>可信度</th><th>缺失行为</th></tr></thead>
            <tbody>
              <tr><td>逐字证据 span</td><td>本产品矩阵门</td><td>官方（自证）</td><td>未知</td></tr>
              <tr><td>研究设计</td><td>OpenAlex study_designs／span 设计词</td><td>官方／派生</td><td>未声明</td></tr>
              <tr><td>撤稿/更正</td><td>OpenAlex is_retracted（每日读 Retraction Watch）／Crossref update-to</td><td>官方</td><td>未验证（≠干净）</td></tr>
              <tr><td>被引</td><td>OpenAlex cited_by_count／Crossref is-referenced-by-count（标口径）</td><td>官方</td><td>未知</td></tr>
              <tr><td>fwci／引用百分位／被引趋势</td><td>OpenAlex（夜更）</td><td>官方</td><td>未知</td></tr>
              <tr><td>载体/ISSN/类型/OA</td><td>OpenAlex primary_location.source</td><td>官方</td><td>未知</td></tr>
              <tr><td>出版方/容器名</td><td>Crossref</td><td>官方</td><td>未知</td></tr>
              <tr><td>期刊 IF/分区/预警/录用率</td><td>无开放权威源</td><td>—</td><td>未知＋外链人工核</td></tr>
            </tbody>
          </table>
        </div>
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

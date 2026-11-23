/**
 * T16 V4: build the read-only transparency payload injected into the SPA at build time.
 * Aggregates ONLY measured artefacts (fill-rate receipts, recall eval) plus declared constants and
 * an honest known-limitations list. Zero model calls. Run: node dev/transparency.mjs
 */
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DAILY_COMPARE_LIMIT, SEARCH_SOURCE_TIMEOUT_MS } from '../functions/shared/config/limits.ts'
import { MATRIX_VALIDATOR_VERSION } from '../functions/core/matrix.ts'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const readJson = rel => {
  const p = resolve(root, rel)
  return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : null
}

const fillrate = readJson('artifacts/cloud/20261113T204125Z-fillrate/fillrate.json')
const recall = readJson('artifacts/recall-eval.json')

const fillTable = []
if (fillrate && Array.isArray(fillrate.rounds)) {
  for (const round of fillrate.rounds) {
    // The receipt is the measured sentence; parse filled/total from it rather than inventing fields.
    const sentence = Array.isArray(round.receipt) ? round.receipt[0] : round.receipt
    const m = /填入\s*(\d+)\s*\/\s*(\d+)\s*格/.exec(sentence ?? '')
    const filled = m ? Number(m[1]) : null
    const total = m ? Number(m[2]) : null
    fillTable.push({
      arm: round.arm ?? 'v2＋回填＋排序', date: fillrate.stamp ?? '', query: round.query ?? 'reasoning agents and tool use',
      filled, total, rate: filled !== null && total ? filled / total : null, receipt: sentence ?? '',
    })
  }
}

const payload = {
  generatedAt: new Date().toISOString(),
  gateVersion: MATRIX_VALIDATOR_VERSION,
  quota: { dailyCompareLimit: DAILY_COMPARE_LIMIT, failClosed: true, sourceTimeoutMs: SEARCH_SOURCE_TIMEOUT_MS },
  fillRateTable: fillTable,
  recall: recall ? recall.meanRecall : null,
  recallProvenance: recall ? recall.provenance : 'recall eval not yet run',
  retraction: { source: 'OpenAlex is_retracted', crossref: '未核验（源无该字段）', action: '禁选＋徽标＋导出列' },
  backfill: { source: 'OpenAlex filter=doi batch', emptyAbstractsCloud: 0, note: '云端验收 20261113T203615Z emptyAbstracts=0' },
  knownLimitations: [
    '摘要级核对：证据闸门只覆盖标题＋摘要，不做全文/PDF 解析。',
    '填格率为模型能力边界（历史 3–6/16），不以削弱证据防护追填格。',
    '中文数字/百分号/负号/版本号为审计层提示，不改变 validateCell 判定（0 意外翻格）。',
    'Crossref 无撤稿字段，标「未核验」，不冒充已核验。',
    'G1 双调用最坏 ×2 成本；预注册 A/B 决定去留（g1-verify-ab-preregistration.md）。',
    '离线 recall 为合成 fixture，非_live 源检索声明。',
    '数据仅存本机浏览器 localStorage 单条目；无账号/云同步。',
  ],
  evidencePack: 'npm run evidence-pack 生成 zip＋sha256（透明页内链接，不作作品链接）',
}

const out = resolve(root, 'src/demo/transparency.json')
writeFileSync(out, `${JSON.stringify(payload, null, 2)}\n`)
process.stdout.write(`transparency: ${fillTable.length} fill rows, recall=${recall ? 'yes' : 'no'} -> ${out}\n`)
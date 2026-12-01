/**
 * Measure what the transparency page publishes:
 *  A) every compare receipt ever measured, with the evidence path it came from, and the range
 *     DERIVED from those rows (real comparisons only);
 *  B) the audit-layer claim ("中文数字/百分号/负号/版本号 不改变 validateCell 判定"), re-checked
 *     against the CURRENT validator and the CURRENT corpus of stored acceptance matrices.
 *
 * No network, no model calls, no product file is modified. Output: artifacts/<stamp>-transparency-audit/.
 */
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { validateCell } from '../functions/core/matrix.ts'
import { diagnoseCell, diagnosisGroup, evidenceSpan } from '../functions/core/diagnose.ts'
import { collectRounds, deriveRange, MEASURED_KIND } from './transparency-core.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const UNKNOWN = '未知'
const NO_CONTENT = ['未提供', '没有提供', '未提及', '未说明', '未给出', '原文未', 'not provided', '未报告']
const norm = text => text.replace(/\s+/g, ' ').trim()

/** The identical structure gate WITHOUT the audit layer (numeric/quantifier/latin token guards). */
function structureOnly(input, source) {
  if (!input || typeof input !== 'object') return { value: UNKNOWN, evidence: '' }
  const value = input
  if (typeof value.answer !== 'string' || typeof value.evidence !== 'string') return { value: UNKNOWN, evidence: '' }
  const answer = value.answer.trim()
  const evidence = value.evidence.trim()
  if (!answer || answer === UNKNOWN || NO_CONTENT.some(text => answer.includes(text))) return { value: UNKNOWN, evidence: '' }
  if (answer.length > 160 || evidence.length > 220 || !evidence) return { value: UNKNOWN, evidence: '' }
  if (!norm(source).includes(norm(evidence))) return { value: UNKNOWN, evidence: '' }
  return { value: answer, evidence }
}

const cloudDir = join(root, 'artifacts', 'cloud')
const sources = []
const matrixFiles = []
for (const dir of readdirSync(cloudDir).sort()) {
  if (!/^\d{8}T\d{6}Z/.test(dir)) continue
  for (const name of ['evidence.json', 'supplemental-evidence.json', 'fillrate.json', 'acceptance-summary.json', 'real-topic-evidence.json']) {
    const path = join(cloudDir, dir, name)
    let text
    try { text = readFileSync(path, 'utf8') } catch { continue }
    sources.push({
      path: `artifacts/cloud/${dir}/${name}`,
      text,
      kind: name === 'fillrate.json' ? MEASURED_KIND : undefined,
    })
    if (name === 'evidence.json') matrixFiles.push({ path: `artifacts/cloud/${dir}/evidence.json`, text })
  }
}

const rounds = collectRounds(sources)
const range = deriveRange(rounds)

let cells = 0
let filled = 0
let verdictDifferences = 0
let rejectedByCurrentGate = 0
let spanCovered = 0
const rejectionGroups = {}
const differences = []
const seenMatrices = new Set()
for (const file of matrixFiles) {
  let json
  try { json = JSON.parse(file.text) } catch { continue }
  const papers = new Map()
  const matrices = []
  const bodies = [...(json.steps ?? []).map(s => s.body ?? s), ...(json.functionCalls ?? []).map(c => c.body)]
  for (const body of bodies) {
    if (!body || typeof body !== 'object') continue
    if (Array.isArray(body.papers)) for (const paper of body.papers) papers.set(paper.id, paper)
    if (body.matrix && Array.isArray(body.matrix.rows)) matrices.push(body.matrix)
  }
  for (const matrix of matrices) {
    const key = JSON.stringify(matrix.rows)
    if (seenMatrices.has(key)) continue
    seenMatrices.add(key)
    for (const row of matrix.rows) {
      const paper = papers.get(row.id)
      const source = paper?.abstract ?? ''
      for (const [column, cell] of Object.entries(row.cells ?? {})) {
        cells++
        if (!cell || cell.value === UNKNOWN || !cell.evidence) continue
        filled++
        const input = { answer: cell.value, evidence: cell.evidence }
        const diagnosed = diagnoseCell(input, source)
        if (diagnosed.reason === null) {
          if (diagnosed.spanStart !== null && evidenceSpan(source, cell.evidence) !== null) spanCovered++
        } else {
          const group = diagnosisGroup(diagnosed.reason)
          rejectionGroups[group] = (rejectionGroups[group] ?? 0) + 1
        }
        const withAudit = diagnosed.cell
        const withoutAudit = structureOnly(input, source)
        const withFilled = withAudit.value !== UNKNOWN
        const withoutFilled = withoutAudit.value !== UNKNOWN
        if (!withFilled) rejectedByCurrentGate++
        if (withFilled !== withoutFilled) {
          verdictDifferences++
          differences.push({ evidencePath: file.path, column, paper: (row.title ?? '').slice(0, 70) })
        }
      }
    }
  }
}

const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const outDir = join(root, 'artifacts', `${stamp}-transparency-audit`)
mkdirSync(outDir, { recursive: true })
const result = {
  stamp,
  generatedAt: new Date().toISOString(),
  receipts: { rounds, measuredCount: range?.rounds ?? 0, range },
  auditLayer: {
    corpusFiles: matrixFiles.length,
    cells,
    filled,
    verdictDifferences,
    rejectedByCurrentGate,
    rejectionGroups,
    spanCovered,
    claimZeroVerdictDifferencesHolds: verdictDifferences === 0,
    differences,
  },
}
writeFileSync(join(outDir, 'transparency-audit.json'), JSON.stringify(result, null, 2), 'utf8')
const pct = rate => `${(rate * 100).toFixed(1)}%`
const md = [
  `# 透明页量测（${stamp}）`,
  '',
  `## 填格率实测轮次（${rounds.length} 行，其中真实比较 ${range?.rounds ?? 0} 次）`,
  '',
  '| 轮次 | 类型 | 回执 | filled/total | 率 | 证据 |',
  '|---|---|---|---|---|---|',
  ...rounds.map(row => `| ${row.stamp} | ${row.kind} | ${row.receipt} | ${row.filled}/${row.total} | ${pct(row.rate)} | ${row.evidencePath} |`),
  '',
  range ? `区间（仅真实比较）：${pct(range.minRate)}–${pct(range.maxRate)}（${range.rounds} 次）` : '区间：尚无实测轮次',
  '',
  '## 审计层判定差异复测（当前判定器 vs 仅结构层）',
  '',
  `语料：${matrixFiles.length} 份已存验收矩阵，${cells} 格（${filled} 格已填）`,
  `判定差异：**${verdictDifferences}** 格 ⇒ 声明「${verdictDifferences === 0 ? '成立' : '不成立'}」`,
  `其中当前判定器会判未知的已填格：${rejectedByCurrentGate} 格（占已填 ${filled ? ((rejectedByCurrentGate / filled) * 100).toFixed(1) : '0'}%）`,
  '',
].join('\n')
writeFileSync(join(outDir, 'summary.md'), md, 'utf8')
process.stdout.write(`transparency-audit: ${rounds.length} rows (${range?.rounds ?? 0} measured), range=${range ? `${pct(range.minRate)}-${pct(range.maxRate)}` : 'n/a'}, verdictDifferences=${verdictDifferences}, rejectedByGate=${rejectedByCurrentGate} -> ${outDir}\n`)

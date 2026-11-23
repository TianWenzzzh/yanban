/**
 * R10 offline attribution report: macro span-level citation precision over stored acceptance
 * receipts (artifacts/cloud/*\/evidence.json). Zero network, zero model. Unknown/abstained cells are
 * excluded from the precision denominator (trulens/GaRAGe convention) and reported separately.
 * Usage: node dev/attribution-report.mjs
 */
import { readdirSync, readFileSync, mkdirSync, writeFileSync } from 'node:fs'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { cellAttribution, macroPrecision } from '../functions/core/attribution.ts'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const cloud = join(root, 'artifacts', 'cloud')
const seen = new Set()
const cells = []
let unknown = 0
let undecidable = 0
let zeroToken = 0
const perFile = []
for (const dir of readdirSync(cloud).filter(d => /^\d{8}T\d{6}Z/.test(d))) {
  const path = join(cloud, dir, 'evidence.json')
  let j
  try { j = JSON.parse(readFileSync(path, 'utf8')) } catch { continue }
  const papers = new Map()
  const bodies = [...(j.steps ?? []).map(s => s.body ?? s), ...(j.functionCalls ?? []).map(c => c.body)]
  let fileCells = 0
  for (const b of bodies) {
    if (!b || typeof b !== 'object') continue
    if (Array.isArray(b.papers)) for (const p of b.papers) papers.set(p.id, p)
    if (!b.matrix || !Array.isArray(b.matrix.rows)) continue
    const key = JSON.stringify(b.matrix.rows)
    if (seen.has(key)) continue
    seen.add(key)
    for (const row of b.matrix.rows) {
      const paper = papers.get(row.id)
      if (paper === undefined) { undecidable += Object.values(row.cells ?? {}).filter(c => c && c.value !== '未知' && c.evidence).length; continue }
      const abstract = `${paper.title}\n${paper.abstract}`
      for (const cell of Object.values(row.cells ?? {})) {
        if (!cell || cell.value === '未知' || cell.evidence === '') { unknown += 1; continue }
        const attribution = cellAttribution(cell, abstract)
        if (attribution.perToken.length === 0) { zeroToken += 1; continue }
        cells.push(attribution)
        fileCells += 1
      }
    }
  }
  if (fileCells > 0) perFile.push({ file: `artifacts/cloud/${dir}/evidence.json`, filled: fileCells })
}
const states = { span: 0, 'abstract-only': 0, missing: 0 }
for (const c of cells) for (const t of c.perToken) states[t.state] += 1
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-attribution`)
mkdirSync(out, { recursive: true })
const report = {
  stamp,
  method: 'ALCE-adapted deterministic span precision (string oracle lower bound); unknown excluded from denominator',
  filledCells: cells.length,
  unknownCells: unknown,
  undecidableCells: undecidable,
  zeroTokenCells: zeroToken,
  macroPSpan: macroPrecision(cells),
  macroRAbs: cells.length === 0 ? 0 : cells.reduce((s, c) => s + c.rAbs, 0) / cells.length,
  tokenStates: states,
  perFile,
}
writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 2))
console.log('OUT=' + out.replace(/\\/g, '/'))
console.log(`filled=${cells.length} unknown=${unknown} undecidable=${undecidable} zeroToken=${zeroToken} macroP=${report.macroPSpan.toFixed(4)} macroR=${report.macroRAbs.toFixed(4)} tokens=${JSON.stringify(states)}`)
console.log('REPORT_RC=0')
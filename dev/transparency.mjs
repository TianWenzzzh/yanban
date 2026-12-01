/**
 * Build the read-only transparency payload injected into the SPA at build time.
 *
 * Every fill-rate row is read from a stored receipt and carries the evidence path it came from; the
 * reported range is DERIVED from those rows (see dev/transparency-core.mjs). The audit-layer reading
 * is quoted from the measurement artefact produced by dev/transparency-audit.mjs, never typed by hand.
 *
 * Run: node dev/transparency-audit.mjs && node dev/transparency.mjs
 */
import { readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DAILY_COMPARE_LIMIT, SEARCH_SOURCE_TIMEOUT_MS } from '../functions/shared/config/limits.ts'
import { MATRIX_VALIDATOR_VERSION } from '../functions/core/matrix.ts'
import { buildPayload, collectRounds, deriveRange, emptyAbstractBackfill, MEASURED_KIND, validateEvidencePaths } from './transparency-core.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const readJson = rel => {
  const path = resolve(root, rel)
  return existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : null
}

const artifactsDir = join(root, 'artifacts')
const cloudDir = join(artifactsDir, 'cloud')
const sources = []
if (existsSync(cloudDir)) {
  for (const dir of readdirSync(cloudDir).sort()) {
    if (!/^\d{8}T\d{6}Z/.test(dir)) continue
    for (const name of ['evidence.json', 'supplemental-evidence.json', 'fillrate.json', 'acceptance-summary.json', 'real-topic-evidence.json']) {
      const path = join(cloudDir, dir, name)
      let text
      try { text = readFileSync(path, 'utf8') } catch { continue }
      const value = JSON.parse(text)
      sources.push({
        path: `artifacts/cloud/${dir}/${name}`,
        text,
        value,
        kind: name === 'fillrate.json' ? MEASURED_KIND : undefined,
      })
    }
  }
}
const rounds = collectRounds(sources)
validateEvidencePaths(rounds, rel => existsSync(resolve(root, rel)))
const range = deriveRange(rounds)

// The newest audit measurement (receipts + audit-layer recheck).
const auditDir = readdirSync(artifactsDir).filter(name => name.endsWith('-transparency-audit')).sort().pop()
const auditJson = auditDir ? readJson(`artifacts/${auditDir}/transparency-audit.json`) : null
const audit = auditJson
  ? {
    corpusFiles: auditJson.auditLayer.corpusFiles,
    cells: auditJson.auditLayer.cells,
    filled: auditJson.auditLayer.filled,
    verdictDifferences: auditJson.auditLayer.verdictDifferences,
    rejectedByCurrentGate: auditJson.auditLayer.rejectedByCurrentGate,
    rejectionGroups: auditJson.auditLayer.rejectionGroups ?? {},
    spanCovered: auditJson.auditLayer.spanCovered ?? 0,
    artefact: `artifacts/${auditDir}/`,
  }
  : null

// The newest public acceptance we have on disk (for the emptyAbstracts claim).
const acceptanceDirs = existsSync(cloudDir)
  ? readdirSync(cloudDir).filter(name => /^\d{8}T\d{6}Z/.test(name) && existsSync(join(cloudDir, name, 'acceptance-summary.json'))).sort()
  : []
const backfill = emptyAbstractBackfill(acceptanceDirs.map(dir => ({ dir, value: readJson(`artifacts/cloud/${dir}/acceptance-summary.json`) })))

const recall = readJson('artifacts/recall-eval.json')

const payload = buildPayload({
  rounds,
  range,
  audit,
  gateVersion: MATRIX_VALIDATOR_VERSION,
  quota: { dailyCompareLimit: DAILY_COMPARE_LIMIT, failClosed: true, sourceTimeoutMs: SEARCH_SOURCE_TIMEOUT_MS },
  recall,
  recallProvenance: recall ? recall.provenance : 'recall eval not yet run',
  backfill: { source: 'OpenAlex filter=doi batch', ...backfill },
})

const out = resolve(root, 'src/demo/transparency.json')
writeFileSync(out, `${JSON.stringify(payload, null, 2)}\n`)
process.stdout.write(`transparency: ${payload.fillRateTable.length} rows (${range?.rounds ?? 0} measured), range=${range ? `${(range.minRate * 100).toFixed(1)}-${(range.maxRate * 100).toFixed(1)}%` : 'n/a'}, auditDiffs=${audit?.verdictDifferences ?? 'n/a'} -> ${out}\n`)

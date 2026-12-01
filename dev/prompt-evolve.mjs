/**
 * T14 G7: OFFLINE prompt self-improvement (RSI-lite), development-side only. NOT runtime RSI.
 * Mutates the compare system prompt into a small fixed variant set, runs each on a frozen goldset
 * (<=8 compares/round), scores with the deterministic span-attribution oracle (macroPrecision) plus
 * fill rate, keeps the winner, and appends a results record. Pre-registration lives in
 * docs/competition/prompt-evolve-preregistration.md and is written BEFORE any run.
 *
 * Honesty: never weakens the evidence gate; a variant that lowers macroPrecision is rejected even if
 * it fills more cells. Requires GLM_API_KEY in env (cloud window); refuses to run without it.
 * Run: GLM_API_KEY=... node dev/prompt-evolve.mjs
 */
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { buildComparePrompt, compareWithGlm } from '../functions/providers/glm.ts'
import { cellAttribution, macroPrecision } from '../functions/core/attribution.ts'
import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { assertNoGoldsetLeakage, selectEvolveWinner } from '../functions/core/prompt-evolve.ts'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const evalEndpoint = process.env.PROMPT_EVOLVE_ENDPOINT || undefined
const evalModel = process.env.PROMPT_EVOLVE_MODEL || undefined

const GOLDSET = [
  { query: 'reasoning agents and tool use', papers: [
    { id: 'g1', title: 'ReAct', abstract: 'We interleave reasoning and acting; the success rate rises by 15 points on HotpotQA.' },
    { id: 'g2', title: 'Reflexion', abstract: 'Agents store verbal reflections and retry; the pass rate reaches 91 percent.' },
  ] },
]

const VARIANTS = [
  { id: 'base', extra: '' },
  { id: 'cite-first', extra: '先逐字摘录 evidence，再基于 evidence 写 answer；answer 不得包含 evidence 之外的数字或专名。' },
  { id: 'short-answer', extra: 'answer 尽量短（不超过 12 个词），只保留 evidence 直接支撑的核心结论。' },
]

// Key-free selftest: real provider path with fake fetch, leakage guard, winner rule and negative control.
if (process.argv.includes('--selftest')) {
  let ok = true
  const input = { requestId: 'evolve-selftest', papers: GOLDSET[0].papers, columns: DEFAULT_COLUMNS }
  const productionSystem = buildComparePrompt(input).system
  const systems = []
  const fakeFetch = async (_url, init) => {
    const payload = JSON.parse(init.body)
    systems.push(payload.messages[0].content)
    return new Response(JSON.stringify({ choices: [{ message: { role: 'assistant', content: JSON.stringify([
      { id: 'g1', method: { answer: 'reasoning and acting', evidence: 'reasoning and acting' } },
      { id: 'g2', method: { answer: 'verbal reflections', evidence: 'verbal reflections' } },
    ]) } }] }), { status: 200, headers: { 'content-type': 'application/json' } })
  }
  for (const variant of VARIANTS) {
    await compareWithGlm(input, { fetch: fakeFetch, readKey: () => 'selftest-only', systemSuffix: variant.extra || undefined })
  }
  if (systems[0] !== productionSystem) { ok = false; console.error('selftest FAIL: base is not the production system prompt') }
  if (systems[1] === systems[0] || systems[2] === systems[0] || systems[1] === systems[2]) { ok = false; console.error('selftest FAIL: variant system prompts are not distinct') }
  const stub = [
    { id: 'base', filled: 4, total: 8, fillRate: 0.5, macroPrecision: 1.0 },
    { id: 'greedy', filled: 8, total: 8, fillRate: 1.0, macroPrecision: 0.6 },
    { id: 'cite-first', filled: 6, total: 8, fillRate: 0.75, macroPrecision: 1.0 },
  ]
  const winner = selectEvolveWinner(stub)
  if (winner.id !== 'cite-first') { ok = false; console.error('selftest FAIL: winner should reject the honesty-lowering greedy variant') }
  try { assertNoGoldsetLeakage(VARIANTS, GOLDSET) } catch { ok = false; console.error('selftest FAIL: clean variants wrongly flagged as leakage') }
  let leakCaught = false
  try { assertNoGoldsetLeakage([...VARIANTS, { id: 'leak', extra: 'ReAct 的结论是已知的。' }], GOLDSET) } catch { leakCaught = true }
  if (!leakCaught) { ok = false; console.error('selftest FAIL: planted goldset leakage was not caught (negative control)') }
  console.log(ok ? 'prompt-evolve selftest PASS' : 'prompt-evolve selftest FAIL')
  process.exit(ok ? 0 : 1)
}

const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const runDir = resolve(root, 'artifacts', `prompt-evolve-${stamp}`)
mkdirSync(runDir, { recursive: true })
const key = process.env.GLM_API_KEY
if (!key) {
  const failure = { generatedAt: new Date().toISOString(), status: 'BLOCKED', error: 'GLM_API_KEY_MISSING', winner: null }
  writeFileSync(resolve(runDir, 'failure.json'), `${JSON.stringify(failure, null, 2)}\n`)
  console.error('prompt-evolve: GLM_API_KEY not set; refusing to run (cloud-window only).')
  process.exit(2)
}
// Pre-run contamination gate: a leaked variant set refuses to evaluate at all.
assertNoGoldsetLeakage(VARIANTS, GOLDSET)

async function scoreVariant(variant) {
  let filled = 0, total = 0
  const attributions = []
  for (const item of GOLDSET) {
    const input = { requestId: `evolve-${variant.id}-${item.query}`, papers: item.papers, columns: DEFAULT_COLUMNS }
    const result = await compareWithGlm(input, { readKey: () => key, systemSuffix: variant.extra || undefined, endpoint: evalEndpoint, model: evalModel })
    for (const row of result.matrix.rows) {
      const paper = item.papers.find(p => p.id === row.id)
      for (const column of DEFAULT_COLUMNS) {
        const cell = row.cells[column.key]
        total += 1
        if (cell.value !== '未知') { filled += 1; attributions.push(cellAttribution(cell, paper.abstract)) }
      }
    }
  }
  return { id: variant.id, filled, total, fillRate: total ? filled / total : 0, macroPrecision: macroPrecision(attributions) }
}

try {
  const plannedCompares = VARIANTS.length * GOLDSET.length
  if (plannedCompares > 8) throw new Error(`P3 planned compares ${plannedCompares} exceed 8`)
  const results = []
  for (const variant of VARIANTS) results.push(await scoreVariant(variant))
  const winner = selectEvolveWinner(results)
  const out = {
    generatedAt: new Date().toISOString(),
    status: 'COMPLETE',
    provenance: 'offline RSI-lite dev harness; <=8 compares/round; not runtime RSI',
    provider: { endpoint: evalEndpoint ?? 'production-default', model: evalModel ?? 'production-default' },
    plannedCompares,
    variants: VARIANTS.map(variant => ({ ...variant, systemSuffixSha256: createHash('sha256').update(variant.extra).digest('hex') })),
    results,
    winner: winner.id,
  }
  const serialized = `${JSON.stringify(out, null, 2)}\n`
  writeFileSync(resolve(runDir, 'result.json'), serialized)
  writeFileSync(resolve(root, 'artifacts/prompt-evolve.json'), serialized)
  console.log(`prompt-evolve: winner=${winner.id} macroP=${winner.macroPrecision.toFixed(3)} fill=${winner.fillRate.toFixed(3)} compares=${plannedCompares}`)
  console.log(`EVIDENCE_DIR=${runDir}`)
} catch (error) {
  const failure = {
    generatedAt: new Date().toISOString(),
    status: 'BLOCKED',
    error: { name: error?.name ?? 'Error', message: error?.message ?? String(error), code: error?.code ?? null },
    winner: null,
  }
  writeFileSync(resolve(runDir, 'failure.json'), `${JSON.stringify(failure, null, 2)}\n`)
  console.error(`prompt-evolve BLOCKED: ${failure.error.code ?? failure.error.name}: ${failure.error.message}`)
  console.log(`EVIDENCE_DIR=${runDir}`)
  process.exitCode = 1
}
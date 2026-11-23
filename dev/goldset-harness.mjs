/**
 * Goldset + faithfulness harness (CRIT-01 V1/V3/V4/V6/V7/V8).
 *
 * Stage `run`     — operate the product for real: 36 research queries through searchAll (3 live
 *                   sources) and compareWithGlm (real GLM). arXiv TOU spacing enforced.
 * Stage `goldset` — build samples/goldset/v1.jsonl (7 fields + provenance), first-pass annotation.
 * Stage `judge`   — faithfulness via GLM judge (claim decomposition → per-claim support), plus
 *                   V4 counterexamples (mismatched contexts) and the degraded-10pct subset.
 * Stage `report`  — four-bucket report with n per bucket (contract §5).
 *
 * Honesty rules: readKey is injected explicitly (never ambient), provenance is recorded per
 * sample (agent-operated real use vs synthetic), and no sample is ever labelled answerable=true
 * unless the matrix actually produced a supported cell.
 *
 * Usage: node dev/goldset-harness.mjs <run|goldset|judge|report>
 */

import { mkdirSync, writeFileSync, readFileSync, existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { randomUUID } from 'node:crypto'
import { searchAll } from '../functions/providers/search.ts'
import { compareWithGlm } from '../functions/providers/glm.ts'
import { classifySearch } from '../functions/shared/contracts/source-errors.ts'
import { buildReport } from './report-metrics.mjs'
import { bm25Rank, rankPapers, recallAtK, expandQuery } from '../functions/core/rank.ts'

const KB_SAMPLES = 'E:/智能体生产化知识库/10_第一梯队_现在就能学/11_评估与忠实度/samples'
const LIVE_SOURCES = ['crossref', 'openalex', 'arxiv']
const COLUMNS = [
  { key: 'design', label: '研究设计' },
  { key: 'finding', label: '主要发现' },
  { key: 'limitation', label: '局限' },
]
const readKey = () => process.env.GLM_API_KEY

const REAL_QUERIES = [
  'does spaced repetition improve vocabulary retention',
  'does sleep deprivation impair memory consolidation in young adults',
  'effectiveness of cognitive behavioral therapy for insomnia',
  'does regular aerobic exercise slow cognitive decline in older adults',
  'microplastics exposure human health effects evidence',
  'does mindfulness meditation reduce anxiety symptoms',
  'screen time effect on adolescent sleep quality',
  'probiotics effect on irritable bowel syndrome symptoms',
  'does music training improve executive function in children',
  'remote work productivity compared to office work evidence',
  'intermittent fasting effects on metabolic health',
  'vaccine hesitancy interventions effectiveness',
  'air pollution exposure effect on asthma incidence',
  'does bilingualism delay onset of dementia symptoms',
  'strength training effect on bone density in postmenopausal women',
  'social media use and adolescent depression association',
  'omega-3 supplementation effect on cardiovascular outcomes',
  'class size reduction effect on student achievement',
  'effect of urban green space on mental health',
  'antibiotic stewardship programs effect on resistance rates',
  'does pet ownership reduce stress in adults',
  'breakfast consumption and academic performance in students',
  'noise pollution effect on cardiovascular health',
  'telemedicine effectiveness for chronic disease management',
  'effect of gratitude interventions on well-being',
  'does handwriting notes improve learning versus typing',
  'vitamin D supplementation effect on respiratory infections',
  'workplace ergonomics interventions effect on back pain',
  'early mobilization after surgery effect on recovery outcomes',
  'does learning a musical instrument improve reading skills',
  'tree planting programs effect on urban heat island',
  'effect of light exposure on circadian rhythm alignment',
  // Real questions with likely no direct literature → answerable=false candidates:
  'does drinking coffee cure chronic tinnitus',
  'can lavender oil replace anesthesia in surgery',
  'does reading fiction improve eyesight in adults',
  'can standing desks cure scoliosis',
]

const SYNTHETIC_QUERIES = [
  'effect of caffeine on reaction time',
  'does caffeine improve reaction time accuracy',
  'association between vitamin C intake and common cold duration',
  'does folic acid supplementation prevent neural tube defects',
  'effect of homework volume on secondary school outcomes',
  'peer feedback effect on writing quality',
  'effect of blue light filters on eye strain',
  'does chewing gum improve concentration',
  'effect of cold water immersion on muscle soreness',
  'gardening interventions effect on mood in elderly',
  // synthetic unanswerables:
  'does listening to whale songs cure insomnia completely',
  'can crystal healing replace chemotherapy',
  'does the color of plates change food metabolism',
  'effect of fidget spinners on attention in classrooms',
  'does aromatherapy improve test scores',
  'effect of wallpaper color on workplace productivity',
]

function ensureDir(path) { mkdirSync(dirname(path), { recursive: true }) }
function writeJsonl(path, rows) { ensureDir(path); writeFileSync(path, rows.map(row => JSON.stringify(row)).join('\n') + '\n') }
function readJsonl(path) { return readFileSync(path, 'utf8').split('\n').filter(Boolean).map(line => JSON.parse(line)) }

const sleep = ms => new Promise(resolveSleep => setTimeout(resolveSleep, ms))

function answerTextOf(matrix) {
  const parts = []
  for (const row of matrix.rows ?? []) {
    for (const [key, cell] of Object.entries(row.cells ?? {})) {
      if (cell && typeof cell === 'object' && cell.value && cell.value !== '未知') {
        parts.push(`${key}: ${cell.value}${cell.evidence ? `（${cell.evidence}）` : ''}`)
      }
    }
  }
  return parts.join('；')
}

/** First balanced JSON object in text — GLM may append chatter after (or between) objects. */
function firstJsonObject(text) {
  const start = text.indexOf('{')
  if (start < 0) throw new Error('no json object in judge output')
  let depth = 0
  let inStr = false
  let esc = false
  for (let i = start; i < text.length; i += 1) {
    const ch = text[i]
    if (inStr) {
      if (esc) esc = false
      else if (ch === '\\') esc = true
      else if (ch === '"') inStr = false
      continue
    }
    if (ch === '"') inStr = true
    else if (ch === '{') depth += 1
    else if (ch === '}') {
      depth -= 1
      if (depth === 0) return text.slice(start, i + 1)
    }
  }
  throw new Error('unbalanced json in judge output')
}

async function judgeFaithfulness(conclusion, contexts) {
  const system = '你是严格的一致性裁判。把给定结论拆成原子断言，逐条判断该断言是否被给定证据片段蕴含。只判蕴含关系，不判事实真伪。只输出一个 JSON 对象，格式 {"claims":[{"text":"...","supported":true|false}]}，不输出任何其他文字，不用 markdown 代码块，断言至少 1 条（结论为空时输出 {"claims":[]}）。'
  const user = `证据片段：\n${contexts.map((c, i) => `[${i + 1}] ${c}`).join('\n')}\n\n结论：\n${conclusion}`
  let lastError
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const response = await fetch('https://open.bigmodel.cn/api/paas/v4/chat/completions', {
        method: 'POST',
        headers: { authorization: `Bearer ${readKey()}`, 'content-type': 'application/json' },
        body: JSON.stringify({
          model: 'glm-4-flash',
          messages: [{ role: 'system', content: system }, { role: 'user', content: user }],
          temperature: 0,
          max_tokens: 1600,
        }),
        signal: AbortSignal.timeout(45_000),
      })
      if (!response.ok) throw new Error(`judge http ${response.status}`)
      const envelope = await response.json()
      const content = envelope.choices?.[0]?.message?.content ?? '{}'
      const parsed = JSON.parse(firstJsonObject(content))
      const claims = Array.isArray(parsed.claims) ? parsed.claims : []
      const supported = claims.filter(claim => claim.supported === true).length
      return {
        claims,
        total: claims.length,
        supported,
        faithfulness: claims.length > 0 ? supported / claims.length : null,
      }
    } catch (error) {
      lastError = error
      await sleep(1_500)
    }
  }
  throw lastError
}

async function runQueries(queries, provenance, subset = null, injectSourceFailure = null) {
  const records = []
  for (const query of queries) {
    const startedAt = Date.now()
    let searchResult
    let fetchOverride
    if (injectSourceFailure) {
      const realFetch = globalThis.fetch
      fetchOverride = (url, init) => {
        const host = String(url)
        if (host.includes(injectSourceFailure)) {
          return Promise.resolve(new Response('Rate exceeded.', { status: 429, headers: { 'content-type': 'text/html' } }))
        }
        return realFetch(url, init)
      }
      searchResult = await searchAll(query, { fetch: fetchOverride })
    } else {
      searchResult = await searchAll(query)
    }
    const envelope = classifySearch(searchResult, LIVE_SOURCES)
    const papers = (envelope.papers ?? []).slice(0, 4)
    let matrix = null
    let compareError = null
    if (papers.length >= 2 && readKey()) {
      try {
        const result = await compareWithGlm({
          requestId: randomUUID(),
          papers: papers.map(paper => ({ id: paper.id, title: paper.title, abstract: paper.abstract })),
          columns: COLUMNS,
        }, { readKey })
        matrix = result.matrix
      } catch (error) {
        compareError = error instanceof Error ? error.message : String(error)
      }
    }
    const answerText = matrix ? answerTextOf(matrix) : ''
    records.push({
      query,
      provenance,
      subset,
      source_failure: injectSourceFailure ?? null,
      envelope: {
        status: envelope.status,
        degraded: envelope.degraded,
        missing_sources: envelope.missing_sources,
        unique_works_total: envelope.unique_works_total,
        single_source_evidence: envelope.single_source_evidence,
      },
      papers: papers.map(paper => ({
        id: paper.id, title: paper.title, abstract: paper.abstract,
        source: paper.source, doi: paper.doi ?? null, preferred_doi: paper.preferred_doi ?? null, year: paper.year ?? null,
      })),
      all_paper_count: searchResult.papers.length,
      answer_text: answerText || null,
      matrix_stats: matrix ? { filled: matrix.filled, total: matrix.total, unknown: matrix.unknown } : null,
      compare_error: compareError,
      latency_ms: Date.now() - startedAt,
      recorded_at: new Date().toISOString(),
    })
    process.stdout.write(`ran: ${query.slice(0, 50)}… [${envelope.status}, papers=${papers.length}, answer=${answerText ? 'yes' : 'no'}]\n`)
    await sleep(3_500) // arXiv TOU: 1 request / 3s
  }
  return records
}

async function stageRun() {
  ensureDir(`${KB_SAMPLES}/raw/records.jsonl`)
  const real = await runQueries(REAL_QUERIES, 'real-use')
  writeJsonl(`${KB_SAMPLES}/raw/records.jsonl`, real)
  process.stdout.write(`stage run: ${real.length} real records written\n`)
}

async function stageGoldset() {
  const records = existsSync(`${KB_SAMPLES}/raw/records.jsonl`) ? readJsonl(`${KB_SAMPLES}/raw/records.jsonl`) : []
  const rows = []
  let labelIndex = 0
  for (const record of records) {
    labelIndex += 1
    const goldIds = record.papers.map(paper => paper.id)
    const answerable = Boolean(record.answer_text) && goldIds.length >= 2
    rows.push({
      id: `GS-${String(labelIndex).padStart(3, '0')}`,
      query: record.query,
      reference: record.answer_text,
      gold_context_ids: goldIds,
      gold_contexts: record.papers.map(paper => paper.abstract),
      answerable,
      labeler: 'WorkBuddy-agent-firstpass',
      date: '2026-11-11',
      source_url: record.papers[0]?.doi ? `https://doi.org/${record.papers[0].doi}` : `product://search?q=${encodeURIComponent(record.query)}`,
      provenance: 'real-use',
      subset: record.subset ?? (record.envelope.status !== 'full' ? record.envelope.status : null),
      note: record.compare_error ? `compare_error: ${record.compare_error}` : (answerable ? 'first-pass annotation: gold contexts = retrieved papers used by matrix' : 'unanswerable: insufficient corpus or no supported cell'),
    })
  }
  for (const query of SYNTHETIC_QUERIES) {
    labelIndex += 1
    rows.push({
      id: `GS-${String(labelIndex).padStart(3, '0')}`,
      query,
      reference: null,
      gold_context_ids: [],
      gold_contexts: [],
      answerable: false,
      labeler: 'WorkBuddy-agent-firstpass',
      date: '2026-11-11',
      source_url: 'synthetic://constructed-no-context',
      provenance: 'synthetic',
      subset: null,
      note: 'synthetic unanswerable/low-context filler (≤40% bucket per 修正2), never counted as real-use',
    })
  }
  writeJsonl(`${KB_SAMPLES}/goldset/v1.jsonl`, rows)
  const realCount = rows.filter(row => row.provenance === 'real-use').length
  const unanswerable = rows.filter(row => !row.answerable).length
  process.stdout.write(`stage goldset: ${rows.length} rows, real=${realCount} (${(realCount / rows.length * 100).toFixed(0)}%), unanswerable=${unanswerable} (${(unanswerable / rows.length * 100).toFixed(0)}%)\n`)
}

async function stageJudge() {
  const rows = readJsonl(`${KB_SAMPLES}/goldset/v1.jsonl`)
  const results = []
  for (const row of rows) {
    if (!row.answerable || !row.reference) {
      results.push({ id: row.id, bucket_hint: row.provenance, faithfulness: null, total_claims: 0, supported: 0, skipped: 'no reference' })
      continue
    }
    try {
      const judgement = await judgeFaithfulness(row.reference, row.gold_contexts)
      results.push({
        id: row.id,
        query: row.query,
        provenance: row.provenance,
        bucket_hint: row.subset ?? 'full',
        ...judgement,
      })
      process.stdout.write(`judged ${row.id}: faithfulness=${judgement.faithfulness?.toFixed(2) ?? 'null'} (${judgement.supported}/${judgement.total})\n`)
    } catch (error) {
      results.push({ id: row.id, query: row.query, bucket_hint: row.subset ?? 'full', faithfulness: null, total_claims: 0, supported: 0, judge_error: error instanceof Error ? error.message : String(error) })
      process.stdout.write(`judged ${row.id}: JUDGE ERROR (${error instanceof Error ? error.message : error})\n`)
    }
    await sleep(1_200)
  }
  // V4 counterexamples: same conclusions, contexts rotated → "supported but factually wrong"
  const answerables = rows.filter(row => row.answerable && row.reference && row.gold_contexts.length > 0)
  const counterexamples = []
  for (let i = 0; i < Math.min(5, answerables.length); i += 1) {
    const row = answerables[i]
    const wrong = answerables[(i + 1) % answerables.length]
    try {
      const judgement = await judgeFaithfulness(row.reference, wrong.gold_contexts)
      counterexamples.push({
        id: `V4-CE-${i + 1}`,
        conclusion_from: row.id,
        contexts_from: wrong.id,
        ...judgement,
        verdict: 'faithfulness may be high while factually wrong — context truth is not this metric\'s job',
      })
    } catch (error) {
      counterexamples.push({ id: `V4-CE-${i + 1}`, conclusion_from: row.id, contexts_from: wrong.id, judge_error: error instanceof Error ? error.message : String(error) })
    }
    await sleep(1_200)
  }
  // Degraded subset: single-source 429 injection on 6 real queries
  const degradedQueries = rows.filter(row => row.provenance === 'real-use').slice(0, 6).map(row => row.query)
  const degradedRecords = await runQueries(degradedQueries, 'real-use', 'degraded-10pct', 'export.arxiv.org')
  const degradedResults = []
  for (const record of degradedRecords) {
    if (!record.answer_text) {
      degradedResults.push({ query: record.query, envelope: record.envelope, faithfulness: null, note: 'no answer produced under degraded retrieval' })
      continue
    }
    try {
      const judgement = await judgeFaithfulness(record.answer_text, record.papers.map(paper => paper.abstract))
      degradedResults.push({
        query: record.query,
        envelope: record.envelope,
        ...judgement,
        note: 'answer derived from partial sources only; must never be labelled 无证据',
      })
    } catch (error) {
      degradedResults.push({ query: record.query, envelope: record.envelope, judge_error: error instanceof Error ? error.message : String(error) })
    }
  }
  writeJsonl(`${KB_SAMPLES}/faithfulness/results.jsonl`, results)
  writeJsonl(`${KB_SAMPLES}/faithfulness/counterexamples-v4.jsonl`, counterexamples)
  writeJsonl(`${KB_SAMPLES}/degraded-10pct/results.jsonl`, degradedResults)
  process.stdout.write(`stage judge: ${results.length} results, ${counterexamples.length} counterexamples, ${degradedResults.length} degraded runs\n`)
}

function stageReport() {
  const raw = existsSync(`${KB_SAMPLES}/raw/records.jsonl`) ? readJsonl(`${KB_SAMPLES}/raw/records.jsonl`) : []
  const results = readJsonl(`${KB_SAMPLES}/faithfulness/results.jsonl`)
  const degraded = existsSync(`${KB_SAMPLES}/degraded-10pct/results.jsonl`) ? readJsonl(`${KB_SAMPLES}/degraded-10pct/results.jsonl`) : []
  const goldset = readJsonl(`${KB_SAMPLES}/goldset/v1.jsonl`)
  const counterexamples = existsSync(`${KB_SAMPLES}/faithfulness/counterexamples-v4.jsonl`) ? readJsonl(`${KB_SAMPLES}/faithfulness/counterexamples-v4.jsonl`) : []
  const summary = buildReport({ raw, goldset, results, degraded, counterexamples })
  ensureDir(`${KB_SAMPLES}/faithfulness/summary.json`)
  writeFileSync(`${KB_SAMPLES}/faithfulness/summary.json`, JSON.stringify(summary, null, 2))
  process.stdout.write(JSON.stringify(summary, null, 2) + '\n')
}

async function stageRecompare() {
  const records = readJsonl(`${KB_SAMPLES}/raw/records.jsonl`)
  for (const record of records) {
    if (record.papers.length < 2 || !readKey()) continue
    try {
      const result = await compareWithGlm({
        requestId: randomUUID(),
        papers: record.papers.map(paper => ({ id: paper.id, title: paper.title, abstract: paper.abstract })),
        columns: COLUMNS,
      }, { readKey })
      record.matrix = result.matrix
      record.answer_text = answerTextOf(result.matrix) || null
      record.matrix_stats = { filled: result.matrix.filled, total: result.matrix.total, unknown: result.matrix.unknown }
      record.compare_error = null
    } catch (error) {
      record.compare_error = error instanceof Error ? error.message : String(error)
    }
    process.stdout.write(`recompare ${record.query.slice(0, 40)}… answer=${record.answer_text ? 'yes' : 'no'} stats=${JSON.stringify(record.matrix_stats)}\n`)
    await sleep(1_200)
  }
  writeJsonl(`${KB_SAMPLES}/raw/records.jsonl`, records)
  process.stdout.write(`stage recompare: ${records.length} records refreshed\n`)
}

async function stageRejudge() {
  const rows = readJsonl(`${KB_SAMPLES}/goldset/v1.jsonl`)
  const results = readJsonl(`${KB_SAMPLES}/faithfulness/results.jsonl`)
  const byId = new Map(rows.map(row => [row.id, row]))
  for (const result of results) {
    const row = byId.get(result.id)
    const needs = result.judge_error || (row && row.answerable && row.reference && (result.total_claims === 0 || result.faithfulness === null))
    if (!needs) continue
    try {
      const judgement = await judgeFaithfulness(row.reference, row.gold_contexts)
      Object.assign(result, judgement, { judge_error: undefined })
      process.stdout.write(`rejudged ${result.id}: faithfulness=${judgement.faithfulness?.toFixed(2) ?? 'null'} (${judgement.supported}/${judgement.total})\n`)
    } catch (error) {
      result.judge_error = error instanceof Error ? error.message : String(error)
      process.stdout.write(`rejudged ${result.id}: still failing (${result.judge_error})\n`)
    }
    await sleep(1_500)
  }
  // Regenerate counterexamples with the hardened judge.
  const answerables = rows.filter(row => row.answerable && row.reference && row.gold_contexts.length > 0)
  const counterexamples = []
  for (let i = 0; i < Math.min(5, answerables.length); i += 1) {
    const row = answerables[i]
    const wrong = answerables[(i + 1) % answerables.length]
    try {
      const judgement = await judgeFaithfulness(row.reference, wrong.gold_contexts)
      counterexamples.push({
        id: `V4-CE-${i + 1}`,
        conclusion_from: row.id,
        contexts_from: wrong.id,
        ...judgement,
        verdict: 'faithfulness may be high while factually wrong — context truth is not this metric\'s job',
      })
      process.stdout.write(`CE-${i + 1}: faithfulness=${judgement.faithfulness?.toFixed(2) ?? 'null'} (${judgement.supported}/${judgement.total})\n`)
    } catch (error) {
      counterexamples.push({ id: `V4-CE-${i + 1}`, conclusion_from: row.id, contexts_from: wrong.id, judge_error: error instanceof Error ? error.message : String(error) })
    }
    await sleep(1_500)
  }
  writeJsonl(`${KB_SAMPLES}/faithfulness/results.jsonl`, results)
  writeJsonl(`${KB_SAMPLES}/faithfulness/counterexamples-v4.jsonl`, counterexamples)
  process.stdout.write(`stage rejudge: ${results.length} results refreshed, ${counterexamples.length} counterexamples\n`)
}

/**
 * Stage `recall` — OFFLINE retrieval evaluation, zero model calls. Compares the shipped
 * field-weighted baseline against BM25 on a fixed labelled fixture (synthetic, declared as such).
 * Reports recall@1/@2/@4 for both arms plus the dual-query expansion fan-out. Not a live-source claim.
 */
async function stageRecall() {
  const D = (id, title, abstract) => ({ id, title, abstract, authors: [], year: 2024 })
  const cases = [
    {
      query: 'reasoning agents tool use',
      relevant: ['R1', 'R2'],
      docs: [
        D('D1', 'Reasoning agents tool use overview', 'We discuss emissions trading and carbon taxes across regions.'),
        D('R2', 'Reasoning agents', 'A short note on tools.'),
        D('D2', 'Protein folding benchmarks', 'AlphaFold accuracy on CASP targets is reported.'),
        D('R1', 'A dense abstract study', 'reasoning agents reasoning agents reasoning agents with tool use; reasoning agents improve tool use.'),
        D('D3', 'Survey of surveys', 'A meta review of review papers in unrelated fields.'),
      ],
    },
    {
      query: 'retrieval augmented generation hallucination',
      relevant: ['G1'],
      docs: [
        D('G1', 'Grounded generation', 'retrieval augmented generation reduces hallucination; retrieval augmented generation cites sources; hallucination drops.'),
        D('X1', 'Retrieval augmented generation hallucination survey', 'A broad overview unrelated to measured hallucination rates.'),
        D('X2', 'Image segmentation', 'Convolutional masks for medical images.'),
      ],
    },
  ]
  const rows = cases.map(c => {
    const baseline = rankPapers(c.docs, c.query)
    const bm25 = bm25Rank(c.docs, c.query)
    return {
      query: c.query,
      expandedQueries: expandQuery(c.query).length,
      baseline: { r1: recallAtK(baseline, c.relevant, 1), r2: recallAtK(baseline, c.relevant, 2), r4: recallAtK(baseline, c.relevant, 4) },
      bm25: { r1: recallAtK(bm25, c.relevant, 1), r2: recallAtK(bm25, c.relevant, 2), r4: recallAtK(bm25, c.relevant, 4) },
    }
  })
  const mean = (arm, k) => rows.reduce((s, r) => s + r[arm][k], 0) / rows.length
  const summary = {
    generatedAt: new Date().toISOString(),
    provenance: 'synthetic offline fixture; zero model calls; not a live-source retrieval claim',
    cases: rows,
    meanRecall: {
      baseline: { r1: mean('baseline', 'r1'), r2: mean('baseline', 'r2'), r4: mean('baseline', 'r4') },
      bm25: { r1: mean('bm25', 'r1'), r2: mean('bm25', 'r2'), r4: mean('bm25', 'r4') },
    },
  }
  const out = resolve(fileURLToPath(new URL('..', import.meta.url)), 'artifacts', 'recall-eval.json')
  mkdirSync(dirname(out), { recursive: true })
  writeFileSync(out, `${JSON.stringify(summary, null, 2)}\n`)
  process.stdout.write(`stage recall: baseline r1=${summary.meanRecall.baseline.r1.toFixed(2)} bm25 r1=${summary.meanRecall.bm25.r1.toFixed(2)} -> ${out}\n`)
}

const stage = process.argv[2]
const stages = { run: stageRun, recompare: stageRecompare, goldset: stageGoldset, judge: stageJudge, rejudge: stageRejudge, report: stageReport, recall: stageRecall }
if (!stages[stage]) {
  process.stderr.write('usage: node dev/goldset-harness.mjs <run|recompare|goldset|judge|rejudge|report>\n')
  process.exit(1)
}
Promise.resolve(stages[stage]()).catch(error => {
  process.stderr.write(`stage ${stage} failed: ${error?.stack ?? error}\n`)
  process.exit(1)
})

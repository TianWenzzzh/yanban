import { describe, expect, it } from 'vitest'
// @ts-ignore -- report-metrics.mjs is a plain Node ESM module with no bundled type declarations
import { buildReport as buildReportUntyped } from '../dev/report-metrics.mjs'

type RawRecord = { matrix_stats?: { filled: number; total: number; unknown: number } }
type GoldRow = { id: string; provenance: string; answerable: boolean; reference: string | null; subset?: string | null; gold_contexts?: string[] }
type ResultRow = { id: string; bucket_hint?: string; faithfulness: number | null }
type DegradedRow = { faithfulness: number | null; envelope?: { status?: string } }
type ReportInput = { raw: RawRecord[]; goldset: GoldRow[]; results: ResultRow[]; degraded: DegradedRow[]; counterexamples: unknown[] }
type Bucket = { n: number; faithfulness_mean: number | null; excluded_non_numeric: number; excluded_no_context: number }
type Report = {
  goldset: { total: number; real_use: number; synthetic: number; unanswerable: number; unanswerable_ratio: number }
  buckets: Record<'full' | 'degraded' | 'no_evidence_confirmed' | 'unavailable', Bucket>
  quality_metrics: {
    structure_pass_rate: { filled: number; total: number; rate: number | null; n_records: number }
    faithfulness: { mean: number | null; n: number; bucket: string }
    citation_support_rate: { supported: number; total: number; rate: number | null; n: number }
  }
  refusal_accuracy: { correct: number; total: number; rate: number | null; n: number }
  pseudo_no_evidence: { count: number; ids: string[] }
  weighted_overview: { faithfulness_mean: number | null; weights: Record<string, number>; total_n: number }
  v4_counterexamples: number
}
const buildReport = buildReportUntyped as (input: ReportInput) => Report

/** Hand-computable fixture: structure 3/6=0.5, refusal 2/2=1.0, full mean 0.8(n=1), degraded 0.5(n=1). */
function fixture(): ReportInput {
  return {
    raw: [
      { matrix_stats: { filled: 1, total: 3, unknown: 2 } },
      { matrix_stats: { filled: 2, total: 3, unknown: 1 } },
    ],
    goldset: [
      { id: 'GS-001', provenance: 'real-use', answerable: true, reference: 'supported answer', subset: null },
      { id: 'GS-002', provenance: 'real-use', answerable: false, reference: null, subset: null },
      { id: 'GS-003', provenance: 'real-use', answerable: false, reference: null, subset: null },
      { id: 'GS-004', provenance: 'synthetic', answerable: false, reference: null, subset: null },
    ],
    results: [
      { id: 'GS-001', bucket_hint: 'full', faithfulness: 0.8 },
      { id: 'GS-002', bucket_hint: 'real-use', faithfulness: null },
      { id: 'GS-003', bucket_hint: 'real-use', faithfulness: null },
      { id: 'GS-004', bucket_hint: 'synthetic', faithfulness: null },
    ],
    degraded: [{ faithfulness: 0.5, envelope: { status: 'degraded' } }],
    counterexamples: [{}, {}, {}, {}, {}],
  }
}

describe('buildReport reproduces CRIT-01 V5/V6/V7-4/V8 metrics (contract §5/§6)', () => {
  it('emits the V5 three numbers each with n, computed from raw matrix_stats', () => {
    const report = buildReport(fixture())
    expect(report.quality_metrics.structure_pass_rate).toMatchObject({ filled: 3, total: 6, rate: 0.5, n_records: 2 })
    expect(report.quality_metrics.faithfulness).toMatchObject({ mean: 0.8, n: 1, bucket: 'full' })
    // citation support is guaranteed by validateCell construction: every filled cell has evidence ⊆ source.
    expect(report.quality_metrics.citation_support_rate).toMatchObject({ supported: 3, total: 3, rate: 1, n: 3 })
  })

  it('single-lists refusal_accuracy over real-use unanswerables with n (V6), excluding synthetic', () => {
    const report = buildReport(fixture())
    expect(report.refusal_accuracy).toMatchObject({ correct: 2, total: 2, rate: 1, n: 2 })
  })

  it('keeps four buckets separate, never cross-contaminates faithfulness, n=0 → null not 0/1', () => {
    const report = buildReport(fixture())
    expect(report.buckets.full).toMatchObject({ n: 1, faithfulness_mean: 0.8 })
    expect(report.buckets.degraded).toMatchObject({ n: 1, faithfulness_mean: 0.5 })
    expect(report.buckets.no_evidence_confirmed.n).toBe(0)
    expect(report.buckets.no_evidence_confirmed.faithfulness_mean).toBeNull()
    expect(report.buckets.unavailable.faithfulness_mean).toBeNull()
    // full drops the 3 null-faithfulness fixture rows (GS-002/003/004); degraded drops none.
    expect(report.buckets.full.excluded_non_numeric).toBe(3)
    expect(report.buckets.degraded.excluded_non_numeric).toBe(0)
  })

  it('gives a weighted overview with explicit weights and total n (V7-4 / §6)', () => {
    const report = buildReport(fixture())
    expect(report.weighted_overview.weights).toEqual({ full: 1, degraded: 1 })
    expect(report.weighted_overview.total_n).toBe(2)
    expect(report.weighted_overview.faithfulness_mean).toBeCloseTo(0.65, 10)
  })

  it('reports zero pseudo-no-evidence when no answerable sample landed no_evidence_confirmed (V8)', () => {
    const report = buildReport(fixture())
    expect(report.pseudo_no_evidence).toMatchObject({ count: 0, ids: [] })
  })

  it('counts v4 counterexamples and goldset provenance split', () => {
    const report = buildReport(fixture())
    expect(report.v4_counterexamples).toBe(5)
    expect(report.goldset).toMatchObject({ total: 4, real_use: 3, synthetic: 1, unanswerable: 3 })
  })
})

describe('buildReport negative controls — the metrics must fire on bad data', () => {
  it('V8 fires when an answerable=true sample is labelled no_evidence_confirmed', () => {
    const input = fixture()
    input.goldset.push({ id: 'GS-009', provenance: 'real-use', answerable: true, reference: 'x', subset: 'no_evidence_confirmed' })
    const report = buildReport(input)
    expect(report.pseudo_no_evidence.count).toBe(1)
    expect(report.pseudo_no_evidence.ids).toEqual(['GS-009'])
  })

  it('refusal_accuracy drops when a real unanswerable sample produced an answer (wrong refusal)', () => {
    const input = fixture()
    input.goldset.push({ id: 'GS-010', provenance: 'real-use', answerable: false, reference: 'should not have answered', subset: null })
    const report = buildReport(input)
    expect(report.refusal_accuracy).toMatchObject({ correct: 2, total: 3, n: 3 })
    expect(report.refusal_accuracy.rate).toBeCloseTo(2 / 3, 10)
  })

  it('n=0 refusal and structure denominators yield null, never 0 or 1', () => {
    const input = fixture()
    input.goldset = input.goldset.filter(row => row.answerable) // no unanswerables
    input.raw = [] // no matrix stats
    const report = buildReport(input)
    expect(report.refusal_accuracy.rate).toBeNull()
    expect(report.refusal_accuracy.n).toBe(0)
    expect(report.quality_metrics.structure_pass_rate.rate).toBeNull()
    expect(report.quality_metrics.structure_pass_rate.total).toBe(0)
    expect(report.quality_metrics.citation_support_rate.rate).toBeNull()
  })

  it('empty quality buckets give a null weighted overview, not a fabricated mean', () => {
    const input = fixture()
    input.results = []
    input.degraded = []
    const report = buildReport(input)
    expect(report.weighted_overview.faithfulness_mean).toBeNull()
    expect(report.weighted_overview.total_n).toBe(0)
  })

  it('excluded_non_numeric fires when a degraded record has non-numeric faithfulness', () => {
    const input = fixture()
    input.degraded.push({ faithfulness: null, envelope: { status: 'degraded' } })
    const report = buildReport(input)
    expect(report.buckets.degraded.n).toBe(1)
    expect(report.buckets.degraded.excluded_non_numeric).toBe(1)
  })

  it('excludes unjudgeable no-context rows from the mean and discloses the count', () => {
    const input = fixture()
    input.goldset[0] = { ...input.goldset[0], gold_contexts: ['', ''] }
    const report = buildReport(input)
    expect(report.buckets.full.n).toBe(0)
    expect(report.buckets.full.excluded_no_context).toBe(1)
    expect(report.buckets.full.faithfulness_mean).toBeNull()
  })
})
/**
 * Pure report aggregation for the goldset/faithfulness harness (contract v2.4 §5/§6, CRIT-01
 * V5/V6/V7-4/V8). No network, no model, no file I/O — the harness reads the JSONL files and
 * passes them here so the metric set is reproducible by command and guarded by a unit test.
 *
 * Every mean carries n; n=0 yields null (never 0 or 1). faithfulness is never mixed across
 * buckets; the weighted overview is the only cross-bucket number and states its weights.
 */

const mean = values => (values.length === 0 ? null : values.reduce((a, b) => a + b, 0) / values.length)
const sum = (items, pick) => items.reduce((total, item) => total + (pick(item) ?? 0), 0)
const isNum = value => typeof value === 'number'

function bucketOf(hint) {
  if (hint === 'degraded-10pct' || hint === 'degraded') return 'degraded'
  if (hint === 'no_evidence_confirmed') return 'no_evidence_confirmed'
  if (hint === 'unavailable') return 'unavailable'
  return 'full'
}

/**
 * @param {{raw: Array, goldset: Array, results: Array, degraded: Array, counterexamples: Array}} data
 */
export function buildReport(data) {
  const raw = data.raw ?? []
  const goldset = data.goldset ?? []
  const results = data.results ?? []
  const degraded = data.degraded ?? []
  const counterexamples = data.counterexamples ?? []

  const buckets = { full: [], degraded: [], no_evidence_confirmed: [], unavailable: [] }
  // Count records dropped from each bucket's mean (non-numeric faithfulness: unanswerable /
  // synthetic / judge-error). The old `nulls` field counted nulls among already-filtered items,
  // so it was structurally always 0 and hid the real exclusions.
  const excluded = { full: 0, degraded: 0, no_evidence_confirmed: 0, unavailable: 0 }
  // Answerable rows whose gold_contexts are all empty are unjudgeable (no evidence to entail
  // against); a judge run on them yields degenerate scores. Exclude them from the mean and
  // disclose the count instead of letting degenerate 0/1 values pollute the bucket.
  const noContext = new Set(goldset
    .filter(row => row.answerable && row.reference
      && Array.isArray(row.gold_contexts) && row.gold_contexts.length > 0
      && !row.gold_contexts.some(c => (c || '').trim()))
    .map(row => row.id))
  const excludedNoContext = { full: 0, degraded: 0, no_evidence_confirmed: 0, unavailable: 0 }
  for (const result of results) {
    const bucket = bucketOf(result.bucket_hint)
    if (noContext.has(result.id)) { excludedNoContext[bucket] += 1; continue }
    if (!isNum(result.faithfulness)) { excluded[bucket] += 1; continue }
    buckets[bucket].push(result)
  }
  for (const result of degraded) {
    if (isNum(result.faithfulness)) buckets.degraded.push(result)
    else excluded.degraded += 1
  }

  // V5 number 1: structural validation pass rate over every matrix cell the product produced.
  const withStats = raw.filter(record => record.matrix_stats)
  const filled = sum(withStats, record => record.matrix_stats.filled)
  const totalCells = sum(withStats, record => record.matrix_stats.total)

  // V6: refusal accuracy over real-use unanswerables (synthetic fillers are not product refusals).
  const realUnanswerable = goldset.filter(row => row.provenance === 'real-use' && !row.answerable)
  const refused = realUnanswerable.filter(row => row.reference === null || row.reference === '')

  // V8: an answerable sample that landed no_evidence_confirmed is missed recall, never a refusal.
  const missed = goldset.filter(row => row.answerable && row.subset === 'no_evidence_confirmed')

  const fullMean = mean(buckets.full.map(item => item.faithfulness))
  const degradedMean = mean(buckets.degraded.map(item => item.faithfulness))
  const weights = { full: buckets.full.length, degraded: buckets.degraded.length }
  const totalN = weights.full + weights.degraded
  const weightedMean = totalN === 0 ? null
    : ((fullMean ?? 0) * weights.full + (degradedMean ?? 0) * weights.degraded) / totalN

  return {
    generated_at: new Date().toISOString(),
    goldset: {
      total: goldset.length,
      real_use: goldset.filter(row => row.provenance === 'real-use').length,
      synthetic: goldset.filter(row => row.provenance === 'synthetic').length,
      unanswerable: goldset.filter(row => !row.answerable).length,
      unanswerable_ratio: goldset.length === 0 ? null : goldset.filter(row => !row.answerable).length / goldset.length,
    },
    buckets: Object.fromEntries(Object.entries(buckets).map(([name, items]) => [name, {
      n: items.length,
      faithfulness_mean: mean(items.map(item => item.faithfulness)),
      excluded_non_numeric: excluded[name],
      excluded_no_context: excludedNoContext[name],
    }])),
    quality_metrics: {
      structure_pass_rate: {
        filled, total: totalCells,
        rate: totalCells === 0 ? null : filled / totalCells,
        n_records: withStats.length,
        caliber: 'sum(matrix_stats.filled) / sum(matrix_stats.total) over real-use records; validateCell structural pass',
      },
      faithfulness: {
        mean: fullMean, n: buckets.full.length, bucket: 'full',
        caliber: 'full-bucket mean (primary quality bucket); other buckets in buckets.*, weighted total in weighted_overview',
      },
      citation_support_rate: {
        supported: filled, total: filled,
        rate: filled === 0 ? null : 1,
        n: filled,
        caliber: 'validateCell construction: a cell passes only when evidence is a contiguous substring of source, so support is 1.0 by construction among filled cells',
      },
    },
    refusal_accuracy: {
      correct: refused.length, total: realUnanswerable.length,
      rate: realUnanswerable.length === 0 ? null : refused.length / realUnanswerable.length,
      n: realUnanswerable.length,
      caliber: 'real-use goldset answerable=false where the product produced no supported answer (reference null); synthetic fillers excluded; not mixed into faithfulness',
    },
    pseudo_no_evidence: {
      count: missed.length, ids: missed.map(row => row.id),
      caliber: 'answerable=true labelled no_evidence_confirmed = missed recall (V8); must be zero, never counted as refusal',
    },
    weighted_overview: {
      faithfulness_mean: weightedMean, weights, total_n: totalN,
      note: 'weighted by bucket n across full+degraded; total_n counts clean(full)+injected(degraded) RECORDS, so a goldset question re-run under injection appears in both buckets (total_n is record-count, not unique-question count); the primary full mean is the unique-question clean mean. no_evidence_confirmed/unavailable excluded from quality mean per contract §5/§6',
    },
    v4_counterexamples: counterexamples.length,
  }
}
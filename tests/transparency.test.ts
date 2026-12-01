import { describe, expect, it } from 'vitest'
import { spawnSync } from 'node:child_process'
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  auditLayerSentence,
  buildPayload,
  collectRounds,
  deriveRange,
  fillRateSentence,
  emptyAbstractBackfill,
  honestySummary,
  selectAuditAt,
  validateEvidencePaths,
} from '../dev/transparency-core.mjs'

/**
 * The transparency page is the evidence page the forum post links to. Its fill-rate table must be
 * the COMPLETE set of measured rounds (each row carrying the evidence path it came from), the
 * reported range must be DERIVED from those rows, and no historical literal may survive next to a
 * table it contradicts.
 */
const corpus = [
  {
    path: 'artifacts/cloud/20261113T204125Z-fillrate/fillrate.json',
    text: JSON.stringify({
      mode: 'live',
      rounds: [
        { receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] },
        { receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] },
      ],
    }),
  },
  {
    path: 'artifacts/cloud/20261123T100500Z-real-topic-react/real-topic-evidence.json',
    text: '{"mode":"live","receipt":"本次比较完成：填入 2 / 8 格，未知 6 格"}',
  },
  {
    path: 'artifacts/cloud/20261114T040741Z/evidence.json',
    text: '{"mode":"live","receipt":"本次比较完成：填入 9 / 16 格，未知 7 格"}',
  },
  {
    path: 'artifacts/cloud/20261123T095018Z/evidence.json',
    text: '{"mode":"live","receipt":"本次比较完成：填入 11 / 16 格，未知 5 格"}',
  },
  {
    path: 'artifacts/cloud/20261123T095018Z/evidence.json',
    text: '{"mode":"sample","receipt":"本次比较完成：填入 8 / 12 格，未知 4 格"}',
  },
]

describe('B8 honesty summary', () => {
  const audit = {
    corpusFiles: 3, cells: 12, filled: 8, verdictDifferences: 0, rejectedByCurrentGate: 2,
    rejectionGroups: { fidelity: 1, abstention: 1 }, spanCovered: 7, artefact: 'artifacts/x/',
  }

  it('derives unknown rate and span coverage from the measured audit, never typed by hand', () => {
    expect(honestySummary(audit)).toEqual({
      cells: 12, filled: 8, unknown: 4, unknownRate: 4 / 12,
      rejectedByCurrentGate: 2, rejectionGroups: { fidelity: 1, abstention: 1 },
      spanCovered: 7, spanCoverage: 7 / 8,
    })
  })

  it('returns null without an audit measurement', () => {
    expect(honestySummary(null)).toBeNull()
  })

  it('guards divide-by-zero on an empty corpus', () => {
    expect(honestySummary({ ...audit, cells: 0, filled: 0, spanCovered: 0 })).toMatchObject({ unknownRate: 0, spanCoverage: 0 })
  })

  it('surfaces the unknown rate in the audit-layer sentence', () => {
    expect(auditLayerSentence(audit)).toContain('未知率 33.3%')
  })

  it('carries the honesty summary into the payload', () => {
    const payload = buildPayload({ rounds: [], range: null, audit, gateVersion: '3', quota: { dailyCompareLimit: 60, failClosed: true, sourceTimeoutMs: 8000 }, backfill: { source: 'OpenAlex filter=doi batch', emptyAbstractsCloud: null, note: 'n/a' } })
    expect(payload.honesty).toMatchObject({ unknown: 4, unknownRate: 4 / 12, spanCovered: 7 })
  })
})

describe('transparency payload helpers', () => {
  it('collects every measured round, deduped, with its evidence path', () => {
    const rows = collectRounds(corpus)
    // Equal-valued rounds are separate measurements; only the frozen 8/12 snapshot is excluded.
    expect(rows.map(row => `${row.stamp} ${row.filled}/${row.total}`)).toEqual([
      '20261113T204125Z 4/8',
      '20261113T204125Z 4/8',
      '20261123T100500Z 2/8',
      '20261114T040741Z 9/16',
      '20261123T095018Z 11/16',
      '20261123T095018Z 8/12',
    ])
    for (const row of rows) expect(row.evidencePath).toMatch(/^artifacts\/cloud\/.+/)
  })

  it('collects the authoritative T3-compare task even without a file-level mode', () => {
    const rows = collectRounds([{
      path: 'artifacts/cloud/20261123T100500Z-real-topic-react/real-topic-evidence.json',
      text: JSON.stringify({ tasks: [{ id: 'T3-compare', receipt: ['本次比较完成：填入 2 / 8 格，未知 6 格'] }] }),
    }])
    expect(rows).toHaveLength(1)
    expect(rows[0]).toMatchObject({ kind: '真实比较', filled: 2, total: 8, roundId: 'T3-compare' })
  })

  it('keeps equal-valued rounds distinct and deduplicates only the same round identity', () => {
    const rows = collectRounds([
      {
        path: 'artifacts/cloud/20261123T180000Z/fillrate.json',
        text: JSON.stringify({ mode: 'live', rounds: [
          { id: 'r1', receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] },
          { id: 'r2', receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] },
        ] }),
      },
      {
        path: 'artifacts/cloud/20261123T180000Z/acceptance-summary.json',
        text: JSON.stringify({ compare: { roundId: 'r1', receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] } }),
      },
    ])
    expect(rows.map(row => row.roundId)).toEqual(['r1', 'r2'])
  })

  it('deduplicates supplemental and acceptance mirrors of the same compare round', () => {
    const rows = collectRounds([
      {
        path: 'artifacts/cloud/20261123T180000Z/supplemental-evidence.json',
        text: JSON.stringify({ steps: [{ name: 'compare-evidence', receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] }] }),
      },
      {
        path: 'artifacts/cloud/20261123T180000Z/acceptance-summary.json',
        text: JSON.stringify({ compare: { receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] } }),
      },
    ])
    expect(rows).toHaveLength(1)
    expect(rows[0].roundId).toBe('compare')
  })

  it('rejects conflicting receipts that claim the same round identity', () => {
    expect(() => collectRounds([{
      path: 'artifacts/cloud/20261123T180000Z/evidence.json',
      text: JSON.stringify({ steps: [
        { name: 'live-compare', receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] },
        { name: 'live-compare', receipt: ['本次比较完成：填入 5 / 8 格，未知 3 格'] },
      ] }),
    }])).toThrow(/conflicting|same round/i)
  })

  it('labels the frozen sample rows and keeps real comparisons apart', () => {
    const rows = collectRounds(corpus)
    const sample = rows.filter(row => row.kind === '示例快照')
    const measured = rows.filter(row => row.kind === '真实比较')
    expect(sample).toHaveLength(1)
    expect(sample[0].kind).toBe('示例快照')
    expect(measured.every(row => row.kind === '真实比较')).toBe(true)
  })

  it('derives the range from the measured rows only, including the low rounds', () => {
    const range = deriveRange(collectRounds(corpus))
    expect(range).not.toBeNull()
    expect(range!.rounds).toBe(5)
    expect(range!.minRate).toBeCloseTo(2 / 8, 6)
    expect(range!.maxRate).toBeCloseTo(11 / 16, 6)
    expect(range!.minReceipt).toContain('2 / 8')
    expect(range!.maxReceipt).toContain('11 / 16')
  })

  it('reports the derived range and never a stale historical literal', () => {
    const rows = collectRounds(corpus)
    const sentence = fillRateSentence(deriveRange(rows))
    expect(sentence).toContain('25.0%')
    expect(sentence).toContain('68.8%')
    expect(sentence).toContain('5 次真实比较')
    expect(sentence).not.toMatch(/3[–\-]6\/16/)
  })

  it('keeps a real twelve-cell comparison measured instead of inferring sample from its size', () => {
    const rows = collectRounds([{
      path: 'artifacts/cloud/20261123T180000Z-real/acceptance-summary.json',
      text: '{"mode":"live","receipt":"本次比较完成：填入 5 / 12 格，未知 7 格"}',
    }])
    expect(rows[0].kind).toBe('真实比较')
    expect(deriveRange(rows)?.rounds).toBe(1)
  })

  it('separates sample and live receipt steps stored in the same evidence file', () => {
    const rows = collectRounds([{
      path: 'artifacts/cloud/20261123T180000Z-mixed/evidence.json',
      text: JSON.stringify({
        steps: [
          { name: 'sample-flow', sampleMatrix: '冻结示例矩阵：填入 8 / 12 格，未知 4 格' },
          { name: 'live-compare', receipt: ['本次比较完成：填入 4 / 8 格，未知 4 格'] },
        ],
      }),
    }])
    expect(rows.map(row => [row.kind, row.filled, row.total])).toEqual([
      ['示例快照', 8, 12],
      ['真实比较', 4, 8],
    ])
  })

  it('refuses to classify a receipt with no authoritative mode', () => {
    expect(() => collectRounds([{
      path: 'artifacts/cloud/20261123T180000Z-unknown/evidence.json',
      text: '{"receipt":"本次比较完成：填入 8 / 12 格，未知 4 格"}',
    }])).toThrow(/mode|kind/i)
  })

  it('reads the latest authoritative empty-abstract count and preserves unknown when absent', () => {
    expect(emptyAbstractBackfill([
      { dir: '20261113T203615Z', value: { steps: [{ name: 'live-search', emptyAbstracts: 0 }] } },
      { dir: '20261123T180000Z', value: {} },
    ])).toMatchObject({ emptyAbstractsCloud: null, note: expect.stringMatching(/未测量|未知/) })
    expect(emptyAbstractBackfill([
      { dir: '20261123T180000Z', value: { steps: [{ name: 'live-search', emptyAbstracts: 3 }] } },
    ])).toMatchObject({ emptyAbstractsCloud: 3, note: expect.stringContaining('20261123T180000Z') })
  })

  it('rejects evidence paths outside the repository and missing required receipts', () => {
    expect(() => validateEvidencePaths([
      { path: '../outside.json' },
      { path: '/absolute.json' },
    ], () => true)).toThrow(/outside|relative|repository/i)
    expect(() => validateEvidencePaths([
      { path: 'artifacts/cloud/missing/evidence.json' },
    ], rel => rel !== 'artifacts/cloud/missing/evidence.json')).toThrow(/missing|evidence/i)
    expect(validateEvidencePaths([{ path: 'artifacts/cloud/present/evidence.json' }], () => true)).toHaveLength(1)
  })

  it('quotes the audit-layer reading from the measurement artefact', () => {
    const sentence = auditLayerSentence({
      corpusFiles: 9,
      cells: 122,
      filled: 65,
      verdictDifferences: 0,
      rejectedByCurrentGate: 2,
      artefact: 'artifacts/20261123T170000Z-transparency-audit/',
    })
    expect(sentence).toContain('122')
    expect(sentence).toContain('判定差异 0 格')
    expect(sentence).toContain('artifacts/20261123T170000Z-transparency-audit/')
  })

  it('builds a payload whose table rows are auditable and whose limits match the table', () => {
    const rows = collectRounds(corpus)
    const payload = buildPayload({
      rounds: rows,
      range: deriveRange(rows),
      audit: {
        corpusFiles: 9,
        cells: 122,
        filled: 65,
        verdictDifferences: 0,
        rejectedByCurrentGate: 2,
        artefact: 'artifacts/20261123T170000Z-transparency-audit/',
      },
      gateVersion: '2',
      quota: { dailyCompareLimit: 60, failClosed: true, sourceTimeoutMs: 8000 },
      recall: null,
      recallProvenance: 'recall eval not yet run',
      backfill: { source: 'OpenAlex filter=doi batch', emptyAbstractsCloud: 0, note: '云端验收 20261123T164127Z emptyAbstracts=0' },
    })
    expect(payload.fillRateTable).toHaveLength(rows.length)
    for (const row of payload.fillRateTable) {
      expect(row.evidencePath).toBeTruthy()
      expect(row.receipt).toBeTruthy()
    }
    expect(payload.fillRateRange?.measuredRounds).toBe(5)
    const limits = payload.knownLimitations.join('\n')
    expect(limits).not.toMatch(/3[–\-]6\/16/)
    expect(limits).toContain('25.0%–68.8%')
    expect(limits).toContain('判定差异 0 格')
  })

  it('selects the latest audit snapshot no later than the payload generation', () => {
    const older = { stamp: '20261129T090000Z', marker: 'older' }
    const exact = { stamp: '20261129T100000Z', marker: 'exact' }
    const later = { stamp: '20261129T110000Z', marker: 'later' }
    expect(selectAuditAt([older, later, exact], '2026-11-29T10:00:00.123Z')).toBe(exact)
  })

  it('refuses to certify a payload without an audit at or before its generation', () => {
    expect(() => selectAuditAt([{ stamp: '20261129T110000Z' }], '2026-11-29T10:00:00.000Z')).toThrow(/audit|snapshot/i)
    expect(() => selectAuditAt([], '2026-11-29T10:00:00.000Z')).toThrow(/audit|snapshot/i)
  })

  it('audits the stored cloud corpus with fillrate receipts classified as live', () => {
    const root = fileURLToPath(new URL('..', import.meta.url))
    const payload = JSON.parse(readFileSync(join(root, 'src/demo/transparency.json'), 'utf8'))
    const result = spawnSync(process.execPath, ['dev/transparency-audit.mjs'], {
      cwd: root,
      encoding: 'utf8',
      env: { ...process.env, PYTHONUTF8: '1', PYTHONDONTWRITEBYTECODE: '1' },
    })
    expect(result.status, result.stderr || result.stdout).toBe(0)
    expect(result.stdout).toContain('transparency-audit:')
    const audits = readdirSync(join(root, 'artifacts'))
      .filter(name => name.endsWith('-transparency-audit'))
      .map(name => JSON.parse(readFileSync(join(root, 'artifacts', name, 'transparency-audit.json'), 'utf8')))
    const audit = selectAuditAt(audits, payload.generatedAt)
    expect(audit.receipts.rounds).toEqual(payload.fillRateTable)
  })
})

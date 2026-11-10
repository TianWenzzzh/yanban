# Task 3 review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: task-2-head (standalone source snapshot; no Git commits)
Head: task-3-head (standalone source snapshot; no Git commits)
Base manifest: task-2-head.sha256
Head manifest: task-3-head.sha256

The following diff was produced with `git diff --no-index` between the two standalone source snapshots. Snapshot scope excludes `.superpowers`, `node_modules`, `dist`, and `artifacts`.

## Diff stat

 .../task-3-head/functions/core/matrix.ts"          | 61 ++++++++++++++++
 .../task-3-head/tests/matrix.test.ts"              | 81 ++++++++++++++++++++++
 2 files changed, 142 insertions(+)

## Full diff

diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-head/functions/core/matrix.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-head/functions/core/matrix.ts"
new file mode 100644
index 0000000..2de650f
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-head/functions/core/matrix.ts"
@@ -0,0 +1,61 @@
+import type { Paper } from './paper'
+
+export const UNKNOWN = '未知'
+export type ComparisonColumn = { key: string; label: string }
+export type MatrixCell = { value: string; evidence: string }
+export type ComparisonMatrix = {
+  columns: ComparisonColumn[]
+  rows: Array<{ id: string; title: string; cells: Record<string, MatrixCell> }>
+  filled: number; total: number; unknown: number
+}
+
+export const MATRIX_VALIDATOR_VERSION = '1'
+export function matrixCacheKey(
+  papers: Paper[], columns: ComparisonColumn[], validator = MATRIX_VALIDATOR_VERSION,
+): string {
+  return JSON.stringify({
+    validator,
+    papers: papers.map(({ id, title, abstract }) => ({ id, title, abstract })),
+    columns: columns.map(({ key, label }) => ({ key, label })),
+  })
+}
+
+const NO_CONTENT = ['未提供', '没有提供', '未提及', '未说明', '未给出', '原文未', 'not provided', '未报告']
+const norm = (text: string) => text.replace(/\s+/g, ' ').trim()
+
+function unsupported(answer: string, source: string): boolean {
+  const tokens = answer.match(/\d+(?:[.,]\d+)?|[A-Za-z][A-Za-z0-9+._-]{1,}/g) ?? []
+  return tokens.some(token => !source.includes(token))
+}
+
+export function validateCell(input: unknown, source: string): MatrixCell {
+  if (!input || typeof input !== 'object') return { value: UNKNOWN, evidence: '' }
+  const value = input as Record<string, unknown>
+  if (typeof value.answer !== 'string' || typeof value.evidence !== 'string') return { value: UNKNOWN, evidence: '' }
+  const answer = value.answer.trim()
+  const evidence = value.evidence.trim()
+  if (!answer || answer === UNKNOWN || NO_CONTENT.some(text => answer.includes(text))) return { value: UNKNOWN, evidence: '' }
+  if (answer.length > 160 || evidence.length > 220 || !evidence) return { value: UNKNOWN, evidence: '' }
+  if (!norm(source).includes(norm(evidence)) || unsupported(answer, source)) return { value: UNKNOWN, evidence: '' }
+  return { value: answer, evidence }
+}
+
+export function validateMatrixPayload(raw: unknown, papers: Paper[], columns: ComparisonColumn[]): ComparisonMatrix {
+  const items = Array.isArray(raw) ? raw
+    : raw && typeof raw === 'object' && Array.isArray((raw as { items?: unknown }).items)
+      ? (raw as { items: unknown[] }).items : []
+  const byId = new Map(items.filter(item => item && typeof item === 'object')
+    .map(item => [String((item as { id?: unknown }).id ?? ''), item]))
+  let filled = 0
+  const rows = papers.map(paper => {
+    const item = byId.get(paper.id) as Record<string, unknown> | undefined
+    const cells: Record<string, MatrixCell> = {}
+    for (const column of columns) {
+      cells[column.key] = validateCell(item?.[column.key], `${paper.title}\n${paper.abstract}`)
+      if (cells[column.key].value !== UNKNOWN) filled += 1
+    }
+    return { id: paper.id, title: paper.title, cells }
+  })
+  const total = papers.length * columns.length
+  return { columns, rows, filled, total, unknown: total - filled }
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-head/tests/matrix.test.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-head/tests/matrix.test.ts"
new file mode 100644
index 0000000..5ecde93
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-head/tests/matrix.test.ts"
@@ -0,0 +1,81 @@
+import { describe, expect, it } from 'vitest'
+import type { Paper } from '../functions/core/paper'
+import { UNKNOWN, matrixCacheKey, validateCell, validateMatrixPayload } from '../functions/core/matrix'
+
+const source = 'We use CLIP to embed URLs and reach 96.2% accuracy on 50000 pages.'
+
+const papers: Paper[] = [
+  {
+    key: 'doi:p1', id: 'p1', title: 'First paper', abstract: source, authors: ['A. Author'],
+    year: 2026, doi: '10.1/p1', url: 'https://example.test/p1', source: 'sample',
+    status: 'unread', exclusionReason: '',
+  },
+  {
+    key: 'doi:p2', id: 'p2', title: 'Second paper', abstract: 'Second abstract.', authors: ['B. Author'],
+    year: 2025, doi: '10.1/p2', url: 'https://example.test/p2', source: 'sample',
+    status: 'read', exclusionReason: '',
+  },
+]
+const columns = [{ key: 'method', label: '方法' }]
+
+describe('evidence validator', () => {
+  it.each([
+    ['plain string', '用 CLIP 嵌入 URL'],
+    ['missing evidence', { answer: '用 CLIP 嵌入 URL', evidence: '' }],
+    ['invented evidence', { answer: '50000 个页面', evidence: 'not in source' }],
+    ['invented number', { answer: '准确率 99%', evidence: 'reach 96.2% accuracy' }],
+    ['invented term', { answer: '用 BERT 嵌入 URL', evidence: 'We use CLIP to embed URLs' }],
+    ['empty statement', { answer: '原文未提供具体数值', evidence: 'reach 96.2% accuracy' }],
+  ])('%s becomes unknown', (_name, input) => {
+    expect(validateCell(input, source)).toEqual({ value: UNKNOWN, evidence: '' })
+  })
+
+  it('keeps a supported answer and verbatim evidence', () => {
+    expect(validateCell({ answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }, source))
+      .toEqual({ value: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' })
+  })
+
+  it('rejects a one-character evidence mutation', () => {
+    const valid = { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }
+    expect(validateCell(valid, source)).toEqual({ value: valid.answer, evidence: valid.evidence })
+    expect(validateCell({ ...valid, evidence: 'We use CLIP to embed URLx' }, source))
+      .toEqual({ value: UNKNOWN, evidence: '' })
+  })
+})
+
+describe('matrix payload alignment', () => {
+  it('makes an omitted second paper unknown and balances the counts', () => {
+    const matrix = validateMatrixPayload([
+      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
+    ], papers, columns)
+
+    expect(matrix.rows[1]).toEqual({
+      id: 'p2', title: 'Second paper', cells: { method: { value: UNKNOWN, evidence: '' } },
+    })
+    expect(matrix.filled).toBe(1)
+    expect(matrix.total).toBe(2)
+    expect(matrix.unknown).toBe(1)
+    expect(matrix.filled + matrix.unknown).toBe(matrix.total)
+  })
+})
+
+describe('matrix cache key', () => {
+  it('changes when an abstract changes', () => {
+    const changed = papers.map(paper => paper.id === 'p1' ? { ...paper, abstract: `${paper.abstract} Changed.` } : paper)
+    expect(matrixCacheKey(changed, columns)).not.toBe(matrixCacheKey(papers, columns))
+  })
+
+  it('changes when a column label changes', () => {
+    expect(matrixCacheKey(papers, [{ ...columns[0], label: 'Method' }]))
+      .not.toBe(matrixCacheKey(papers, columns))
+  })
+
+  it('changes when the validator version changes', () => {
+    expect(matrixCacheKey(papers, columns, '2')).not.toBe(matrixCacheKey(papers, columns))
+  })
+
+  it('stays stable when only paper status changes', () => {
+    const changed = papers.map(paper => ({ ...paper, status: 'excluded' as const }))
+    expect(matrixCacheKey(changed, columns)).toBe(matrixCacheKey(papers, columns))
+  })
+})

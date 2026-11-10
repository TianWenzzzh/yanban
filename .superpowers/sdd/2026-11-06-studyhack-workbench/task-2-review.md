# Task 2 review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: task-1-head (standalone source snapshot; no Git commits)
Head: task-2-head (standalone source snapshot; no Git commits)
Base manifest: task-1-head.sha256
Head manifest: task-2-head.sha256

The following diff was produced with `git diff --no-index` between the two standalone source snapshots. Snapshot scope excludes `.superpowers`, `node_modules`, `dist`, and `artifacts`.

## Diff stat

 .../task-2-head/functions/core/paper.ts"           | 32 ++++++++++++++++++++++
 .../task-2-head/tests/paper.test.ts"               | 24 ++++++++++++++++
 2 files changed, 56 insertions(+)

## Full diff

diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-head/functions/core/paper.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-head/functions/core/paper.ts"
new file mode 100644
index 0000000..356ddbc
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-head/functions/core/paper.ts"
@@ -0,0 +1,32 @@
+export type PaperSource = 'crossref' | 'openalex' | 'arxiv' | 'sample'
+export type PaperStatus = 'unread' | 'read' | 'favorite' | 'excluded'
+export type Paper = {
+  key: string; id: string; title: string; abstract: string; authors: string[]
+  year: number | null; doi: string | null; url: string; source: PaperSource
+  status: PaperStatus; exclusionReason: string
+}
+
+export function paperKey(paper: Pick<Paper, 'doi' | 'title'>): string {
+  const doi = (paper.doi ?? '').trim().toLowerCase()
+    .replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '').replace(/^doi:\s*/, '')
+  if (doi) return `doi:${doi}`
+  const title = paper.title.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '')
+  return title ? `title:${title}` : ''
+}
+
+function score(paper: Paper): number {
+  return Number(Boolean(paper.abstract)) * 10000 + paper.abstract.length
+    + Number(Boolean(paper.doi)) * 100 + paper.authors.length
+}
+
+export function mergePapers(papers: Paper[]): Paper[] {
+  const merged = new Map<string, Paper>()
+  for (const input of papers) {
+    const key = paperKey(input)
+    if (!key) continue
+    const candidate = { ...input, key, title: input.title.trim(), abstract: input.abstract.trim() }
+    const current = merged.get(key)
+    if (!current || score(candidate) > score(current)) merged.set(key, candidate)
+  }
+  return [...merged.values()]
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-head/tests/paper.test.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-head/tests/paper.test.ts"
new file mode 100644
index 0000000..b82fdd4
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-head/tests/paper.test.ts"
@@ -0,0 +1,24 @@
+import { describe, expect, it } from 'vitest'
+import { mergePapers, paperKey, type Paper } from '../functions/core/paper'
+
+const base: Paper = {
+  key: '', id: 'p1', title: 'ReAct: Synergizing Reasoning and Acting', abstract: '',
+  authors: [], year: 2022, doi: null, url: 'https://arxiv.org/abs/2210.03629',
+  source: 'arxiv', status: 'unread', exclusionReason: '',
+}
+
+describe('paper identity', () => {
+  it('normalizes DOI URLs', () => {
+    expect(paperKey({ ...base, doi: 'https://doi.org/10.1000/ABC' })).toBe('doi:10.1000/abc')
+  })
+  it('normalizes Unicode titles without DOI', () => {
+    expect(paperKey({ ...base, title: ' 研伴：课题，跟踪！ ' })).toBe('title:研伴课题跟踪')
+  })
+  it('does not create a key for an empty DOI and empty title', () => {
+    expect(paperKey({ ...base, doi: ' ', title: ' ' })).toBe('')
+  })
+  it('keeps the record with an abstract', () => {
+    const full = { ...base, abstract: 'We present ReAct.' }
+    expect(mergePapers([base, full])[0].abstract).toBe('We present ReAct.')
+  })
+})

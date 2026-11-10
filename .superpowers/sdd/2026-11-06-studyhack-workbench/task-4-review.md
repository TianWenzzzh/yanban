# Task 4 review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: task-3-head (standalone source snapshot; no Git commits)
Head: task-4-head (standalone source snapshot; no Git commits)
Base manifest: task-3-head.sha256
Head manifest: task-4-head.sha256

The following diff was produced with `git diff --no-index` between the two standalone source snapshots. Snapshot scope excludes `.superpowers`, `node_modules`, `dist`, and `artifacts`.

## Diff stat

 .../task-4-head/functions/core/diff.ts"            | 31 ++++++++++++++++
 .../task-4-head/functions/core/project.ts"         | 20 +++++++++++
 .../task-4-head/src/lib/store.ts"                  | 41 ++++++++++++++++++++++
 .../task-4-head/tests/diff.test.ts"                | 29 +++++++++++++++
 .../task-4-head/tests/project.test.ts"             | 40 +++++++++++++++++++++
 5 files changed, 161 insertions(+)

## Full diff

diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/functions/core/diff.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/functions/core/diff.ts"
new file mode 100644
index 0000000..b686320
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/functions/core/diff.ts"
@@ -0,0 +1,31 @@
+import { mergePapers, paperKey, type Paper, type PaperSource } from './paper'
+import type { Project } from './project'
+
+export function applyCheck(project: Project, found: Paper[], checkedAt: string, failedSources: PaperSource[]) {
+  const previouslySeen = new Set(project.seenKeys)
+  const previousPapers = new Map(project.papers.map(paper => [paperKey(paper), paper]))
+  const scannedKeys = found.map(paperKey).filter((key): key is string => Boolean(key))
+  const scanned = new Set(scannedKeys)
+  const papers = mergePapers([...project.papers, ...found]).map(paper => {
+    const previous = previousPapers.get(paper.key)
+    return previous
+      ? { ...paper, status: previous.status, exclusionReason: previous.exclusionReason }
+      : paper
+  })
+  const fresh = papers.filter(paper =>
+    scanned.has(paper.key) && !previouslySeen.has(paper.key) && paper.status !== 'excluded',
+  )
+
+  return {
+    project: {
+      ...project,
+      papers,
+      seenKeys: [...new Set([...project.seenKeys, ...scannedKeys])],
+      updatedAt: checkedAt,
+      lastCheckedAt: checkedAt,
+      lastCheckFailedSources: failedSources,
+    },
+    fresh,
+    newTotal: fresh.length,
+  }
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/functions/core/project.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/functions/core/project.ts"
new file mode 100644
index 0000000..2770aa7
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/functions/core/project.ts"
@@ -0,0 +1,20 @@
+import type { ComparisonColumn, ComparisonMatrix } from './matrix'
+import type { Paper, PaperSource } from './paper'
+
+export type Project = {
+  schemaVersion: 1; id: string; title: string; query: string; mode: 'sample' | 'live'
+  papers: Paper[]; seenKeys: string[]; columns: ComparisonColumn[]
+  matrixCache: Record<string, ComparisonMatrix>; createdAt: string; updatedAt: string
+  lastCheckedAt: string | null; lastCheckFailedSources: PaperSource[]
+}
+
+export const DEFAULT_COLUMNS: ComparisonColumn[] = [
+  { key: 'method', label: '方法' }, { key: 'dataset', label: '数据' },
+  { key: 'metric', label: '指标' }, { key: 'limitation', label: '局限' },
+]
+
+export function createProject(title: string, now = new Date().toISOString()): Project {
+  return { schemaVersion: 1, id: crypto.randomUUID(), title, query: title, mode: 'live',
+    papers: [], seenKeys: [], columns: DEFAULT_COLUMNS, matrixCache: {}, createdAt: now,
+    updatedAt: now, lastCheckedAt: null, lastCheckFailedSources: [] }
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/src/lib/store.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/src/lib/store.ts"
new file mode 100644
index 0000000..775cfa8
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/src/lib/store.ts"
@@ -0,0 +1,41 @@
+import type { Project } from '../../functions/core/project'
+
+export type StorageLike = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>
+export type SaveResult = { ok: true } | { ok: false; code: 'storage_unavailable' }
+
+const KEY = 'yanban.projects.v1'
+
+function isProject(value: unknown): value is Project {
+  if (!value || typeof value !== 'object') return false
+  const project = value as Partial<Project>
+  return project.schemaVersion === 1
+    && typeof project.id === 'string' && typeof project.title === 'string'
+    && typeof project.query === 'string' && (project.mode === 'sample' || project.mode === 'live')
+    && Array.isArray(project.papers) && Array.isArray(project.seenKeys)
+    && Array.isArray(project.columns) && project.matrixCache !== null && typeof project.matrixCache === 'object'
+    && typeof project.createdAt === 'string' && typeof project.updatedAt === 'string'
+    && (project.lastCheckedAt === null || typeof project.lastCheckedAt === 'string')
+    && Array.isArray(project.lastCheckFailedSources)
+}
+
+export function createProjectStore(storage: StorageLike) {
+  return {
+    loadProjects(): Project[] {
+      const raw = storage.getItem(KEY)
+      if (raw === null) return []
+      let parsed: unknown
+      try { parsed = JSON.parse(raw) } catch { throw new Error('corrupt_storage') }
+      if (!Array.isArray(parsed) || !parsed.every(isProject)) throw new Error('corrupt_storage')
+      return parsed
+    },
+    saveProjects(projects: Project[]): SaveResult {
+      try {
+        storage.setItem(KEY, JSON.stringify(projects))
+        return { ok: true }
+      } catch {
+        return { ok: false, code: 'storage_unavailable' }
+      }
+    },
+    clearProjects(): void { storage.removeItem(KEY) },
+  }
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/tests/diff.test.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/tests/diff.test.ts"
new file mode 100644
index 0000000..304d3fe
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/tests/diff.test.ts"
@@ -0,0 +1,29 @@
+import { describe, expect, it } from 'vitest'
+import { applyCheck } from '../functions/core/diff'
+import { createProject } from '../functions/core/project'
+import { paperKey, type Paper } from '../functions/core/paper'
+
+const paper = (id: string): Paper => ({
+  key: '', id, title: `Paper ${id}`, abstract: 'abstract', authors: [], year: 2026,
+  doi: null, url: `https://arxiv.org/abs/${id}`, source: 'arxiv', status: 'unread', exclusionReason: '',
+})
+
+describe('visit diff', () => {
+  it('marks every scanned key seen, including papers beyond the display limit', () => {
+    const project = createProject('topic')
+    const found = [paper('1'), paper('2'), paper('3')]
+    const first = applyCheck(project, found, '2026-11-06T00:00:00Z', [])
+    const second = applyCheck(first.project, found, '2026-11-07T00:00:00Z', [])
+    expect(first.newTotal).toBe(3)
+    expect(second.newTotal).toBe(0)
+    expect(second.project.lastCheckedAt).toBe('2026-11-07T00:00:00Z')
+  })
+
+  it('does not report an excluded paper again', () => {
+    const project = createProject('topic')
+    const excluded = { ...paper('1'), status: 'excluded' as const, exclusionReason: '不相关' }
+    const result = applyCheck(project, [excluded], '2026-11-06T00:00:00Z', [])
+    expect(result.fresh).toEqual([])
+    expect(result.project.papers[0].exclusionReason).toBe('不相关')
+  })
+})
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/tests/project.test.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/tests/project.test.ts"
new file mode 100644
index 0000000..ced7ef0
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-head/tests/project.test.ts"
@@ -0,0 +1,40 @@
+import { expect, it } from 'vitest'
+import { createProject } from '../functions/core/project'
+import { createProjectStore, type StorageLike } from '../src/lib/store'
+
+function memoryStorage(initial: Record<string, string> = {}) {
+  const values = new Map(Object.entries(initial))
+  return {
+    getItem: (key: string) => values.get(key) ?? null,
+    setItem: (key: string, value: string) => { values.set(key, value) },
+    removeItem: (key: string) => { values.delete(key) },
+    values,
+  } satisfies StorageLike & { values: Map<string, string> }
+}
+
+it('round-trips projects and never overwrites corrupt storage', () => {
+  const storage = memoryStorage()
+  const store = createProjectStore(storage)
+  const project = createProject('topic')
+  expect(store.saveProjects([project])).toEqual({ ok: true })
+  expect(store.loadProjects()).toEqual([project])
+
+  const corrupt = memoryStorage({ 'yanban.projects.v1': '{broken' })
+  expect(() => createProjectStore(corrupt).loadProjects()).toThrow('corrupt_storage')
+  expect(corrupt.getItem('yanban.projects.v1')).toBe('{broken')
+
+  const oldVersion = memoryStorage({
+    'yanban.projects.v1': JSON.stringify([{ ...project, schemaVersion: 0 }]),
+  })
+  expect(() => createProjectStore(oldVersion).loadProjects()).toThrow('corrupt_storage')
+  expect(oldVersion.getItem('yanban.projects.v1')).toContain('"schemaVersion":0')
+})
+
+it('fails closed when persistence is unavailable', () => {
+  const storage: StorageLike = {
+    getItem: () => null,
+    setItem: () => { throw new Error('quota') },
+    removeItem: () => undefined,
+  }
+  expect(createProjectStore(storage).saveProjects([])).toEqual({ ok: false, code: 'storage_unavailable' })
+})

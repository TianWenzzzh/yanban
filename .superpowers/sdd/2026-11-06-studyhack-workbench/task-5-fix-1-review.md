# Task 5 fix round 1 scoped review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: .superpowers\sdd\2026-11-06-studyhack-workbench\task-5-head
Head: .superpowers\sdd\2026-11-06-studyhack-workbench\task-5-fix-1-head
Head manifest: .superpowers\sdd\2026-11-06-studyhack-workbench\task-5-fix-1-head.sha256

Standalone no-Git snapshots; diff exit 1 means differences.

## Diff stat

```text
 .../scripts/fetch-sample.mjs"                      | 63 ++++++++++++-----
 .../src/demo/sample-matrix.json"                   |  7 +-
 .../tests/fetch-sample.test.ts"                    | 80 ++++++++++++++++++++++
 .../tests/sample.test.ts"                          | 15 ++++
 4 files changed, 142 insertions(+), 23 deletions(-)
```

## Full diff

```diff
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-head/scripts/fetch-sample.mjs" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/scripts/fetch-sample.mjs"
index 36aa576..471f0ff 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-head/scripts/fetch-sample.mjs"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/scripts/fetch-sample.mjs"
@@ -1,11 +1,12 @@
-import { writeFile, rename, rm } from 'node:fs/promises'
+import { copyFile, writeFile, rename, rm } from 'node:fs/promises'
+import { join } from 'node:path'
 import { fileURLToPath } from 'node:url'
 
 const IDS = ['2210.03629', '2303.11366', '2302.04761', '2304.03442']
 const FETCH_URL = 'https://export.arxiv.org/api/query?id_list=2210.03629,2303.11366,2302.04761,2304.03442&max_results=4'
 const demoDirectory = fileURLToPath(new URL('../src/demo/', import.meta.url))
 
 function decodeXml(value) {
   return value.replace(/&(?:#(\d+)|#x([\da-f]+)|amp|lt|gt|quot|apos);/gi, (entity, decimal, hex) => {
     if (decimal) return String.fromCodePoint(Number(decimal))
     if (hex) return String.fromCodePoint(Number.parseInt(hex, 16))
@@ -27,49 +28,75 @@ function parsePaper(entry) {
     title: tag(entry, 'title'),
     abstract: tag(entry, 'summary'),
     authors: [...entry.matchAll(/<author>\s*<name>([\s\S]*?)<\/name>\s*<\/author>/g)]
       .map(match => decodeXml(match[1]).trim()),
     year: Number(tag(entry, 'published').slice(0, 4)) || null,
     doi: tag(entry, 'doi') || null,
     url: arxivUrl,
   }
 }
 
+export async function replaceSnapshotPair(outputs, directory, fs = { copyFile, writeFile, rename, rm }) {
+  const files = outputs.map(([name]) => {
+    const path = join(directory, name)
+    return { path, temp: `${path}.${process.pid}.tmp`, backup: `${path}.${process.pid}.backup` }
+  })
+  try {
+    for (const [index, [, snapshot]] of outputs.entries()) {
+      await fs.writeFile(files[index].temp, `${JSON.stringify(snapshot, null, 2)}\n`, 'utf8')
+    }
+    for (const { path, backup } of files) await fs.copyFile(path, backup)
+  } catch (error) {
+    await Promise.all(files.flatMap(({ temp, backup }) => [temp, backup])
+      .map(path => fs.rm(path, { force: true })))
+    throw error
+  }
+
+  try {
+    for (const { temp, path } of files) await fs.rename(temp, path)
+  } catch (error) {
+    const rollback = await Promise.allSettled(files.map(({ backup, path }) => fs.copyFile(backup, path)))
+    const cleanup = files.flatMap(({ temp }, index) => [
+      fs.rm(temp, { force: true }),
+      ...(rollback[index].status === 'fulfilled' ? [fs.rm(files[index].backup, { force: true })] : []),
+    ])
+    const cleanupResults = await Promise.allSettled(cleanup)
+    const rollbackErrors = rollback.filter(result => result.status === 'rejected').map(result => result.reason)
+    const cleanupErrors = cleanupResults.filter(result => result.status === 'rejected').map(result => result.reason)
+    if (rollbackErrors.length) {
+      throw new AggregateError([error, ...rollbackErrors, ...cleanupErrors], 'snapshot_pair_rollback_failed')
+    }
+    if (cleanupErrors.length) throw new AggregateError([error, ...cleanupErrors], 'snapshot_pair_cleanup_failed')
+    throw error
+  }
+  await Promise.all(files.map(({ backup }) => fs.rm(backup, { force: true })))
+}
+
 async function main() {
   const response = await fetch(FETCH_URL, { signal: AbortSignal.timeout(20_000) })
   if (!response.ok) throw new Error(`arxiv_http_${response.status}`)
   const xml = await response.text()
   const entries = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)]
   const papers = entries.map(match => parsePaper(match[1]))
   const byId = new Map(papers.map(paper => [paper.id, paper]))
   if (papers.length !== IDS.length || byId.size !== IDS.length
     || papers.some(paper => !paper.title || !paper.abstract || !paper.url)) {
     throw new Error(`incomplete_arxiv_snapshot: ${papers.length} entries`)
   }
 
   const ordered = IDS.map(id => byId.get(id))
   const fetchedAt = new Date().toISOString()
   const outputs = [
     ['papers.json', { fetchedAt, papers: ordered.slice(0, 3) }],
     ['snapshot-after.json', { fetchedAt, papers: ordered }],
   ]
-  const temporary = []
-  try {
-    for (const [name, snapshot] of outputs) {
-      const path = `${demoDirectory}${name}`
-      const temp = `${path}.${process.pid}.tmp`
-      await writeFile(temp, `${JSON.stringify(snapshot, null, 2)}\n`, 'utf8')
-      temporary.push([temp, path])
-    }
-    for (const [temp, path] of temporary) await rename(temp, path)
-  } catch (error) {
-    await Promise.all(temporary.map(([temp]) => rm(temp, { force: true })))
-    throw error
-  }
+  await replaceSnapshotPair(outputs, demoDirectory)
   console.log(`Fetched ${papers.length} papers from ${FETCH_URL}`)
   console.log(`Fetched at ${fetchedAt}; wrote papers.json (3) and snapshot-after.json (4)`)
 }
 
-main().catch(error => {
-  console.error(`Sample fetch failed; existing snapshots were not replaced: ${error.message}`)
-  process.exitCode = 1
-})
+if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
+  main().catch(error => {
+    console.error(`Sample fetch failed: ${error.message}`)
+    process.exitCode = 1
+  })
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-head/src/demo/sample-matrix.json" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/src/demo/sample-matrix.json"
index 653b093..800e402 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-head/src/demo/sample-matrix.json"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/src/demo/sample-matrix.json"
@@ -4,21 +4,21 @@
       "id": "2210.03629",
       "method": {
         "answer": "交错生成推理轨迹与任务动作（ReAct）",
         "evidence": "we explore the use of LLMs to generate both reasoning traces and task-specific actions in an interleaved manner"
       },
       "dataset": {
         "answer": "HotpotQA 问答与 Fever 事实验证",
         "evidence": "on question answering (HotpotQA) and fact verification (Fever)"
       },
       "metric": {
-        "answer": "ALFWorld 和 WebShop 的绝对成功率分别为 34% 和 10%",
+        "answer": "相对模仿学习和强化学习基线，ALFWorld 和 WebShop 的绝对成功率提升分别为 34% 和 10%",
         "evidence": "On two interactive decision making benchmarks (ALFWorld and WebShop), ReAct outperforms imitation and reinforcement learning methods by an absolute success rate of 34% and 10% respectively"
       },
       "limitation": { "answer": "未知", "evidence": "" }
     },
     {
       "id": "2303.11366",
       "method": {
         "answer": "通过语言反馈强化语言智能体（Reflexion）",
         "evidence": "We propose Reflexion, a novel framework to reinforce language agents not by updating weights, but instead through linguistic feedback."
       },
@@ -31,22 +31,19 @@
         "evidence": "Reflexion achieves a 91% pass@1 accuracy on the HumanEval coding benchmark"
       },
       "limitation": { "answer": "未知", "evidence": "" }
     },
     {
       "id": "2302.04761",
       "method": {
         "answer": "以自监督方式学习 API 调用（Toolformer）",
         "evidence": "This is done in a self-supervised way, requiring nothing more than a handful of demonstrations for each API."
       },
-      "dataset": {
-        "answer": "计算器、问答、搜索、翻译和日历工具",
-        "evidence": "We incorporate a range of tools, including a calculator, a Q\\&A system, two different search engines, a translation system, and a calendar."
-      },
+      "dataset": { "answer": "未知", "evidence": "" },
       "metric": {
         "answer": "多种下游任务的 zero-shot 表现提升",
         "evidence": "Toolformer achieves substantially improved zero-shot performance across a variety of downstream tasks, often competitive with much larger models, without sacrificing its core language modeling abilities."
       },
       "limitation": { "answer": "未知", "evidence": "" }
     }
   ]
 }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tests/fetch-sample.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tests/fetch-sample.test.ts"
new file mode 100644
index 0000000..725189e
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tests/fetch-sample.test.ts"
@@ -0,0 +1,80 @@
+import { copyFile, mkdtemp, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises'
+import { tmpdir } from 'node:os'
+import { join } from 'node:path'
+import { describe, expect, it } from 'vitest'
+// @ts-expect-error The maintenance script is plain JavaScript.
+import { replaceSnapshotPair } from '../scripts/fetch-sample.mjs'
+
+describe('sample snapshot pair replacement', () => {
+  it('restores both originals and removes artifacts when the second replacement fails', async () => {
+    const directory = await mkdtemp(join(tmpdir(), 'studyhack-snapshots-'))
+    const papersPath = join(directory, 'papers.json')
+    const afterPath = join(directory, 'snapshot-after.json')
+    const originalPapers = Buffer.from('original papers\n')
+    const originalAfter = Buffer.from('original snapshot after\n')
+    try {
+      await writeFile(papersPath, originalPapers)
+      await writeFile(afterPath, originalAfter)
+      let replacements = 0
+      const fs = {
+        writeFile,
+        copyFile,
+        rm,
+        rename: async (from: string, to: string) => {
+          if (from.endsWith('.tmp') && ++replacements === 2) {
+            throw new Error('injected_second_replacement_failure')
+          }
+          await rename(from, to)
+        },
+      }
+      const outputs = [
+        ['papers.json', { papers: ['new papers'] }],
+        ['snapshot-after.json', { papers: ['new snapshot after'] }],
+      ]
+
+      await expect(replaceSnapshotPair(outputs, directory, fs))
+        .rejects.toThrow('injected_second_replacement_failure')
+      expect(await readFile(papersPath)).toEqual(originalPapers)
+      expect(await readFile(afterPath)).toEqual(originalAfter)
+      expect(await readdir(directory)).toEqual(['papers.json', 'snapshot-after.json'])
+    } finally {
+      await rm(directory, { recursive: true, force: true })
+    }
+  })
+
+  it('surfaces rollback failure instead of claiming the old pair was restored', async () => {
+    const directory = await mkdtemp(join(tmpdir(), 'studyhack-snapshots-'))
+    const papersPath = join(directory, 'papers.json')
+    const afterPath = join(directory, 'snapshot-after.json')
+    try {
+      await writeFile(papersPath, 'original papers\n')
+      await writeFile(afterPath, 'original snapshot after\n')
+      let replacements = 0
+      const fs = {
+        writeFile,
+        rm,
+        copyFile: async (from: string, to: string) => {
+          if (from.endsWith('.backup') && to === papersPath) {
+            throw new Error('injected_rollback_failure')
+          }
+          await copyFile(from, to)
+        },
+        rename: async (from: string, to: string) => {
+          if (from.endsWith('.tmp') && ++replacements === 2) {
+            throw new Error('injected_second_replacement_failure')
+          }
+          await rename(from, to)
+        },
+      }
+      const outputs = [
+        ['papers.json', { papers: ['new papers'] }],
+        ['snapshot-after.json', { papers: ['new snapshot after'] }],
+      ]
+
+      await expect(replaceSnapshotPair(outputs, directory, fs))
+        .rejects.toThrow('snapshot_pair_rollback_failed')
+    } finally {
+      await rm(directory, { recursive: true, force: true })
+    }
+  })
+})
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-head/tests/sample.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tests/sample.test.ts"
index 924ea61..35fc886 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-head/tests/sample.test.ts"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tests/sample.test.ts"
@@ -1,26 +1,41 @@
 import { describe, expect, it } from 'vitest'
 import { matrixCacheKey } from '../functions/core/matrix'
 import { loadSampleProject } from '../src/demo/loadSample'
+import payload from '../src/demo/sample-matrix.json'
 
 describe('sample project', () => {
   it('has real supported cells and passes the production validator', () => {
     const project = loadSampleProject()
     const matrix = Object.values(project.matrixCache)[0]
     expect(matrix.filled).toBeGreaterThanOrEqual(4)
     expect(matrix.filled + matrix.unknown).toBe(matrix.total)
     for (const row of matrix.rows) for (const cell of Object.values(row.cells)) {
       if (cell.value !== '未知') {
         const paper = project.papers.find(item => item.id === row.id)!
         expect(`${paper.title}\n${paper.abstract}`).toContain(cell.evidence)
       }
     }
   })
 
+  it('states ReAct success rates as improvements over baselines', () => {
+    const react = payload.items.find(item => item.id === '2210.03629')
+    expect(react?.metric.answer).toBe('相对模仿学习和强化学习基线，ALFWorld 和 WebShop 的绝对成功率提升分别为 34% 和 10%')
+  })
+
+  it('keeps Toolformer evaluation data unknown', () => {
+    const toolformer = payload.items.find(item => item.id === '2302.04761')
+    expect(toolformer?.dataset).toEqual({ answer: '未知', evidence: '' })
+
+    const matrix = Object.values(loadSampleProject().matrixCache)[0]
+    expect({ filled: matrix.filled, unknown: matrix.unknown, total: matrix.total })
+      .toEqual({ filled: 8, unknown: 4, total: 12 })
+  })
+
   it('uses the exact production cache key and marks the frozen sample', () => {
     const project = loadSampleProject()
     expect(project.mode).toBe('sample')
     expect(project.papers.map(paper => paper.id)).toEqual(['2210.03629', '2303.11366', '2302.04761'])
     expect(project.papers.every(paper => paper.source === 'sample' && paper.abstract.length > 0)).toBe(true)
     expect(Object.keys(project.matrixCache)).toEqual([matrixCacheKey(project.papers, project.columns)])
   })
 })
```

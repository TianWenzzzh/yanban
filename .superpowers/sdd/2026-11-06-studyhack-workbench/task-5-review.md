# Task 5 review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: task-4-head (standalone source snapshot; no Git commits)
Head: task-5-head (standalone source snapshot; no Git commits)
Base manifest: task-4-head.sha256
Head manifest: task-5-head.sha256

The following diff was produced with `git diff --no-index` between the two standalone source snapshots. Snapshot scope excludes `.superpowers`, `node_modules`, `dist`, and `artifacts`.

## Diff stat

 .../task-5-head/functions/core/export.ts"          | 69 ++++++++++++++++++
 .../task-5-head/scripts/fetch-sample.mjs"          | 75 +++++++++++++++++++
 .../task-5-head/src/demo/loadSample.ts"            | 33 +++++++++
 .../task-5-head/src/demo/papers.json"              | 56 +++++++++++++++
 .../task-5-head/src/demo/sample-matrix.json"       | 52 ++++++++++++++
 .../task-5-head/src/demo/snapshot-after.json"      | 72 +++++++++++++++++++
 .../task-5-head/tests/export.test.ts"              | 83 ++++++++++++++++++++++
 .../task-5-head/tests/sample.test.ts"              | 26 +++++++
 8 files changed, 466 insertions(+)

## Full diff

diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/functions/core/export.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/functions/core/export.ts"
new file mode 100644
index 0000000..dbd4ed2
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/functions/core/export.ts"
@@ -0,0 +1,69 @@
+import type { ComparisonColumn, ComparisonMatrix } from './matrix'
+import type { Paper, PaperStatus } from './paper'
+import type { Project } from './project'
+
+export type PaperFilter = 'all' | PaperStatus
+
+export function visiblePapers(project: Project, filter: PaperFilter): Paper[] {
+  return project.papers.filter(paper => filter === 'all' ? paper.status !== 'excluded' : paper.status === filter)
+}
+
+function csvCell(value: string): string {
+  const safe = /^[=+\-@]/.test(value) ? `'${value}` : value
+  return `"${safe.replaceAll('"', '""')}"`
+}
+
+function csvRow(values: string[]): string {
+  return values.map(csvCell).join(',')
+}
+
+export function papersToCsv(papers: Paper[]): string {
+  const rows = [['ID', '标题', '作者', '年份', 'DOI', '链接', '来源', '状态', '排除理由', '摘要']]
+  for (const paper of papers) {
+    rows.push([
+      paper.id, paper.title, paper.authors.join('; '), String(paper.year ?? ''), paper.doi ?? '',
+      paper.url, paper.source, paper.status, paper.exclusionReason, paper.abstract,
+    ])
+  }
+  return rows.map(csvRow).join('\n')
+}
+
+export function matrixToCsv(matrix: ComparisonMatrix, columns: ComparisonColumn[]): string {
+  const rows = [['论文', ...columns.map(column => column.label)]]
+  for (const row of matrix.rows) {
+    rows.push([row.title, ...columns.map(column => row.cells[column.key]?.value ?? '未知')])
+  }
+  return rows.map(csvRow).join('\n')
+}
+
+export function projectToMarkdown(project: Project, papers: Paper[]): string {
+  const lines = [
+    `# ${csvCell(project.title)}`,
+    '',
+    `- 模式：${csvCell(project.mode === 'sample' ? '冻结示例' : '真实课题')}`,
+    `- 查询：${csvCell(project.query)}`,
+  ]
+  if (project.mode === 'sample') lines.push(`- 快照获取时间：${csvCell(project.createdAt)}`)
+  for (const paper of papers) {
+    lines.push(
+      '',
+      `## ${csvCell(paper.title)}`,
+      '',
+      `- 作者：${csvCell(paper.authors.join(', '))}`,
+      `- 年份：${csvCell(String(paper.year ?? ''))}`,
+      `- DOI：${csvCell(paper.doi ?? '')}`,
+      `- 链接：${csvCell(paper.url)}`,
+      `- 状态：${csvCell(paper.status)}`,
+      `- 排除理由：${csvCell(paper.exclusionReason)}`,
+      `- 摘要：${csvCell(paper.abstract || '无摘要')}`,
+    )
+  }
+  const exportedIds = new Set(papers.map(paper => paper.id))
+  const omittedReasons = project.papers
+    .filter(paper => !exportedIds.has(paper.id) && paper.exclusionReason)
+    .map(paper => paper.exclusionReason)
+  if (omittedReasons.length) {
+    lines.push('', '## 未导出论文的排除理由', '', ...omittedReasons.map(reason => `- ${csvCell(reason)}`))
+  }
+  return lines.join('\n')
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/scripts/fetch-sample.mjs" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/scripts/fetch-sample.mjs"
new file mode 100644
index 0000000..36aa576
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/scripts/fetch-sample.mjs"
@@ -0,0 +1,75 @@
+import { writeFile, rename, rm } from 'node:fs/promises'
+import { fileURLToPath } from 'node:url'
+
+const IDS = ['2210.03629', '2303.11366', '2302.04761', '2304.03442']
+const FETCH_URL = 'https://export.arxiv.org/api/query?id_list=2210.03629,2303.11366,2302.04761,2304.03442&max_results=4'
+const demoDirectory = fileURLToPath(new URL('../src/demo/', import.meta.url))
+
+function decodeXml(value) {
+  return value.replace(/&(?:#(\d+)|#x([\da-f]+)|amp|lt|gt|quot|apos);/gi, (entity, decimal, hex) => {
+    if (decimal) return String.fromCodePoint(Number(decimal))
+    if (hex) return String.fromCodePoint(Number.parseInt(hex, 16))
+    return { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&apos;': "'" }[entity.toLowerCase()] ?? entity
+  })
+}
+
+function tag(entry, name) {
+  const match = entry.match(new RegExp(`<(?:[\\w]+:)?${name}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/(?:[\\w]+:)?${name}>`))
+  return match ? decodeXml(match[1]).trim() : ''
+}
+
+function parsePaper(entry) {
+  const arxivUrl = tag(entry, 'id').replace(/^http:/, 'https:')
+  const id = IDS.find(candidate => arxivUrl.includes(`/abs/${candidate}v`))
+  if (!id) throw new Error(`unexpected_arxiv_entry: ${arxivUrl}`)
+  return {
+    id,
+    title: tag(entry, 'title'),
+    abstract: tag(entry, 'summary'),
+    authors: [...entry.matchAll(/<author>\s*<name>([\s\S]*?)<\/name>\s*<\/author>/g)]
+      .map(match => decodeXml(match[1]).trim()),
+    year: Number(tag(entry, 'published').slice(0, 4)) || null,
+    doi: tag(entry, 'doi') || null,
+    url: arxivUrl,
+  }
+}
+
+async function main() {
+  const response = await fetch(FETCH_URL, { signal: AbortSignal.timeout(20_000) })
+  if (!response.ok) throw new Error(`arxiv_http_${response.status}`)
+  const xml = await response.text()
+  const entries = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)]
+  const papers = entries.map(match => parsePaper(match[1]))
+  const byId = new Map(papers.map(paper => [paper.id, paper]))
+  if (papers.length !== IDS.length || byId.size !== IDS.length
+    || papers.some(paper => !paper.title || !paper.abstract || !paper.url)) {
+    throw new Error(`incomplete_arxiv_snapshot: ${papers.length} entries`)
+  }
+
+  const ordered = IDS.map(id => byId.get(id))
+  const fetchedAt = new Date().toISOString()
+  const outputs = [
+    ['papers.json', { fetchedAt, papers: ordered.slice(0, 3) }],
+    ['snapshot-after.json', { fetchedAt, papers: ordered }],
+  ]
+  const temporary = []
+  try {
+    for (const [name, snapshot] of outputs) {
+      const path = `${demoDirectory}${name}`
+      const temp = `${path}.${process.pid}.tmp`
+      await writeFile(temp, `${JSON.stringify(snapshot, null, 2)}\n`, 'utf8')
+      temporary.push([temp, path])
+    }
+    for (const [temp, path] of temporary) await rename(temp, path)
+  } catch (error) {
+    await Promise.all(temporary.map(([temp]) => rm(temp, { force: true })))
+    throw error
+  }
+  console.log(`Fetched ${papers.length} papers from ${FETCH_URL}`)
+  console.log(`Fetched at ${fetchedAt}; wrote papers.json (3) and snapshot-after.json (4)`)
+}
+
+main().catch(error => {
+  console.error(`Sample fetch failed; existing snapshots were not replaced: ${error.message}`)
+  process.exitCode = 1
+})
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/loadSample.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/loadSample.ts"
new file mode 100644
index 0000000..8523ee0
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/loadSample.ts"
@@ -0,0 +1,33 @@
+import { matrixCacheKey, validateMatrixPayload } from '../../functions/core/matrix'
+import { paperKey, type Paper } from '../../functions/core/paper'
+import { DEFAULT_COLUMNS, type Project } from '../../functions/core/project'
+import snapshot from './papers.json'
+import payload from './sample-matrix.json'
+
+export function loadSampleProject(): Project {
+  const papers: Paper[] = snapshot.papers.map(paper => ({
+    ...paper,
+    key: paperKey(paper),
+    source: 'sample',
+    status: 'unread',
+    exclusionReason: '',
+  }))
+  const columns = DEFAULT_COLUMNS
+  const matrix = validateMatrixPayload(payload, papers, columns)
+  const cacheKey = matrixCacheKey(papers, columns)
+  return {
+    schemaVersion: 1,
+    id: 'sample-reasoning-and-tools',
+    title: '冻结示例：推理、反思与工具使用',
+    query: 'reasoning agents and tool use',
+    mode: 'sample',
+    papers,
+    seenKeys: papers.map(paper => paper.key),
+    columns,
+    matrixCache: { [cacheKey]: matrix },
+    createdAt: snapshot.fetchedAt,
+    updatedAt: snapshot.fetchedAt,
+    lastCheckedAt: null,
+    lastCheckFailedSources: [],
+  }
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/papers.json" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/papers.json"
new file mode 100644
index 0000000..ab5adc8
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/papers.json"
@@ -0,0 +1,56 @@
+{
+  "fetchedAt": "2026-11-06T10:06:15.749Z",
+  "papers": [
+    {
+      "id": "2210.03629",
+      "title": "ReAct: Synergizing Reasoning and Acting in Language Models",
+      "abstract": "While large language models (LLMs) have demonstrated impressive capabilities across tasks in language understanding and interactive decision making, their abilities for reasoning (e.g. chain-of-thought prompting) and acting (e.g. action plan generation) have primarily been studied as separate topics. In this paper, we explore the use of LLMs to generate both reasoning traces and task-specific actions in an interleaved manner, allowing for greater synergy between the two: reasoning traces help the model induce, track, and update action plans as well as handle exceptions, while actions allow it to interface with external sources, such as knowledge bases or environments, to gather additional information. We apply our approach, named ReAct, to a diverse set of language and decision making tasks and demonstrate its effectiveness over state-of-the-art baselines, as well as improved human interpretability and trustworthiness over methods without reasoning or acting components. Concretely, on question answering (HotpotQA) and fact verification (Fever), ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting with a simple Wikipedia API, and generates human-like task-solving trajectories that are more interpretable than baselines without reasoning traces. On two interactive decision making benchmarks (ALFWorld and WebShop), ReAct outperforms imitation and reinforcement learning methods by an absolute success rate of 34% and 10% respectively, while being prompted with only one or two in-context examples. Project site with code: https://react-lm.github.io",
+      "authors": [
+        "Shunyu Yao",
+        "Jeffrey Zhao",
+        "Dian Yu",
+        "Nan Du",
+        "Izhak Shafran",
+        "Karthik Narasimhan",
+        "Yuan Cao"
+      ],
+      "year": 2022,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2210.03629v3"
+    },
+    {
+      "id": "2303.11366",
+      "title": "Reflexion: Language Agents with Verbal Reinforcement Learning",
+      "abstract": "Large language models (LLMs) have been increasingly used to interact with external environments (e.g., games, compilers, APIs) as goal-driven agents. However, it remains challenging for these language agents to quickly and efficiently learn from trial-and-error as traditional reinforcement learning methods require extensive training samples and expensive model fine-tuning. We propose Reflexion, a novel framework to reinforce language agents not by updating weights, but instead through linguistic feedback. Concretely, Reflexion agents verbally reflect on task feedback signals, then maintain their own reflective text in an episodic memory buffer to induce better decision-making in subsequent trials. Reflexion is flexible enough to incorporate various types (scalar values or free-form language) and sources (external or internally simulated) of feedback signals, and obtains significant improvements over a baseline agent across diverse tasks (sequential decision-making, coding, language reasoning). For example, Reflexion achieves a 91% pass@1 accuracy on the HumanEval coding benchmark, surpassing the previous state-of-the-art GPT-4 that achieves 80%. We also conduct ablation and analysis studies using different feedback signals, feedback incorporation methods, and agent types, and provide insights into how they affect performance.",
+      "authors": [
+        "Noah Shinn",
+        "Federico Cassano",
+        "Edward Berman",
+        "Ashwin Gopinath",
+        "Karthik Narasimhan",
+        "Shunyu Yao"
+      ],
+      "year": 2023,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2303.11366v4"
+    },
+    {
+      "id": "2302.04761",
+      "title": "Toolformer: Language Models Can Teach Themselves to Use Tools",
+      "abstract": "Language models (LMs) exhibit remarkable abilities to solve new tasks from just a few examples or textual instructions, especially at scale. They also, paradoxically, struggle with basic functionality, such as arithmetic or factual lookup, where much simpler and smaller models excel. In this paper, we show that LMs can teach themselves to use external tools via simple APIs and achieve the best of both worlds. We introduce Toolformer, a model trained to decide which APIs to call, when to call them, what arguments to pass, and how to best incorporate the results into future token prediction. This is done in a self-supervised way, requiring nothing more than a handful of demonstrations for each API. We incorporate a range of tools, including a calculator, a Q\\&A system, two different search engines, a translation system, and a calendar. Toolformer achieves substantially improved zero-shot performance across a variety of downstream tasks, often competitive with much larger models, without sacrificing its core language modeling abilities.",
+      "authors": [
+        "Timo Schick",
+        "Jane Dwivedi-Yu",
+        "Roberto Dessì",
+        "Roberta Raileanu",
+        "Maria Lomeli",
+        "Luke Zettlemoyer",
+        "Nicola Cancedda",
+        "Thomas Scialom"
+      ],
+      "year": 2023,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2302.04761v1"
+    }
+  ]
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/sample-matrix.json" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/sample-matrix.json"
new file mode 100644
index 0000000..653b093
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/sample-matrix.json"
@@ -0,0 +1,52 @@
+{
+  "items": [
+    {
+      "id": "2210.03629",
+      "method": {
+        "answer": "交错生成推理轨迹与任务动作（ReAct）",
+        "evidence": "we explore the use of LLMs to generate both reasoning traces and task-specific actions in an interleaved manner"
+      },
+      "dataset": {
+        "answer": "HotpotQA 问答与 Fever 事实验证",
+        "evidence": "on question answering (HotpotQA) and fact verification (Fever)"
+      },
+      "metric": {
+        "answer": "ALFWorld 和 WebShop 的绝对成功率分别为 34% 和 10%",
+        "evidence": "On two interactive decision making benchmarks (ALFWorld and WebShop), ReAct outperforms imitation and reinforcement learning methods by an absolute success rate of 34% and 10% respectively"
+      },
+      "limitation": { "answer": "未知", "evidence": "" }
+    },
+    {
+      "id": "2303.11366",
+      "method": {
+        "answer": "通过语言反馈强化语言智能体（Reflexion）",
+        "evidence": "We propose Reflexion, a novel framework to reinforce language agents not by updating weights, but instead through linguistic feedback."
+      },
+      "dataset": {
+        "answer": "HumanEval 编程基准",
+        "evidence": "Reflexion achieves a 91% pass@1 accuracy on the HumanEval coding benchmark"
+      },
+      "metric": {
+        "answer": "HumanEval pass@1 准确率为 91%",
+        "evidence": "Reflexion achieves a 91% pass@1 accuracy on the HumanEval coding benchmark"
+      },
+      "limitation": { "answer": "未知", "evidence": "" }
+    },
+    {
+      "id": "2302.04761",
+      "method": {
+        "answer": "以自监督方式学习 API 调用（Toolformer）",
+        "evidence": "This is done in a self-supervised way, requiring nothing more than a handful of demonstrations for each API."
+      },
+      "dataset": {
+        "answer": "计算器、问答、搜索、翻译和日历工具",
+        "evidence": "We incorporate a range of tools, including a calculator, a Q\\&A system, two different search engines, a translation system, and a calendar."
+      },
+      "metric": {
+        "answer": "多种下游任务的 zero-shot 表现提升",
+        "evidence": "Toolformer achieves substantially improved zero-shot performance across a variety of downstream tasks, often competitive with much larger models, without sacrificing its core language modeling abilities."
+      },
+      "limitation": { "answer": "未知", "evidence": "" }
+    }
+  ]
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/snapshot-after.json" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/snapshot-after.json"
new file mode 100644
index 0000000..874c1f5
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/src/demo/snapshot-after.json"
@@ -0,0 +1,72 @@
+{
+  "fetchedAt": "2026-11-06T10:06:15.749Z",
+  "papers": [
+    {
+      "id": "2210.03629",
+      "title": "ReAct: Synergizing Reasoning and Acting in Language Models",
+      "abstract": "While large language models (LLMs) have demonstrated impressive capabilities across tasks in language understanding and interactive decision making, their abilities for reasoning (e.g. chain-of-thought prompting) and acting (e.g. action plan generation) have primarily been studied as separate topics. In this paper, we explore the use of LLMs to generate both reasoning traces and task-specific actions in an interleaved manner, allowing for greater synergy between the two: reasoning traces help the model induce, track, and update action plans as well as handle exceptions, while actions allow it to interface with external sources, such as knowledge bases or environments, to gather additional information. We apply our approach, named ReAct, to a diverse set of language and decision making tasks and demonstrate its effectiveness over state-of-the-art baselines, as well as improved human interpretability and trustworthiness over methods without reasoning or acting components. Concretely, on question answering (HotpotQA) and fact verification (Fever), ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting with a simple Wikipedia API, and generates human-like task-solving trajectories that are more interpretable than baselines without reasoning traces. On two interactive decision making benchmarks (ALFWorld and WebShop), ReAct outperforms imitation and reinforcement learning methods by an absolute success rate of 34% and 10% respectively, while being prompted with only one or two in-context examples. Project site with code: https://react-lm.github.io",
+      "authors": [
+        "Shunyu Yao",
+        "Jeffrey Zhao",
+        "Dian Yu",
+        "Nan Du",
+        "Izhak Shafran",
+        "Karthik Narasimhan",
+        "Yuan Cao"
+      ],
+      "year": 2022,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2210.03629v3"
+    },
+    {
+      "id": "2303.11366",
+      "title": "Reflexion: Language Agents with Verbal Reinforcement Learning",
+      "abstract": "Large language models (LLMs) have been increasingly used to interact with external environments (e.g., games, compilers, APIs) as goal-driven agents. However, it remains challenging for these language agents to quickly and efficiently learn from trial-and-error as traditional reinforcement learning methods require extensive training samples and expensive model fine-tuning. We propose Reflexion, a novel framework to reinforce language agents not by updating weights, but instead through linguistic feedback. Concretely, Reflexion agents verbally reflect on task feedback signals, then maintain their own reflective text in an episodic memory buffer to induce better decision-making in subsequent trials. Reflexion is flexible enough to incorporate various types (scalar values or free-form language) and sources (external or internally simulated) of feedback signals, and obtains significant improvements over a baseline agent across diverse tasks (sequential decision-making, coding, language reasoning). For example, Reflexion achieves a 91% pass@1 accuracy on the HumanEval coding benchmark, surpassing the previous state-of-the-art GPT-4 that achieves 80%. We also conduct ablation and analysis studies using different feedback signals, feedback incorporation methods, and agent types, and provide insights into how they affect performance.",
+      "authors": [
+        "Noah Shinn",
+        "Federico Cassano",
+        "Edward Berman",
+        "Ashwin Gopinath",
+        "Karthik Narasimhan",
+        "Shunyu Yao"
+      ],
+      "year": 2023,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2303.11366v4"
+    },
+    {
+      "id": "2302.04761",
+      "title": "Toolformer: Language Models Can Teach Themselves to Use Tools",
+      "abstract": "Language models (LMs) exhibit remarkable abilities to solve new tasks from just a few examples or textual instructions, especially at scale. They also, paradoxically, struggle with basic functionality, such as arithmetic or factual lookup, where much simpler and smaller models excel. In this paper, we show that LMs can teach themselves to use external tools via simple APIs and achieve the best of both worlds. We introduce Toolformer, a model trained to decide which APIs to call, when to call them, what arguments to pass, and how to best incorporate the results into future token prediction. This is done in a self-supervised way, requiring nothing more than a handful of demonstrations for each API. We incorporate a range of tools, including a calculator, a Q\\&A system, two different search engines, a translation system, and a calendar. Toolformer achieves substantially improved zero-shot performance across a variety of downstream tasks, often competitive with much larger models, without sacrificing its core language modeling abilities.",
+      "authors": [
+        "Timo Schick",
+        "Jane Dwivedi-Yu",
+        "Roberto Dessì",
+        "Roberta Raileanu",
+        "Maria Lomeli",
+        "Luke Zettlemoyer",
+        "Nicola Cancedda",
+        "Thomas Scialom"
+      ],
+      "year": 2023,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2302.04761v1"
+    },
+    {
+      "id": "2304.03442",
+      "title": "Generative Agents: Interactive Simulacra of Human Behavior",
+      "abstract": "Believable proxies of human behavior can empower interactive applications ranging from immersive environments to rehearsal spaces for interpersonal communication to prototyping tools. In this paper, we introduce generative agents--computational software agents that simulate believable human behavior. Generative agents wake up, cook breakfast, and head to work; artists paint, while authors write; they form opinions, notice each other, and initiate conversations; they remember and reflect on days past as they plan the next day. To enable generative agents, we describe an architecture that extends a large language model to store a complete record of the agent's experiences using natural language, synthesize those memories over time into higher-level reflections, and retrieve them dynamically to plan behavior. We instantiate generative agents to populate an interactive sandbox environment inspired by The Sims, where end users can interact with a small town of twenty five agents using natural language. In an evaluation, these generative agents produce believable individual and emergent social behaviors: for example, starting with only a single user-specified notion that one agent wants to throw a Valentine's Day party, the agents autonomously spread invitations to the party over the next two days, make new acquaintances, ask each other out on dates to the party, and coordinate to show up for the party together at the right time. We demonstrate through ablation that the components of our agent architecture--observation, planning, and reflection--each contribute critically to the believability of agent behavior. By fusing large language models with computational, interactive agents, this work introduces architectural and interaction patterns for enabling believable simulations of human behavior.",
+      "authors": [
+        "Joon Sung Park",
+        "Joseph C. O'Brien",
+        "Carrie J. Cai",
+        "Meredith Ringel Morris",
+        "Percy Liang",
+        "Michael S. Bernstein"
+      ],
+      "year": 2023,
+      "doi": null,
+      "url": "https://arxiv.org/abs/2304.03442v2"
+    }
+  ]
+}
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/tests/export.test.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/tests/export.test.ts"
new file mode 100644
index 0000000..3b6fa1a
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/tests/export.test.ts"
@@ -0,0 +1,83 @@
+import { describe, expect, it } from 'vitest'
+import type { ComparisonMatrix } from '../functions/core/matrix'
+import type { Paper, PaperStatus } from '../functions/core/paper'
+import { createProject } from '../functions/core/project'
+import { matrixToCsv, papersToCsv, projectToMarkdown, visiblePapers } from '../functions/core/export'
+
+function paper(id: string, status: PaperStatus, abstract = 'ReAct abstract'): Paper {
+  return {
+    key: `title:${id}`, id, title: `${id}论文`, abstract, authors: ['A. Author'], year: 2026,
+    doi: null, url: `https://arxiv.org/abs/${id}`, source: 'sample', status,
+    exclusionReason: status === 'excluded' ? '不相关' : '',
+  }
+}
+
+const read = paper('已读', 'read')
+const excluded = paper('排除', 'excluded')
+const noAbstract = paper('无摘要', 'unread', '')
+const project = { ...createProject('筛选课题'), papers: [read, excluded, noAbstract] }
+const columns = [{ key: 'method', label: '方法' }, { key: 'metric', label: '指标' }]
+const matrix: ComparisonMatrix = {
+  columns,
+  rows: [{
+    id: read.id, title: read.title,
+    cells: { method: { value: 'ReAct', evidence: 'ReAct abstract' }, metric: { value: '未知', evidence: '' } },
+  }],
+  filled: 1, total: 2, unknown: 1,
+}
+
+describe('visible papers and export consistency', () => {
+  it('hides excluded papers by default but keeps papers without abstracts', () => {
+    expect(visiblePapers(project, 'all').map(item => item.id)).toEqual([read.id, noAbstract.id])
+    expect(visiblePapers(project, 'excluded').map(item => item.id)).toEqual([excluded.id])
+    expect(visiblePapers(project, 'read').map(item => item.id)).toEqual([read.id])
+  })
+
+  it('exports the same filtered paper array as the UI', () => {
+    const visible = visiblePapers(project, 'all')
+    const csv = papersToCsv(visible)
+    const markdown = projectToMarkdown(project, visible)
+    expect(csv.split('\n')).toHaveLength(visible.length + 1)
+    expect(csv).toContain(read.title)
+    expect(csv).toContain(noAbstract.title)
+    expect(csv).not.toContain(excluded.title)
+    expect(markdown).toContain(read.title)
+    expect(markdown).toContain(noAbstract.title)
+    expect(markdown).not.toContain(excluded.title)
+    expect(markdown).toContain('不相关')
+  })
+
+  it('exports only the current matrix and supplied columns', () => {
+    const staleMatrix = { ...matrix, columns: [...columns, { key: 'old', label: '旧列' }] }
+    expect(matrixToCsv(staleMatrix, columns)).toBe(
+      '"论文","方法","指标"\n"已读论文","ReAct","未知"',
+    )
+  })
+})
+
+describe('safe cell escaping', () => {
+  it('quotes commas, quotes and newlines in CSV cells', () => {
+    const input = { ...read, title: 'A "quoted", title', abstract: 'first line\nsecond line' }
+    const csv = papersToCsv([input])
+    expect(csv).toContain('"A ""quoted"", title"')
+    expect(csv).toContain('"first line\nsecond line"')
+  })
+
+  it.each(['=1', '+1', '-1', '@SUM'])('neutralizes the spreadsheet formula prefix %s', payload => {
+    const injectedPaper = { ...read, title: payload }
+    const injectedMatrix = {
+      ...matrix,
+      rows: [{ ...matrix.rows[0], cells: { ...matrix.rows[0].cells, method: { value: payload, evidence: '' } } }],
+    }
+    expect(papersToCsv([injectedPaper])).toContain(`"'${payload}"`)
+    expect(matrixToCsv(injectedMatrix, columns)).toContain(`"'${payload}"`)
+    expect(projectToMarkdown(project, [injectedPaper])).toContain(`'${payload}`)
+  })
+
+  it('neutralizes a HYPERLINK formula and escapes its quotes', () => {
+    const visible = visiblePapers(project, 'all')
+    const csv = papersToCsv([{ ...visible[0], title: '=HYPERLINK("https://invalid.example")' }])
+    expect(csv).toContain("'=HYPERLINK")
+    expect(csv).toContain('""https://invalid.example""')
+  })
+})
diff --git "a/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/tests/sample.test.ts" "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/tests/sample.test.ts"
new file mode 100644
index 0000000..924ea61
--- /dev/null
+++ "b/D:/AIC\346\231\272\350\203\275\344\275\223\344\272\222\350\201\224/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-head/tests/sample.test.ts"
@@ -0,0 +1,26 @@
+import { describe, expect, it } from 'vitest'
+import { matrixCacheKey } from '../functions/core/matrix'
+import { loadSampleProject } from '../src/demo/loadSample'
+
+describe('sample project', () => {
+  it('has real supported cells and passes the production validator', () => {
+    const project = loadSampleProject()
+    const matrix = Object.values(project.matrixCache)[0]
+    expect(matrix.filled).toBeGreaterThanOrEqual(4)
+    expect(matrix.filled + matrix.unknown).toBe(matrix.total)
+    for (const row of matrix.rows) for (const cell of Object.values(row.cells)) {
+      if (cell.value !== '未知') {
+        const paper = project.papers.find(item => item.id === row.id)!
+        expect(`${paper.title}\n${paper.abstract}`).toContain(cell.evidence)
+      }
+    }
+  })
+
+  it('uses the exact production cache key and marks the frozen sample', () => {
+    const project = loadSampleProject()
+    expect(project.mode).toBe('sample')
+    expect(project.papers.map(paper => paper.id)).toEqual(['2210.03629', '2303.11366', '2302.04761'])
+    expect(project.papers.every(paper => paper.source === 'sample' && paper.abstract.length > 0)).toBe(true)
+    expect(Object.keys(project.matrixCache)).toEqual([matrixCacheKey(project.papers, project.columns)])
+  })
+})

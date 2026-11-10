# Task 5 brief — 真实示例快照与一致导出

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-4-head

## Global Constraints

- 项目根目录是 `D:/AIC智能体互联/code/yanban-studyhack/`，所有相对路径均从该目录解析。
- 旧仓 `D:/AIC智能体互联/code/yanban/` 只读；不得复制数据库、日志、内部笔记或凭据。
- 无证据、证据非连续原文、伪造数字/专名的矩阵格必须为 `未知`。
- 示例和真实结果必须有明确标识；测试不得调用真实模型。
- 论文状态与完整课题仅保存浏览器；数据库只保存每日配额槽。
- Function 不安装 npm 依赖，不接受任意上游 URL，不向浏览器返回 Secret 或原始上游错误。
- 真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时。
- 公开真实比较默认每日 60 次，数据库占用失败必须 fail closed。
- 首屏初始 JS 不超过 200 KiB gzip，首屏总传输不超过 350 KiB gzip。
- UI 完成必须包含真实构建产物的浏览器验收和代理目视截图。
- 不自动 `git commit`、`git push`、论坛发帖或公网发布；检查点只保存证据。
- 创建 Sites/Functions/数据库、设置 Secret、改变公开访问、云端发布均须逐步取得用户授权。
- 不开启 QCA/QODER_PAT，不安装 Deno；没有 Deno 时如实保留云端兼容性验证。

## Task 5: 真实示例快照与一致导出

**Files:**
- Create: `scripts/fetch-sample.mjs`, `src/demo/papers.json`, `src/demo/snapshot-after.json`, `src/demo/sample-matrix.json`
- Create: `src/demo/loadSample.ts`, `functions/core/export.ts`
- Test: `tests/sample.test.ts`, `tests/export.test.ts`

**Interfaces:**
- Produces: `loadSampleProject(): Project`、`visiblePapers()`、`papersToCsv()`、`matrixToCsv()`、`projectToMarkdown()`。

### Step 1: 冻结四篇真实 arXiv 论文

`scripts/fetch-sample.mjs` 使用固定 ID `2210.03629`（ReAct）、`2303.11366`（Reflexion）、`2302.04761`（Toolformer）、`2304.03442`（Generative Agents），请求 `https://export.arxiv.org/api/query?id_list=2210.03629,2303.11366,2302.04761,2304.03442&max_results=4`，解析 entry，保存实际获取日期、原始摘要、DOI/arXiv URL。前三篇写入 `papers.json`，第四篇与前三个合并写入 `snapshot-after.json`。脚本只在维护示例时手动执行，不在测试或页面加载时执行。

Run: `node scripts/fetch-sample.mjs`
Expected: 两个 JSON 都有真实标题、非空摘要和 arXiv URL；若 429/超时则保留旧文件并报失败，不写空文件。

### Step 2: 从摘要选择真实证据并写失败验收

`sample-matrix.json` 保存模型形状的 `{items:[...]}`，每个 answer/evidence 只能从冻结摘要中选取。至少四个非未知格，其余信息不足必须保留未知。`loadSampleProject.ts` 调用 `validateMatrixPayload`，并以 `matrixCacheKey(project.papers, project.columns)` 为键写入 `matrixCache`，不允许直接返回未校验宣传表。

`tests/sample.test.ts`：

```ts
import { describe, expect, it } from 'vitest'
import { loadSampleProject } from '../src/demo/loadSample'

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
})
```

### Step 3: 写筛选与导出一致性测试

构造已读、排除、无摘要三篇论文，断言 UI 所用的 `visiblePapers(project, filter)` 与 `projectToMarkdown`/`papersToCsv` 使用同一数组；`matrixToCsv` 只接收当前矩阵和同一组列。CSV 对引号、逗号、换行进行转义，并拒绝以 `= + - @` 开头的电子表格公式注入。核心断言为：

```ts
const visible = visiblePapers(project, 'all')
expect(papersToCsv(visible).split('\n')).toHaveLength(visible.length + 1)
expect(projectToMarkdown(project, visible)).toContain('不相关')
expect(papersToCsv([{ ...visible[0], title: '=HYPERLINK("https://invalid.example")' }])).toContain("'=HYPERLINK")
```

### Step 4: 实现并验证

`visiblePapers` 是唯一论文筛选入口；`papersToCsv`、`matrixToCsv` 和 `projectToMarkdown` 共用以下单元格转义：

```ts
function csvCell(value: string): string {
  const safe = /^[=+\-@]/.test(value) ? `'${value}` : value
  return `"${safe.replaceAll('"', '""')}"`
}
```

Run: `npm test -- tests/sample.test.ts tests/export.test.ts`
Expected: 示例至少 4 格有真实证据，导出一致性和公式注入负控 PASS。

## Execution boundaries

- The fixed arXiv maintenance fetch is authorized by the plan. It must run only when you explicitly run the script now; tests and page loads must not fetch. Do not call any model.
- Preserve actual titles, abstracts, DOI/arXiv URLs and fetch date. Clearly mark sample data as a frozen example, never live output. Every non-unknown answer/evidence pair must pass the production validator against the frozen title/abstract.
- Use TDD for `loadSampleProject` and export/filter behavior: write and run their tests before those TypeScript implementations and preserve RED/GREEN output. The maintenance fetch script and frozen data acquisition follow Step 1.
- Add exactly the requested script/data/source/test files plus evidence/report files. Do not alter earlier task files or add UI.
- `vite.config.ts` deliberately limits Vitest discovery to `tests/**/*.test.ts`; keep tests under that path.
- Do not dispatch subagents, initialize Git, commit, push, create cloud resources, install Deno, or modify the legacy repository.
- Write the full report to `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-report.md`, including actual fetch result/date, RED/GREEN commands and output, final tests/typecheck/build, files changed, self-review and concerns.

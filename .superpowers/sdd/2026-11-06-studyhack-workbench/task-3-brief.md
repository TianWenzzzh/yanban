# Task 3 brief — 严格矩阵证据校验器

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-2-head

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

## Task 3: 严格矩阵证据校验器

**Files:**
- Create: `functions/core/matrix.ts`
- Test: `tests/matrix.test.ts`

**Interfaces:**
- Consumes: `Paper` from `../functions/core/paper` / `./paper` as applicable.
- Produces: `UNKNOWN`、`ComparisonColumn`、`MatrixCell`、`ComparisonMatrix`、`validateCell(input, source)`、`validateMatrixPayload(raw, papers, columns)`、`matrixCacheKey(papers, columns)`。

### Step 1: 写必须拒绝的失败用例

```ts
import { describe, expect, it } from 'vitest'
import { UNKNOWN, validateCell } from '../functions/core/matrix'

const source = 'We use CLIP to embed URLs and reach 96.2% accuracy on 50000 pages.'

describe('evidence validator', () => {
  it.each([
    ['plain string', '用 CLIP 嵌入 URL'],
    ['missing evidence', { answer: '用 CLIP 嵌入 URL', evidence: '' }],
    ['invented evidence', { answer: '50000 个页面', evidence: 'not in source' }],
    ['invented number', { answer: '准确率 99%', evidence: 'reach 96.2% accuracy' }],
    ['invented term', { answer: '用 BERT 嵌入 URL', evidence: 'We use CLIP to embed URLs' }],
    ['empty statement', { answer: '原文未提供具体数值', evidence: 'reach 96.2% accuracy' }],
  ])('%s becomes unknown', (_name, input) => {
    expect(validateCell(input, source)).toEqual({ value: UNKNOWN, evidence: '' })
  })

  it('keeps a supported answer and verbatim evidence', () => {
    expect(validateCell({ answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }, source))
      .toEqual({ value: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' })
  })
})
```

### Step 2: 运行并确认失败

Run: `npm test -- tests/matrix.test.ts`
Expected: FAIL，模块不存在。

### Step 3: 实现严格校验与行对齐

```ts
import type { Paper } from './paper'

export const UNKNOWN = '未知'
export type ComparisonColumn = { key: string; label: string }
export type MatrixCell = { value: string; evidence: string }
export type ComparisonMatrix = {
  columns: ComparisonColumn[]
  rows: Array<{ id: string; title: string; cells: Record<string, MatrixCell> }>
  filled: number; total: number; unknown: number
}

export const MATRIX_VALIDATOR_VERSION = '1'
export function matrixCacheKey(
  papers: Paper[], columns: ComparisonColumn[], validator = MATRIX_VALIDATOR_VERSION,
): string {
  return JSON.stringify({
    validator,
    papers: papers.map(({ id, title, abstract }) => ({ id, title, abstract })),
    columns: columns.map(({ key, label }) => ({ key, label })),
  })
}

const NO_CONTENT = ['未提供', '没有提供', '未提及', '未说明', '未给出', '原文未', 'not provided', '未报告']
const norm = (text: string) => text.replace(/\s+/g, ' ').trim()

function unsupported(answer: string, source: string): boolean {
  const tokens = answer.match(/\d+(?:[.,]\d+)?|[A-Za-z][A-Za-z0-9+._-]{1,}/g) ?? []
  return tokens.some(token => !source.includes(token))
}

export function validateCell(input: unknown, source: string): MatrixCell {
  if (!input || typeof input !== 'object') return { value: UNKNOWN, evidence: '' }
  const value = input as Record<string, unknown>
  if (typeof value.answer !== 'string' || typeof value.evidence !== 'string') return { value: UNKNOWN, evidence: '' }
  const answer = value.answer.trim()
  const evidence = value.evidence.trim()
  if (!answer || answer === UNKNOWN || NO_CONTENT.some(text => answer.includes(text))) return { value: UNKNOWN, evidence: '' }
  if (answer.length > 160 || evidence.length > 220 || !evidence) return { value: UNKNOWN, evidence: '' }
  if (!norm(source).includes(norm(evidence)) || unsupported(answer, source)) return { value: UNKNOWN, evidence: '' }
  return { value: answer, evidence }
}

export function validateMatrixPayload(raw: unknown, papers: Paper[], columns: ComparisonColumn[]): ComparisonMatrix {
  const items = Array.isArray(raw) ? raw
    : raw && typeof raw === 'object' && Array.isArray((raw as { items?: unknown }).items)
      ? (raw as { items: unknown[] }).items : []
  const byId = new Map(items.filter(item => item && typeof item === 'object')
    .map(item => [String((item as { id?: unknown }).id ?? ''), item]))
  let filled = 0
  const rows = papers.map(paper => {
    const item = byId.get(paper.id) as Record<string, unknown> | undefined
    const cells: Record<string, MatrixCell> = {}
    for (const column of columns) {
      cells[column.key] = validateCell(item?.[column.key], `${paper.title}\n${paper.abstract}`)
      if (cells[column.key].value !== UNKNOWN) filled += 1
    }
    return { id: paper.id, title: paper.title, cells }
  })
  const total = papers.length * columns.length
  return { columns, rows, filled, total, unknown: total - filled }
}
```

### Step 4: 增加整表负控并验证

增加一项测试：模型漏掉第二篇时第二行全部未知，且 `filled + unknown === total`。再构造一个合法格，断言改变 evidence 的一个字符后该格变未知。缓存键测试分别修改摘要、列 label 和第三个 `validator` 参数，断言键改变；只修改论文 status 时键不变。

Run: `npm test -- tests/matrix.test.ts`
Expected: 全部 PASS；严格拒绝旧版允许的纯字符串答案。

## Execution boundaries

- Follow TDD literally: save and run the failing tests before creating the implementation; preserve RED and GREEN output.
- Add exactly the two requested source/test files plus evidence/report files. Do not alter earlier task files or add unrelated features.
- The cache key must include paper id/title/abstract, column key/label and validator version; status changes must not affect it.
- `vite.config.ts` deliberately limits Vitest discovery to `tests/**/*.test.ts`; keep tests under that path.
- Do not dispatch subagents, initialize Git, commit, push, access cloud resources, install Deno, call a real model, or modify the legacy repository.
- Write the full report to `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-report.md`, including RED/GREEN commands and output, final tests/typecheck/build, files changed, self-review and concerns.

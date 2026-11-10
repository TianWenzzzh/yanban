# Task 2 brief — 论文身份、去重与合并

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-1-head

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

## Task 2: 论文身份、去重与合并

**Files:**
- Create: `functions/core/paper.ts`
- Test: `tests/paper.test.ts`

**Interfaces:**
- Produces: `Paper`、`PaperSource`、`paperKey(paper): string`、`mergePapers(papers): Paper[]`。

### Step 1: 写 DOI、中文标题和摘要优先的失败测试

```ts
import { describe, expect, it } from 'vitest'
import { mergePapers, paperKey, type Paper } from '../functions/core/paper'

const base: Paper = {
  key: '', id: 'p1', title: 'ReAct: Synergizing Reasoning and Acting', abstract: '',
  authors: [], year: 2022, doi: null, url: 'https://arxiv.org/abs/2210.03629',
  source: 'arxiv', status: 'unread', exclusionReason: '',
}

describe('paper identity', () => {
  it('normalizes DOI URLs', () => {
    expect(paperKey({ ...base, doi: 'https://doi.org/10.1000/ABC' })).toBe('doi:10.1000/abc')
  })
  it('normalizes Unicode titles without DOI', () => {
    expect(paperKey({ ...base, title: ' 研伴：课题，跟踪！ ' })).toBe('title:研伴课题跟踪')
  })
  it('keeps the record with an abstract', () => {
    const full = { ...base, abstract: 'We present ReAct.' }
    expect(mergePapers([base, full])[0].abstract).toBe('We present ReAct.')
  })
})
```

### Step 2: 运行并确认失败

Run: `npm test -- tests/paper.test.ts`
Expected: FAIL，`functions/core/paper` 不存在。

### Step 3: 实现纯函数

```ts
export type PaperSource = 'crossref' | 'openalex' | 'arxiv' | 'sample'
export type PaperStatus = 'unread' | 'read' | 'favorite' | 'excluded'
export type Paper = {
  key: string; id: string; title: string; abstract: string; authors: string[]
  year: number | null; doi: string | null; url: string; source: PaperSource
  status: PaperStatus; exclusionReason: string
}

export function paperKey(paper: Pick<Paper, 'doi' | 'title'>): string {
  const doi = (paper.doi ?? '').trim().toLowerCase()
    .replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '').replace(/^doi:\s*/, '')
  if (doi) return `doi:${doi}`
  const title = paper.title.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '')
  return title ? `title:${title}` : ''
}

function score(paper: Paper): number {
  return Number(Boolean(paper.abstract)) * 10000 + paper.abstract.length
    + Number(Boolean(paper.doi)) * 100 + paper.authors.length
}

export function mergePapers(papers: Paper[]): Paper[] {
  const merged = new Map<string, Paper>()
  for (const input of papers) {
    const key = paperKey(input)
    if (!key) continue
    const candidate = { ...input, key, title: input.title.trim(), abstract: input.abstract.trim() }
    const current = merged.get(key)
    if (!current || score(candidate) > score(current)) merged.set(key, candidate)
  }
  return [...merged.values()]
}
```

### Step 4: 验证

Run: `npm test -- tests/paper.test.ts`
Expected: 3 tests PASS。增加空 DOI/空标题不得产生键的断言后再跑一次。

## Execution boundaries

- Follow TDD literally: save and run the failing test before creating the implementation; preserve RED and GREEN output.
- The task is exactly two new files plus evidence/report files. Do not alter Task 1 files or add unrelated functionality.
- `vite.config.ts` deliberately limits Vitest discovery to `tests/**/*.test.ts`; keep tests under that path.
- Do not dispatch subagents, initialize Git, commit, push, access cloud resources, install Deno, or modify the legacy repository.
- Write the full report to `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-report.md`, including RED/GREEN commands and output, final tests/typecheck/build, files changed, self-review and concerns.

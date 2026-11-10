# Task 4 brief — 版本化本地课题与回访差分

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-3-head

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

## Task 4: 版本化本地课题与回访差分

**Files:**
- Create: `functions/core/project.ts`, `functions/core/diff.ts`, `src/lib/store.ts`
- Test: `tests/project.test.ts`, `tests/diff.test.ts`

**Interfaces:**
- Produces: `Project`、`createProject()`、`applyCheck()`、`createProjectStore(storage)`。
- `applyCheck(project, found, checkedAt, failedSources)` 返回 `{ project, fresh, newTotal }`。
- `createProjectStore(storage)` 返回 `{ loadProjects(), saveProjects(projects), clearProjects() }`，UI 只通过该实例读写课题。

### Step 1: 写刷新恢复、失败不污染和全量已见的失败测试

`tests/diff.test.ts`:

```ts
import { describe, expect, it } from 'vitest'
import { applyCheck } from '../functions/core/diff'
import { createProject } from '../functions/core/project'
import { paperKey, type Paper } from '../functions/core/paper'

const paper = (id: string): Paper => ({
  key: '', id, title: `Paper ${id}`, abstract: 'abstract', authors: [], year: 2026,
  doi: null, url: `https://arxiv.org/abs/${id}`, source: 'arxiv', status: 'unread', exclusionReason: '',
})

describe('visit diff', () => {
  it('marks every scanned key seen, including papers beyond the display limit', () => {
    const project = createProject('topic')
    const found = [paper('1'), paper('2'), paper('3')]
    const first = applyCheck(project, found, '2026-11-06T00:00:00Z', [])
    const second = applyCheck(first.project, found, '2026-11-07T00:00:00Z', [])
    expect(first.newTotal).toBe(3)
    expect(second.newTotal).toBe(0)
    expect(second.project.lastCheckedAt).toBe('2026-11-07T00:00:00Z')
  })

  it('does not report an excluded paper again', () => {
    const project = createProject('topic')
    const excluded = { ...paper('1'), status: 'excluded' as const, exclusionReason: '不相关' }
    const result = applyCheck(project, [excluded], '2026-11-06T00:00:00Z', [])
    expect(result.fresh).toEqual([])
    expect(result.project.papers[0].exclusionReason).toBe('不相关')
  })
})
```

`tests/project.test.ts` 注入内存 `StorageLike`，覆盖保存/读取、损坏 JSON 不覆盖原值、写入抛错：

```ts
import { expect, it } from 'vitest'
import { createProject } from '../functions/core/project'
import { createProjectStore, type StorageLike } from '../src/lib/store'

function memoryStorage(initial: Record<string, string> = {}) {
  const values = new Map(Object.entries(initial))
  return {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => { values.set(key, value) },
    removeItem: (key: string) => { values.delete(key) },
    values,
  } satisfies StorageLike & { values: Map<string, string> }
}

it('round-trips projects and never overwrites corrupt storage', () => {
  const storage = memoryStorage()
  const store = createProjectStore(storage)
  const project = createProject('topic')
  expect(store.saveProjects([project])).toEqual({ ok: true })
  expect(store.loadProjects()).toEqual([project])

  const corrupt = memoryStorage({ 'yanban.projects.v1': '{broken' })
  expect(() => createProjectStore(corrupt).loadProjects()).toThrow('corrupt_storage')
  expect(corrupt.getItem('yanban.projects.v1')).toBe('{broken')

  const oldVersion = memoryStorage({
    'yanban.projects.v1': JSON.stringify([{ ...project, schemaVersion: 0 }]),
  })
  expect(() => createProjectStore(oldVersion).loadProjects()).toThrow('corrupt_storage')
  expect(oldVersion.getItem('yanban.projects.v1')).toContain('"schemaVersion":0')
})

it('fails closed when persistence is unavailable', () => {
  const storage: StorageLike = {
    getItem: () => null,
    setItem: () => { throw new Error('quota') },
    removeItem: () => undefined,
  }
  expect(createProjectStore(storage).saveProjects([])).toEqual({ ok: false, code: 'storage_unavailable' })
})
```

### Step 2: 运行并确认失败

Run: `npm test -- tests/project.test.ts tests/diff.test.ts`
Expected: FAIL，模块不存在。

### Step 3: 实现 Project、差分和存储适配器

`functions/core/project.ts`:

```ts
import type { ComparisonColumn, ComparisonMatrix } from './matrix'
import type { Paper, PaperSource } from './paper'

export type Project = {
  schemaVersion: 1; id: string; title: string; query: string; mode: 'sample' | 'live'
  papers: Paper[]; seenKeys: string[]; columns: ComparisonColumn[]
  matrixCache: Record<string, ComparisonMatrix>; createdAt: string; updatedAt: string
  lastCheckedAt: string | null; lastCheckFailedSources: PaperSource[]
}

export const DEFAULT_COLUMNS: ComparisonColumn[] = [
  { key: 'method', label: '方法' }, { key: 'dataset', label: '数据' },
  { key: 'metric', label: '指标' }, { key: 'limitation', label: '局限' },
]

export function createProject(title: string, now = new Date().toISOString()): Project {
  return { schemaVersion: 1, id: crypto.randomUUID(), title, query: title, mode: 'live',
    papers: [], seenKeys: [], columns: DEFAULT_COLUMNS, matrixCache: {}, createdAt: now,
    updatedAt: now, lastCheckedAt: null, lastCheckFailedSources: [] }
}
```

`applyCheck` 使用 `mergePapers([...project.papers, ...found])` 合并，但必须以旧记录的状态和排除理由覆盖同键新记录；将全部有效键写入 `seenKeys`，`fresh` 只包含以前未见且未排除的论文。`lastCheckFailedSources` 原样保存，空数组才表示完整成功。

`src/lib/store.ts` 定义：

```ts
export type StorageLike = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>
export type SaveResult = { ok: true } | { ok: false; code: 'storage_unavailable' }

const KEY = 'yanban.projects.v1'

function isProject(value: unknown): value is Project {
  if (!value || typeof value !== 'object') return false
  const project = value as Partial<Project>
  return project.schemaVersion === 1
    && typeof project.id === 'string' && typeof project.title === 'string'
    && typeof project.query === 'string' && (project.mode === 'sample' || project.mode === 'live')
    && Array.isArray(project.papers) && Array.isArray(project.seenKeys)
    && Array.isArray(project.columns) && project.matrixCache !== null && typeof project.matrixCache === 'object'
    && typeof project.createdAt === 'string' && typeof project.updatedAt === 'string'
    && (project.lastCheckedAt === null || typeof project.lastCheckedAt === 'string')
    && Array.isArray(project.lastCheckFailedSources)
}

export function createProjectStore(storage: StorageLike) {
  return {
    loadProjects(): Project[] {
      const raw = storage.getItem(KEY)
      if (raw === null) return []
      let parsed: unknown
      try { parsed = JSON.parse(raw) } catch { throw new Error('corrupt_storage') }
      if (!Array.isArray(parsed) || !parsed.every(isProject)) throw new Error('corrupt_storage')
      return parsed
    },
    saveProjects(projects: Project[]): SaveResult {
      try {
        storage.setItem(KEY, JSON.stringify(projects))
        return { ok: true }
      } catch {
        return { ok: false, code: 'storage_unavailable' }
      }
    },
    clearProjects(): void { storage.removeItem(KEY) },
  }
}
```

`loadProjects()` 读取 `yanban.projects.v1`，验证结构和 `schemaVersion === 1`；损坏时抛出 `corrupt_storage`，UI 必须提供备份/重置，不得自动写空数组。`saveProjects()` 返回 `SaveResult`，写入异常不得冒充保存成功；`clearProjects()` 只由用户显式重置触发。

### Step 4: 验证差分与存储

Run: `npm test -- tests/project.test.ts tests/diff.test.ts`
Expected: 全部 PASS，重复检查不重复报新，排除理由保留。

## Execution boundaries

- Follow TDD literally: save and run failing tests before creating implementations; preserve RED and GREEN output.
- Add exactly the three requested source files and two requested test files plus evidence/report files. Do not alter earlier task files or add unrelated UI/features.
- Reuse `mergePapers` and `paperKey` from Task 2 and matrix types from Task 3. Keep all listed interfaces and return shapes exact.
- `vite.config.ts` deliberately limits Vitest discovery to `tests/**/*.test.ts`; keep tests under that path.
- Do not dispatch subagents, initialize Git, commit, push, access cloud resources, install Deno, call real models, or modify the legacy repository.
- Write the full report to `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-4-report.md`, including RED/GREEN commands and output, final tests/typecheck/build, files changed, self-review and concerns.

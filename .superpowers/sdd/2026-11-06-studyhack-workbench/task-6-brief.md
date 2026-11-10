# Task 6 brief — 固定文献源与 search Function

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-5-fix-1-head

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

## Task 6: 固定文献源与 search Function

**Files:**
- Create: `functions/providers/search.ts`, `functions/providers/parsers.ts`
- Create: `functions/handler.ts`, `functions/config.ts`, `functions/index.ts`
- Create: `dev/server.mjs`
- Modify: `package.json`，加入 `"dev:function":"node dev/server.mjs"`
- Test: `tests/search.test.ts`, `tests/handler-search.test.ts`

**Interfaces:**
- Produces: `searchAll(query, deps): Promise<SearchResult>`、`createHandler(deps)`、`HandlerDeps`、`CompareInput`、`QuotaStatus`。
- `SearchResult = { papers: Paper[]; failedSources: PaperSource[] }`。
- `createHandler(deps: Partial<HandlerDeps> = {})` 返回 `(request: Request) => Promise<Response>`；未提供的路由依赖只在对应路由被请求时返回 `service_not_configured`。

### Step 1: 用受控响应写解析和部分失败测试

测试提供 Crossref JSON、OpenAlex inverted abstract、arXiv Atom 三份小夹具，验证标题、摘要、DOI、年份和 URL。模拟 arXiv 429、Crossref 超时、OpenAlex 200，必须返回 OpenAlex 论文且 `failedSources` 精确包含另外两个来源。

### Step 2: 实现固定适配器

只访问：

```text
https://api.crossref.org/works
https://api.openalex.org/works
https://export.arxiv.org/api/query
```

`query` trim 后限 1–120 字符，每源最多 12 条，合并后最多 12 条。每源使用 `AbortController` 8 秒中止，整体 12 秒上限；`Promise.allSettled` 汇总并调用 `mergePapers`。OpenAlex 按 inverted index 重建摘要；Crossref 去除 JATS 标签并解码实体；arXiv 只解析受信 Atom entry，解析失败归入该源失败而非返回空成功。所有响应字段限长。测试用 fake timers/受控 fetch 验证整体超时，不等待真实 12 秒。

### Step 3: 写路由、health 与缺省依赖负控

`createHandler(deps)` 支持 `/functions/v1/app/search` 和部署物理函数名后缀；未知深路径 404、POST search 405、空 query 400。`GET search` 不调用模型或数据库。在 `functions/handler.ts` 固定以下共享契约：

```ts
export type CompareInput = {
  requestId: string
  papers: Array<Pick<Paper, 'id' | 'title' | 'abstract'>>
  columns: ComparisonColumn[]
}
export type QuotaStatus = 'claimed' | 'exhausted' | 'unavailable'
export type HandlerDeps = {
  search(query: string): Promise<SearchResult>
  compare(input: CompareInput): Promise<unknown>
  quota: { claim(day: string, limit: number): Promise<QuotaStatus> }
  now(): Date
}
export type Handler = (request: Request) => Promise<Response>
export type CreateHandler = (deps?: Partial<HandlerDeps>) => Handler
```

`functions/config.ts` 导出 `APP_VERSION = '0.1.0'`。`GET /health` 不访问文献源、模型或数据库，精确返回：

```ts
{
  ok: true,
  version: APP_VERSION,
  search: deps.search ? 'configured' : 'not_configured',
  compare: deps.compare && deps.quota ? 'configured' : 'not_configured',
}
```

测试断言 `createHandler()` 的 health 为 200、未注入 search 的 `GET /search` 为 503 `service_not_configured`，并验证 health 不调用任何 fake provider。`APP_VERSION` 与 `src/config.ts` 由单元测试约束一致。

### Step 4: 实现 Deno 薄入口并验证

`functions/index.ts` 只组合当前已有的 search 依赖和 `Deno.serve`，本地类型检查排除该文件。Node 测试直接调用 `createHandler`；search 路由只读取 `deps.search`，compare 在下一阶段接入。

`dev/server.mjs` 在 `127.0.0.1:8000` 将 Node Request/Response 适配到同一个 `createHandler`，只注入 search，不注入模型或本地无限配额。`npm run dev:function` 仅用于本地手动开发；它通过测试不证明 Deno 兼容，也不得进入发布包。

Run: `npm test -- tests/search.test.ts tests/handler-search.test.ts && npm run typecheck`
Expected: 路由、超时、429、部分失败全部 PASS；不发起真实外网请求。

## Earlier-task interfaces to consume

- `functions/core/paper.ts` exports `Paper`, `PaperSource`, `PaperStatus`, `paperKey(paper)`, and `mergePapers(papers): Paper[]`. Provider output must use the existing `Paper` shape and canonical keys; do not redefine it.
- `functions/core/matrix.ts` exports `ComparisonColumn`; use it for `CompareInput`.
- `src/config.ts` exports `APP_VERSION = '0.1.0'`; the server-side value must be tested for equality without importing browser application code into Deno.
- `tsconfig.json` currently drives local strict TypeScript checking. Make the smallest necessary exclusion for the Deno-only `functions/index.ts`; do not exclude handler/provider/core code from typecheck.
- `vite.config.ts` deliberately limits Vitest discovery to `tests/**/*.test.ts`; keep tests under that path.

## Execution boundaries

- Follow TDD: write the specified parser/search/handler tests first, run them against missing implementations to capture expected RED, then implement minimally and capture GREEN. Preserve actual commands, exit codes and output in the report.
- Tests must use controlled fake fetch/timers only. Never call the real Crossref/OpenAlex/arXiv endpoints, a model, a database or a cloud service.
- Add only the requested source/dev/test files and evidence/report files. Do not add UI or unrelated dependencies, and do not alter earlier-task core algorithms.
- `functions/index.ts` is a thin Deno composition root only; do not install Deno or claim Deno/cloud compatibility from Node tests.
- Do not dispatch subagents, initialize Git, commit, push, create cloud resources, modify public access, or publish anything.
- Write the full report to `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-6-report.md`, including RED/GREEN evidence, focused and full tests, typecheck, production build, files changed, self-review and concerns.

# Task 8 brief — 文献库与真实检索界面

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-7-fix-1-head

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

## Task 8: 文献库与真实检索界面

**Files:**
- Create: `src/lib/api.ts`, `src/components/TopicSearch.tsx`, `src/components/PaperLibrary.tsx`
- Create: `e2e/harness.mjs`
- Modify: `src/App.tsx`, `src/globals.css`
- Test: `e2e/library.mjs`

**Interfaces:**
- Consumes: `GET /search`、`Project`、`Paper`、`visiblePapers`.
- Produces: 检索、选择、状态/理由、排除恢复和本地保存的一条交互路径。

### Step 1: 写浏览器失败场景

`e2e/harness.mjs` 导出 `withHarness(run)`，负责启动真实 `vite preview`、本机 Edge、记录 PID，并在 finally 中只清理自己启动的进程。每个场景文件导出 `run(browser)`；直接执行场景时调用 `withHarness`，被总入口导入时不重复启动服务或浏览器。

library 场景拦截 `**/functions/v1/app/search` 返回两篇夹具。断言：输入课题、点击检索、看到论文、选择“排除”并填“不相关”、在主列表消失、切换到“已排除”可恢复。测试先因当前静态首页找不到控件而失败。

### Step 2: 实现 API 客户端与状态更新

`api.ts` 只接受同源 JSON，检查 401/403、重定向、content-type 和业务错误码，不渲染原始服务端消息。所有 fetch 支持 AbortSignal；新检索使旧请求失效，旧响应不得覆盖新课题。

`App.tsx` 用一个 `useReducer` 管理当前 Project；每次有效状态变化调用 `createProjectStore(window.localStorage)` 创建的实例保存，保存失败显示非阻断警告并提供导出。只有成功检索才替换当前论文列表和最近成功查询；空结果可作为成功结果保存，失败/超时不得覆盖最近一次成功论文，并明确标注当前展示的是缓存结果。

### Step 3: 实现语义化组件

论文使用 `<article>`，选择框有可访问名称；状态使用原生 button/select，排除理由输入有 `<label>`；主按钮不用 div 模拟。加载时禁用重复检索，空结果显示“没有找到论文，可缩短检索式或打开示例课题”。

### Step 4: 浏览器验证

Run: `npm run build && node e2e/library.mjs`
Expected: 真实构建产物中黄金路径 PASS，刷新后排除理由仍在，无未解释 console error。

## Interfaces already available

- `functions/core/project.ts`: `createProject(query: string): Project`, `Project`, `DEFAULT_COLUMNS`.
- `functions/core/paper.ts`: `Paper`, `PaperStatus`, `paperKey`, `mergePapers`.
- `functions/core/export.ts`: `visiblePapers(project, filter)` and stable exports; UI filtering and export must consume the same filtered array.
- `src/lib/store.ts`: `createProjectStore(window.localStorage)` returns one store instance; App must use a single instance for load/save, not recreate it on every state transition.
- `functions/providers/search.ts` type `SearchResult = { papers: Paper[]; failedSources: PaperSource[] }` is the search API success payload; no browser code may call providers directly.
- Task 7 compare types exist but no compare/GLM UI may be added in this task.

## Required browser behavior and UI contract

- A single semantic search form contains a labeled query input and native submit button. Query is trimmed; empty input is not submitted.
- Search goes only to relative same-origin `/functions/v1/app/search?q=...` and always passes the request `AbortSignal`.
- While loading, the search button is disabled and the state region says the request is running. A second click cannot start a second search.
- Each result is one `<article>` with a paper link/title and a native status `<select>` whose accessible name includes that paper's title.
- Selecting `excluded` reveals a labeled exclusion-reason `<input>`/textarea for that paper; entering text and saving persists `{ status: 'excluded', exclusionReason: '不相关' }`.
- The default “全部（不含已排除）” path hides excluded papers while `excluded` filter lists them with a native restore button. Restore sets `unread` and clears the reason.
- Filter selection does not refetch or overwrite Project. Paper state changes persist under the same Project.
- After reload from localStorage, excluded status and exact reason remain visible.
- An empty successful search preserves the empty result and displays exactly the required sentence: `没有找到论文，可缩短检索式或打开示例课题`.
- A failed/timed-out search must not replace previously successful papers. Display a clear cached-result marker and stable error region; never show raw upstream body.
- Use a `role="status"` region for loading/success receipts and `role="alert"` for failures. Color is not the only state signal.

## API client rules

- Use `fetch` with `redirect: 'manual'`; reject/normalize redirects rather than following an arbitrary URL.
- Require HTTP 2xx plus JSON `content-type` before parsing.
- Map 401/403 and stable Function codes (`invalid_input`, `upstream_timeout`, `service_not_configured`, `internal_error`) to narrow client errors; do not expose `Response.text()`.
- Timeout uses `AbortSignal.timeout(12_000)` matching the provider budget, plus caller-supplied signal for stale-request cancellation.
- Distinguish caller abort/stale response from upstream timeout; stale responses return a non-rendering sentinel and cannot dispatch success.
- No model or compare request may be made from this page.

## State/persistence rules

- Use one reducer and one Project in this task; multiple-project UI is Task 10.
- On mount, use `createProjectStore(window.localStorage)` instance. If a valid Project exists, restore it; otherwise create a live Project. Do not silently clear corrupt storage or accept schemaVersion mismatch.
- Persist only after valid state changes, including query, papers, statuses and reasons. Storage failure must be nonblocking, visible, and offer the current Project as a downloadable Markdown export; do not fake success.
- Success payload papers are accepted through existing Paper identity validation and `mergePapers` (the provider already merges), then assigned stable paper keys; do not invent a second Paper type.
- Search success and empty success both update “last successful papers”; failure/timeout does not mutate papers or last successful query.
- Current sample/live mode marker must remain visible; this task creates the live search path, while the frozen sample can later be opened by Task 10.

## Browser harness rules

- `npm run build` first; the e2e must serve the real `dist`, never source/Vite dev or a hand-written HTML copy.
- Use installed `playwright-core` plus本机 Edge executable path. Do not install a browser.
- `withHarness` must spawn preview with a free 127.0.0.1 port, record only its PID, and kill only that process in finally. Browser/context closes in finally. Never kill by image name or a user-owned PID.
- The scenario routes the search mock before navigation; any request to an unmocked external endpoint must fail the scenario. No real Crossref/OpenAlex/arXiv/GLM/network is allowed.
- Test uses role/label/accessible-name locators rather than CSS implementation details.
- Golden scenario must explicitly assert: two papers visible, exclude one with `不相关`, disappears from default list, appears under excluded, restore works, reload persists reason, status/alert regions update, and console has no unexplained errors.
- Also capture desktop `1440x1000` and mobile `390x844` PNGs after the golden path. Record viewport and screenshot absolute paths. Controller and reviewer must visually inspect them; code/build success is not visual evidence.
- At mobile width assert `document.documentElement.scrollWidth <= window.innerWidth`.

## TDD and verification sequence

1. Create `e2e/harness.mjs` and `e2e/library.mjs` before UI. Run `npm run build && node e2e/library.mjs` to capture expected RED: current static page lacks controls. Preserve exact output and exit code.
2. Implement API/reducer/components minimally until the scenario is GREEN. Do not weaken assertions or use forced DOM injection.
3. Run `npm run build && node e2e/library.mjs`; capture PASS, screenshots, console counts.
4. Run `npm test` to ensure all 165 prior unit tests remain green.
5. Run `npm run typecheck` and `npm run build`; capture exit codes and actual first-screen JS/asset gzip/SHA measurements.
6. Verify desktop and mobile screenshots by reading image bytes as images, checking Chinese glyphs, title/button visibility, exclusion control, no overflow/clipping. Report what was personally seen.

## Hard execution boundaries

- Do not dispatch subagents, initialize Git, commit, push, access cloud, install dependencies/Deno, call models or real literature sources.
- Do not alter Task 1–7 core algorithms or Function endpoints except adding frontend consumers listed in Files.
- Do not add compare matrix UI, project switcher, quota UI, or cloud features; those belong later.
- If the local Edge/browser path fails, diagnose and report actual error; do not switch to a hand-built HTML preview or claim visual acceptance.
- Write the full report to `.superpowers/sdd/2026-11-06-studyhack-workbench/task-8-report.md`, including RED/GREEN, screenshots and exact visual observations, all commands/exit codes, changed files, state-machine self-review, resource budget, and limitations.

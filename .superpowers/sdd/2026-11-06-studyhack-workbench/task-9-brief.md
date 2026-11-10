# Task 9 brief — 比较矩阵、证据抽屉与导出界面

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-8-fix-1-head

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

## Task 9: 比较矩阵、证据抽屉与导出界面

**Files:**
- Create: `src/components/ComparisonMatrix.tsx`, `src/components/EvidenceDrawer.tsx`, `src/components/ExportMenu.tsx`
- Modify: `src/App.tsx`, `src/globals.css`
- Test: `e2e/matrix.mjs`

**Interfaces:**
- Consumes: `POST /compare`、`ComparisonMatrix`、`matrixCacheKey`、`matrixToCsv/projectToMarkdown`.

### Step 1: 写示例和真实比较浏览器失败测试

示例路径不发出 compare 请求；真实路径 mock 一格合法、一格伪造数字。断言合法格可点击打开证据，伪造格显示未知；抽屉 Escape 关闭且焦点返回原单元格；CSV 内容与当前矩阵一致。另测无摘要论文不能进入比较、连续两次请求只有后一个 requestId 能更新界面、命中缓存时零 compare 请求。

### Step 2: 实现矩阵与证据抽屉

表格使用 `<table><th scope>`，非未知格用 `<button>` 展示，未知格说明“摘要中未找到可核验依据”。抽屉使用 `<dialog>` 或正确的 `role="dialog" aria-modal="true"`，包含论文标题、摘要和 `<mark>` 证据，不高亮任何未匹配文本。

### Step 3: 实现请求与导出状态

比较只允许选择 2–4 篇有摘要论文，无摘要论文保留在文献库并显示“缺少摘要，不能比较”。首次真实比较前明示“所选标题、摘要和列将发往文献 Function 与模型提供方；排除理由和完整课题不会发送”。

每次点击生成新的 `crypto.randomUUID()` requestId 并取消上一请求，只有当前 requestId 的响应可以更新 Project；失败保留选择和已填列，不自动重试。请求前计算 `matrixCacheKey(selectedPapers, columns)`，命中则直接展示缓存且零模型调用；成功校验后写入同一键。自定义列最多两个，达到上限后隐藏添加入口。比较进行中禁用按钮并显示进度文本；导出 Blob 下载后 revoke Object URL。

### Step 4: 浏览器验证

Run: `npm run build && node e2e/matrix.mjs`
Expected: 示例零模型请求，真实负控为未知，键盘与导出全部 PASS。

## Existing contracts

- `src/App.tsx` already owns one reducer, one Project, one store instance, search/stale handling, exclusion editing, visible filters and Markdown export fallback. Extend it rather than creating a second state system.
- `src/lib/api.ts` currently owns only search. Do not add a new client file unless the plan’s Files list is amended by a justified review; the smallest compliant path is to keep compare request logic in App or the specified components.
- `functions/core/matrix.ts`: `UNKNOWN`, `ComparisonColumn`, `ComparisonMatrix`, `matrixCacheKey(papers, columns)`, `validateMatrixPayload(raw, papers, columns)`.
- `functions/core/export.ts`: `visiblePapers`, `papersToCsv`, `matrixToCsv(matrix, columns)`, `projectToMarkdown(project, papers)`.
- `src/demo/loadSample.ts`: `loadSampleProject()` returns a frozen sample Project with a production-validated matrix already stored under the exact `matrixCacheKey`.
- Task 7 compare success shape is `{ requestId, matrix }`; route errors are stable JSON codes only.

## Required product behavior

1. Selection UI appears for papers currently visible in the library. Only papers with nonempty abstract may be selected; a no-abstract paper remains listed and shows exactly `缺少摘要，不能比较`.
2. Enable compare only for 2–4 selected papers. The maximum is enforced without hiding already selected papers.
3. Default columns are the existing four. Allow at most two custom columns; when two exist, hide the add control. Column key/label must be nonempty and ≤40 characters, with unique keys.
4. For `mode === 'sample'`, never call `/compare`. Display the sample matrix from `project.matrixCache[matrixCacheKey(project.papers, project.columns)]` and mark it as a frozen example.
5. For a live project, before the first successful compare in the page session show an explicit privacy notice with the exact required wording:
   `所选标题、摘要和列将发往文献 Function 与模型提供方；排除理由和完整课题不会发送。`
   The notice must have a clear confirm and cancel path. Cancel performs zero compare requests.
6. On confirm/click compare:
   - generate a fresh `crypto.randomUUID()` requestId;
   - abort the previous in-flight compare;
   - compute cache key from the exact selected papers and current columns;
   - if cache exists, render it with zero network calls;
   - otherwise POST relative `/functions/v1/app/compare` with only `{requestId,papers,columns}` where papers contain only `id,title,abstract` and abstract is already contract-limited;
   - use a 45-second client timeout matching server budget and caller cancellation.
7. Only the current requestId may update state. A stale response cannot write matrix, clear loading, or change selection. Failure keeps selection/columns and displays a stable alert without raw upstream text. No automatic retry.
8. Success payload must be validated by `validateMatrixPayload` before display. Only after validation may it be stored under the same cache key. A fabricated number/name cell must render `未知`.
9. Matrix table:
   - `<table>` with row/column headers and correct `scope`;
   - non-unknown cells are native buttons with accessible names including paper title and column label;
   - unknown cells are not fake buttons and say exactly `摘要中未找到可核验依据`;
   - evidence drawer shows paper title, full abstract and one `<mark>` only when the exact evidence is found; do not highlight unmatched text.
10. Drawer uses native `<dialog>` preferred. Opening moves focus into dialog; Escape closes and restores focus to the originating cell.
11. Export menu offers CSV for current filtered papers, CSV for current matrix and current columns, and Markdown for project. Each download creates a Blob URL and revokes it after the click. Export must consume the same visible array and current matrix/columns shown in UI.
12. Loading disables compare and shows progress text. Completion/failure receipts use `role="status"`/`role="alert"` respectively.
13. Matrix and drawer must remain usable at mobile width without horizontal page overflow; the table may have its own horizontal scroll container.

## Browser e2e requirements

- Use existing `e2e/harness.mjs`; do not start real dev function. Build first and serve real `dist`.
- Intercept only same-origin search and compare routes. Any external host must be blocked and fail.
- Scenarios:
  1. seed a frozen sample Project in localStorage, open it, select sample papers, assert zero compare calls and legal evidence drawer;
  2. live search mock returns one abstract-bearing paper and one empty-abstract paper; empty-abstract selection is disabled and exact wording appears;
  3. live two-paper compare returns one legal cell and one fabricated-number cell; privacy notice first, cancel zero requests, confirm one request; legal cell opens drawer, fabricated cell unknown; Escape focus restoration;
  4. two rapid compare submissions: first delayed, second immediate; only second requestId commits;
  5. repeat same selection/columns: second display uses cache with zero new compare request;
  6. export CSV and verify exact current matrix values, including unknown and quote/formula escaping; download event receives expected Blob and Object URL is revoked;
  7. mobile screenshots and overflow assertion.
- Capture desktop/matrix/evidence drawer/export/mobile screenshots in a new ASCII evidence directory under `artifacts/` for this fix round.
- Zero unexplained console/page errors.
- Use role/label/accessible-name locators. No reliance on CSS class names.

## TDD and verification sequence

1. Write `e2e/matrix.mjs` before Task 9 UI. Run `npm run build && node e2e/matrix.mjs` against current build and capture expected RED for missing matrix controls.
2. Implement minimally until GREEN. Do not weaken scenarios or inject fake DOM state.
3. Run final `npm run build && node e2e/matrix.mjs`.
4. Run `npm test`; all 167 prior tests must remain green.
5. Run `npm run typecheck` and `npm run build`.
6. Recalculate real dist raw/gzip/SHA and first-screen budget.
7. Controller/reviewer must personally view screenshots.

## Hard execution boundaries

- Do not dispatch subagents, initialize Git, commit, push, access cloud, install Deno/dependencies, call real GLM or literature sources, or create Secrets.
- Do not implement Task 10 project switching/frozen-sample button or Task 11 broad exception polish; sample e2e may seed localStorage without adding a user-facing project switcher.
- Do not alter Task 1–8 core algorithms. App may extend state/actions/components; functions/tests remain compatible.
- If a required file cannot be implemented within the Files list, stop and report the conflict rather than silently adding a new production module.
- Write the full report to `.superpowers/sdd/2026-11-06-studyhack-workbench/task-9-report.md`, including RED/GREEN, all browser scenario readings, screenshot paths and exact visual observations, commands/exit codes, changed files, security/cache/stale-state self-review, resource budget, and limitations.

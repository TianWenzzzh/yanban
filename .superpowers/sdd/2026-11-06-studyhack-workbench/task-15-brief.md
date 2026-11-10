# Task 15 简报：完整浏览器回归与 Design Workbench

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 15，行 1085–1111）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`
- Base snapshot：`task-14-head`（Task 14 关闭时创建；**派发前确认清单 `task-14-head.sha256` 存在**，从项目根 `sha256sum -c` 全 OK 才许编辑）。本 brief 为预起草，BASE 名以 Task 14 实际快照为准（预期 78 文件 = 72 + 6）。
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`；**非 Git 仓库**：禁止任何 git 命令（控制器评审包用 `git diff --no-index` 纯文件比较除外）。
- 你是实施子代理：**禁止派生任何子代理（含评审）**。

## Global Constraints（计划原文，逐条绑定）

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

## 计划 Task 15 原文

### Task 15: 完整浏览器回归与 Design Workbench

**Files:**
- Modify: `e2e/run-all.mjs`
- Create: `e2e/capture.mjs`
- Create: `.研伴.qoder.site`（仅由 Sites Design Workbench 工具生成）
- Modify: `docs/VALIDATION.md`

**Interfaces:**
- Produces: 一条完整浏览器回归命令和冻结截图集。

- [ ] **Step 1: 强化真实构建产物的请求与证据断言**
在 Task 13 已创建的 `run-all.mjs` 中加入网络计数、导出解析、console 收集和证据落盘；`capture.mjs` 导出 `capture(browser)` 并由同一 harness 调用，不另起无人管理的服务。刷新不得重复发出检索/比较请求，示例不得调用模型，失败路径不得产生隐藏重试。

- [ ] **Step 2: 跑完整主路径和负控**
Run: `npm run build && npm run test:e2e`
Expected: library、matrix、follow-up、states、accessibility 全部 PASS；实际请求数证明刷新零重放、示例零模型调用，导出可解析，console 无未解释错误。

- [ ] **Step 3: 初始化 Design Workbench**
本地 dev server 可运行后调用 Sites `open_design_workbench`，`projectPath` 指向 `code/yanban-studyhack`，注册首页以及已实现的 appearance/radius/spacing/typography/motion。不要手写 `.qoder.site`；浏览器 QA 使用独立临时页面并在结束后关闭。

- [ ] **Step 4: 截图和目视验收**
捕获 1440×900、390×844 的首屏、文献库、矩阵、证据、追新、429、移动抽屉。逐张 Read 检查文本截断、对比度、溢出、焦点和空白。完成后调用 `update_design_workbench(status:'completed')`；有失败则状态必须为 failed。

## 现读接口（Task 13/8–11 产物，实施前已核）

- `e2e/harness.mjs`：`withHarness(run, {outputDir})` 起一个 OS 保留端口 `vite preview`（真实 dist，`--strictPort`）+ 一个 headless 本地 Edge（`chromium.launch({headless:true, executablePath})`，**非 channel:'msedge'**），`run(browser, {baseUrl, port, evidenceDir, preview})`，finally 关浏览器 + 按 PID 杀 preview。导出 `writeEvidence(fileName, value, outputDir)`、`assert(condition, message)`、`isDirectRun(metaUrl)`。`browser` 是 playwright-core Chromium Browser。
- `e2e/run-all.mjs`（现 89 行）：`SUITES=[library,matrix,follow-up,states,accessibility]`；在**一次** `withHarness` 内逐 suite `mod.run(browser, {...harness, evidenceDir: join(harness.evidenceDir, suite.name)})`；读各 suite `browser-evidence.json` 的 `scenarios.length`/`failures.length` 计 passed/total；写 `run-all-summary.json`（overallRc/totalPassed/totalScenarios/suites）；`process.exitCode=overallRc`（任一 FAIL→1）。**自执行 main()，不可被 import 复用其 main**。
- 各 suite 的 `browser-evidence.json` 顶层键 `baseUrl/generatedAt/scenarios/failures`；**每个 scenario** 含 `name/status/searchCalls/compareCalls/compareBodies/requestFailures/consoleMessages/declaredResourceErrors/matrix/drawerMarks/cached/screenshots`（现读 matrix suite scenario0 实证：compareCalls=0、consoleMessages=[]、declaredResourceErrors=[]）。即网络计数/console 收集已在 scenario 层存在；Task 15 要在**编排层聚合断言** + 导出解析 + 冻结截图集。
- 导出函数现读 `functions/core/export.ts`：`papersToCsv`(:20)、`matrixToCsv`(:31)、`projectToMarkdown`(:39)；matrix suite 已落 `export-matrix.csv`/`export-papers.csv`/`export-project.md`。
- `docs/VALIDATION.md`（Task 14 产物，116 行）：第 3 节浏览器四面表 + 第 1 节验证骨架；Task 15 填本轮真实回归读数/冻结截图集引用（不重抄过期数字）。

## 控制器裁决（派发前已定 / 派发时须确认）

**R15-1（执行模型，派发时现读子代理工具面裁定）**：Step 3/4 用 Sites MCP（`open_design_workbench`/`update_design_workbench`）+ 浏览器 QA + **控制器亲自逐张 Read 截图**（Global Constraint「代理目视截图」+ 本项目 UI 验收惯例）。
- 若子代理有 Sites MCP + 浏览器工具且能落截图 ⇒ 子代理做 Step 1/2 代码（TDD）+ 截图采集，**控制器仍亲自 Read 每张冻结截图**并做 Design Workbench 状态裁定。
- 若子代理无 Sites MCP ⇒ **控制器亲自**做 Step 3（open_design_workbench）+ Step 4 目视 + update_design_workbench；子代理只做 Step 1/2 的 `run-all.mjs`/`capture.mjs` 代码与负控自证。此分支派发时裁定，不硬编。
- 为何：Design Workbench 与目视验收是宿主级/控制器级动作。若判错代价：截图未经控制器亲眼看 ⇒ 违反 UI 硬验收，复核可发现。

**R15-2（capture 接口）**：计划写 `capture(browser)`；实际需 harness 上下文（baseUrl/evidenceDir）。裁定签名 **`capture(browser, harness)`**，镜像各 suite 的 `run(browser, harness)`，由 `run-all.mjs` 在**同一** `withHarness` 内调用（绝不另起服务/浏览器）。capture 用 `browser.newContext({viewport})`/`newPage()` 采 **1440×900 与 390×844** 两视口 × 七面（首屏/文献库/矩阵/证据/追新/429/移动抽屉），落 `evidenceDir/capture/<viewport>-<face>.png` + 一份 `capture-manifest.json`（每图 path/viewport/face/触发方式）。**〔控制器裁定 R15-7，2026-11-07，覆盖原深链假设〕** 现读证实本研究版**无深链路由**：`src/main.tsx` 仅把单个 `<App/>` 渲染进 `#root`（无 router）；`src/App.tsx`（1047 行）是 `useReducer` 单页工作台；`src` 内唯一 `URLSearchParams` 在 `lib/api.ts:129`（检索 API 的 `?q=`，非页面路由）。原 brief「`?page=<route>` readQuery」是从旧研伴项目误带的假设，**作废**。七面（首屏/文献库/矩阵/证据/追新/429/移动抽屉）是**同一页 `/` 的区块与对话框**，须按五个既有 suite 已验证的**交互方式**采集：加载 `/` 截首屏 → 定位/滚动到文献库、矩阵、追新各区块截图 → 点击矩阵单元格打开证据抽屉（`evidence/open`）截图 → 429 面用 suite 既有配额负控 route fixture 触发 → 390px 视口打开移动抽屉截图。不靠不存在的深链。采集后关闭自己开的临时 page/context。

**R15-3（编排层断言 + 负控，必须接进 overallRc，不能只收集只打印）**：`run-all.mjs` 聚合各 scenario 证据后**断言**：
1. 刷新零重放：reload 前后 search/compare 请求计数不增（现读 states/follow-up suite 的 reload 场景计数）；
2. 示例零模型：sample 场景 `compareCalls===0`；
3. 导出可解析：`export-matrix.csv`/`export-papers.csv`/`export-project.md` 真解析（CSV 行列数、md 非空且含课题标题），不是仅存在；
4. console 无未解释错误：聚合 `consoleMessages`/`declaredResourceErrors`/`requestFailures`，未声明的错误→FAIL；
5. 失败路径无隐藏重试：失败场景 requestFailures 计数与声明一致，无额外重放。
- 任一断言失败 ⇒ 该 suite/编排 FAIL ⇒ overallRc=1。**负控自证**：把缺陷植回被测进程真读到的那份状态（如让某 sample 场景 compareCalls>0、或制造一次 reload 重放、或污染导出）⇒ 对应断言必须 FAILED；还原 ⇒ PASS。植入落在 run-all 真读的 evidence/ dist，非树外副本。负控自证日志落 artifacts。
- 为何：记忆「接线的两种死法：只活在 selftest 里，或只进 stdout 不进判定式」。若判错代价：断言装饰化、假绿，复核 grep 接线可发现。

**R15-4（Design Workbench，控制器级）**：本地 dev server 可运行后，控制器调 `mcp__plugin_sites_qoder_sites__open_design_workbench`，`projectPath=D:/AIC智能体互联/code/yanban-studyhack`（站点目录，**非工作区父目录**），新站点供 name=研伴 + design version:1，注册首页 + 已实现 appearance/radius/spacing/typography/motion。**绝不手写 `.研伴.qoder.site`**（工具生成）。浏览器 QA 用独立临时页面，结束后 `close_page` 并核结果。`update_design_workbench(status:'completed')` **仅在关闭本任务临时页之后**；任一失败 ⇒ status='failed'。两工具均不发布（发布属 Task 16 授权）。

**R15-5（目视验收，控制器亲自）**：控制器逐张 Read 冻结截图（两视口×七面），查文本截断/对比度/溢出/焦点/空白。遵 `rendered-artifact-visual-verification`：文本层→像素→眼睛；**390px 横向溢出判据注意仪器下限**（本机 headless Edge 最小窗口 ~500px，<500px 的 png_right_edge 读数不可信）⇒ 移动溢出改用 DOM `scrollWidth>clientWidth` 探针在真实 390 视口量，或明记「未测」；正对照须在同一仪器开火且与被测物可区分。每轮判读行写清证明了什么/没证明什么。

**R15-6（docs/VALIDATION.md 修改）**：填第 3 节浏览器四面本轮真实读数 + 引冻结截图集（`artifacts/<本轮 UTC>-e2e/capture/`）与 `run-all-summary.json`；新增/更新一条完整浏览器回归命令口径（`npm run build && npm run test:e2e`）。不重抄过期数字，APP_VERSION 现读。

## 文件白名单（超出即违规）

- 修改：`e2e/run-all.mjs`、`docs/VALIDATION.md`
- 新建：`e2e/capture.mjs`、`.研伴.qoder.site`（**仅 Sites 工具生成，绝不手写**）
- 只读：`e2e/harness.mjs`、五个 suite（`library/matrix/follow-up/states/accessibility.mjs`，消费其 run 导出与证据，不改）、`functions/core/export.ts`、`src/App.tsx`、`docs/superpowers/**`、`.superpowers/sdd/**`
- 证据落盘：`artifacts/<本轮 UTC>-e2e/**`（运行产物，非源集，不入快照）
- 禁止：改产品代码（src/functions）、改五个 suite、装依赖、云操作/发布、git、手写 .qoder.site、另起无人管理的服务/浏览器。
- 若 TDD 需新增 tests/ 文件超出白名单 ⇒ 停下报控制器裁定（优先用 e2e 运行 + 负控自证作为验证，与 Task 13 run-all 一致）。

## 验证与报告契约

1. `npm run build && npm run test:e2e` 真实退出码 0；五 suite 全 PASS；run-all-summary 真实计数（非 0/0）；编排层五断言接进 overallRc；负控自证日志（植入→FAILED→还原→PASS）。
2. 冻结截图集：两视口×七面 PNG + capture-manifest.json 落 artifacts；控制器亲自逐张 Read（R15-5）。
3. `.研伴.qoder.site` 由 open_design_workbench 生成（非手写）；update_design_workbench 状态 completed/failed 如实（先关临时页）。
4. docs/VALIDATION.md 填本轮真实回归读数 + 截图集引用。
5. 完整报告写入 `.superpowers/sdd/2026-11-06-studyhack-workbench/task-15-report.md`：执行经过、R15-1 分支（谁做 Design Workbench/目视）、真实命令退出码、负控自证、截图清单与控制器目视结论、Design Workbench 状态、已知限制（390px 仪器下限/未测面）、文件清单。
6. 回给控制器仅：状态、一行摘要、concerns 列表。不贴整份报告。
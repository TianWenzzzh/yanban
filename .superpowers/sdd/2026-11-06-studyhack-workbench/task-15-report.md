# Task 15 实施报告：完整浏览器回归强化 + 冻结截图集

- 实施子代理报告（Steps 1 & 2）。控制器将在本文件后追加 Design Workbench（Step 3）、目视验收（Step 4 / R15-5）与 `docs/VALIDATION.md`（R15-6）章节。
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`；非 Git 仓库，全程未跑任何 git 命令。
- 产品：`productName=研伴`、`APP_VERSION=0.1.0`（现读 `src/config.ts:1-2`）。
- 本轮 UTC 戳：`20261107T110056Z`。

## 0. 派发前 BASE 确认（实测）

命令（项目根）：`sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-14-head.sha256`
- 编辑前：**RC=0，78 OK**（与控制器一致，从已知干净树开始编辑）。
- 完成后复核：**77 OK + 1 FAILED**，唯一 FAILED = `./e2e/run-all.mjs`（白名单内修改）；`e2e/capture.mjs` 为新建、不在 78 文件清单内。其余 77 个 BASE 文件（五个 suite、harness、src/functions、docs/VALIDATION.md、`.研伴.qoder.site` 等）字节未变。

## 1. R15-1 分支裁定（谁做什么）

本子代理无 Sites MCP，按 R15-1 分支②/controller-hybrid 执行：
- **本子代理（已完成）**：Step 1（`run-all.mjs` 五断言接进 overallRc + `capture.mjs`）、Step 2（完整回归 + 负控自证）、产出冻结截图集并列出路径。
- **控制器（待做）**：Step 3 `open_design_workbench`（工具生成 `.研伴.qoder.site`）、Step 4 亲自逐张 Read 冻结截图做目视验收、`update_design_workbench`、填 `docs/VALIDATION.md`。
- 本子代理**未**触碰 `.研伴.qoder.site` / `docs/VALIDATION.md`，**未**调用任何 Sites MCP，**未**对截图做目视 pass/fail 裁定（仅产出 + 记录 DOM 探针）。

## 2. 执行经过与真实命令退出码（实测）

| 阶段 | 命令 | 真实 RC | 结果 |
|---|---|---|---|
| 构建 | `npm run build` | **0** | dist 产出：index.js 234.74 kB（gzip 73.54 kB）、css 12.74 kB（gzip 2.39 kB）、index.html 0.45 kB |
| Run 1 clean | `node e2e/run-all.mjs artifacts/20261107T110056Z-e2e` | **0** | 五 suite 全 PASS，48/48 场景，5/5 断言 PASS，capture 14 面 PASS |
| Run 2 plant | `node e2e/run-all.mjs artifacts/20261107T110056Z-e2e-plant` | **1** | 五 suite 仍 PASS（植入只动编排层输入），**0/5 断言 PASS（全 FAIL）**，capture PASS |
| Run 3 restore | `npm run build && npm run test:e2e -- artifacts/20261107T110056Z-e2e-restore` | **0** | 五 suite 全 PASS，48/48，5/5 断言 PASS，capture 14 面 PASS |

- Run 3 即简报验证契约口径 `npm run build && npm run test:e2e`（`test:e2e` = `node e2e/run-all.mjs`，`--` 后传 outputDir），组合命令真实退出码 **0**。
- 退出码取法：`cmd > log 2>&1; ec=$?`（末端管道 rc 不计），RC 为进程真退出码。
- `run-all-summary.json` 真实计数 **非 0/0**：`totalPassed=48, totalScenarios=48`（library 10 + matrix 12 + follow-up 12 + states 10 + accessibility 4）。
- 原始日志：`artifacts/20261107T110056Z-e2e/run-clean.log`、`.../-e2e-plant/run-plant.log`、`.../-e2e-restore/run-restore.log`。

## 3. 五断言如何接进 overallRc（接线证据，cite 行号）

`e2e/run-all.mjs`（最终态，无植入残留）：
- 断言聚合函数 `runAssertions(aggregated, exportInputs)` 定义于 **:112**；在 withHarness 回调内 **:267** 调用，输入是 run-all 自己从各 suite `browser-evidence.json` 读入的 `aggregated` 与从 matrix 子目录读入的 `exportInputs`（**:253** `readExportInputs`）。
- 五断言各自 push 进 `assertions`，`status` 由 `violations.length` 决定：
  - **A1 刷新零重放** — push @ **:128**。对 reload 场景（library golden、follow-up diff、follow-up M1）断言 `searchCount===源声明基线`（1/3/1）且 `compareCount===0`。基线取自只读 suite 源码自身断言（library.mjs:296/303+318；follow-up.mjs:291/316、:809），非抄旧跑数字。
  - **A2 示例零模型** — push @ **:138**。凡 name 含 `sample|示例` 的场景断言 `compareCount===0`（matrix sample / states offline sample / states F9 sample export / accessibility mobile sample）。
  - **A3 导出可解析** — push @ **:177**。用真正的 CSV 状态机解析器 `parseCsv`（**:64**，处理引号/双引号转义/字段内逗号与换行）解析 `export-matrix.csv`（header[0]==='论文'、行列一致、≥2 行）、`export-papers.csv`（header[0]==='ID'、含 '标题'/'摘要'、列数一致），并解析 `export-project.md`（H1 课题标题非空、含 `##` 论文段、且 papers CSV 每个标题都以 `## "<title>"` 出现在 md）。实测：matrix 3 行×5 列、papers 3 行×10 列、md 623 字节 title="export probe" 3 个论文段。
  - **A4 console 无未解释错误** — push @ **:199**。聚合全部 48 场景的 `consoleMessages`/`declaredResourceErrors`/`requestFailures`：type==='error' 且不在 declared（按 type+text 匹配）或 type==='pageerror' ⇒ 未解释；requestFailure 非 `net::ERR_ABORTED` 的 search/compare 主动取消 ⇒ 未解释。实测 unexplainedConsole=0、unexplainedFailures=0。
  - **A5 失败路径无隐藏重试** — push @ **:215**。对典范无重试失败场景断言计数等于源声明基线：states search-429（search=2/compare=0/requestFailures=0，states.mjs:384）、matrix failed-compare（search=1/compare=1/requestFailures=0，matrix.mjs:1059）。
- **接进判定式**（关键，非只打印）：**:276** `suiteFail`、**:277** `assertionFail = assertions.some(a=>a.status==='FAIL')`、**:278** `captureFail`，**:279** `const overallRc = (suiteFail || assertionFail || captureFail) ? 1 : 0`，**:295** `process.exitCode = overallRc`。任一断言 FAIL ⇒ overallRc=1。
- **schema 不一致已处理**（现读实证）：`library` 的 `searchCalls` 是 URL 字符串数组且无 `compareCalls`；matrix/follow-up/states/accessibility 两者皆数字。`searchCount`/`compareCount`（run-all.mjs 顶部归一化）对数组取 `.length`、对数字取本身，绝不把数组当数字求和。
- **capture 接线**：**:258** `captureResult = await capture(browser, harness)` 在**同一** withHarness 回调内调用（绝不另起服务/浏览器）；capture 失败也经 `captureFail` 接进 overallRc。

## 4. 负控自证（R15-3，落点纪律）

- **日志路径**：`artifacts/20261107T110056Z-e2e/negative-control.log`（由三次跑的真实 log + summary 程序化汇总，非手抄）。
- **落点**：植入临时编辑进 `run-all.mjs` 自身的断言输入路径——mutate `runAssertions` 真正读取的内存 `aggregated`（各 suite browser-evidence.json 读入）与 `exportInputs`（matrix 子目录读入）。**非树外副本**。五个 suite 只读、每跑重生成证据，故唯一白名单内落点就是 run-all 自己的读/断言路径。
- **非空操作证明**：每个植入带 `old===new ⇒ throw` 守卫并记录 old→new；植入日志实证五项输入都真变了：
  - A1 follow-up diff reload `searchCalls` 3→4
  - A2 matrix sample `compareCalls` 0→1
  - A3 `export-project.md` 字节 623→0
  - A4 library golden `consoleMessages` 0→1（注入未声明 HTTP 500 error）
  - A5 states search-429 `searchCalls` 2→3（隐藏重试）
- **三跑判定行与 RC**：
  - CLEAN（RC=0）：`assertion 1..5: PASS`；`overall rc=0; ... assertions 5/5 PASS`。
  - PLANT（RC=1）：`assertion 1: FAIL — ... reload search 4 != 3 (replay)`；`assertion 2: FAIL — ... sample compare 1 != 0`；`assertion 3: FAIL — export-project.md missing/empty`；`assertion 4: FAIL — ... unexplained console error: ... status of 500`；`assertion 5: FAIL — ... failure search 3 != 2 (hidden retry)`；`overall rc=1; ... assertions 0/5 PASS`。每个 FAIL 各自归因于自己的植入（互不串扰）。
  - RESTORE（RC=0）：植入已 Edit 还原（`grep -c "PLANT active" e2e/run-all.mjs` = 0），`assertion 1..5: PASS`；`overall rc=0; ... assertions 5/5 PASS`。
- 结论：五条断言全部 load-bearing、真接进 overallRc，假绿被排除。

## 5. 冻结截图集（供控制器逐张 Read，R15-5）

- **capture-manifest.json**：`D:/AIC智能体互联/code/yanban-studyhack/artifacts/20261107T110056Z-e2e/capture/capture-manifest.json`
- 采集口径：两视口（1440×900、390×844）× 七面 = **14 PNG**，全部由**交互**驱动（R15-7：无深链路由）。每面触发方式记于 manifest `entries[].trigger`；390 视口每面附 `domProbe`（scrollWidth/clientWidth/innerWidth/bodyScrollWidth）。
- **七面触发方式**：首屏=空 store 加载 `/` 顶部；文献库/矩阵/证据/移动抽屉=localStorage 注入冻结示例（与 states/matrix sampleSeed 同构，用生产 core 函数 paperKey/validateMatrixPayload/matrixCacheKey 构建）后定位区块 / 点击矩阵证据单元格开 `evidence/open` 对话框；追新=本地 search fixture（3 篇）→「检查新文献」（第 4 篇 fresh）；429=search fixture（首次 ok、第二次 HTTP 429）→ 稳定配额告警、缓存保留。所有临时 context 在 finally 关闭；同源守卫 abort 任何离站请求（实测 blocked=0）。
- **14 张冻结截图绝对路径（clean 跑，控制器据此 Read）**：
  1. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-hero.png`（首屏）
  2. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-library.png`（文献库）
  3. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-matrix.png`（矩阵）
  4. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-evidence.png`（证据）
  5. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-follow-up.png`（追新）
  6. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-quota-429.png`（429）
  7. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\1440x900-mobile-drawer.png`（移动抽屉）
  8. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-hero.png`（首屏）
  9. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-library.png`（文献库）
  10. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-matrix.png`（矩阵）
  11. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-evidence.png`（证据）
  12. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-follow-up.png`（追新）
  13. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-quota-429.png`（429）
  14. `D:\AIC智能体互联\code\yanban-studyhack\artifacts\20261107T110056Z-e2e\capture\390x844-mobile-drawer.png`（移动抽屉）
- **DOM 溢出探针（实测，非目视裁定）**：390 视口七面全部 `scrollWidth===clientWidth===innerWidth===390`（无横向溢出）；1440 视口七面全部 ===1440。控制器可据此 + 亲眼 Read 做 R15-5 裁定。

## 6. 文件清单（白名单内）

- **修改**：`e2e/run-all.mjs`（加五断言 + parseCsv + readExportInputs + capture 调用 + overallRc 接线；最终态无植入残留）。
- **新建**：`e2e/capture.mjs`（`export capture(browser, harness)`，14 面交互采集 + manifest）。
- **运行产物（非源集，不入快照）**：`artifacts/20261107T110056Z-e2e/**`、`...-e2e-plant/**`、`...-e2e-restore/**`（含三跑 log/summary/capture、negative-control.log）。
- **未触碰**：五个 suite、`e2e/harness.mjs`、`functions/core/export.ts`、`src/**`、`docs/VALIDATION.md`、`.研伴.qoder.site`（BASE 复核 77 OK 实证）。未装依赖、未跑 Deno/云操作/git、未起无人管理的服务/浏览器。

## 7. 已知限制（实测 vs 推断分开）

- **390px 像素仪器下限**（R15-5）：本机 headless Edge 最小窗口 ~500px，<500px 的 PNG 右缘像素读数不可信。本任务**不**从 PNG 像素判移动溢出；改用真实 390 视口的 DOM `scrollWidth>clientWidth` 探针（已记入 manifest，实测全 390===390）。目视裁定由控制器亲自 Read 完成。
- **证据/移动抽屉两面在抽屉处重合**：七面上的「证据」与「移动抽屉」都打开同一个 `证据原文` 对话框（本研究版无独立导航抽屉；移动抽屉即 390px 适配的证据抽屉，现读 matrix mobile scenario 实证）。故 `1440x900-evidence.png` 与 `1440x900-mobile-drawer.png` 字节相同（151190），390 对 likewise（52833）。manifest 以 face/trigger 区分两面意图（证据=单元格证据内容；移动抽屉=390 抽屉适配 + DOM 探针）。控制器 Read 时知悉此重合。
- **A1/A5 基线来源**：reload/失败场景的期望计数取自只读 suite 源码自身断言（已 cite 行号），编排层独立复核记录聚合值等于该无重放/无重试基线；before/after 拆分本身在 suite 内部断言（follow-up.mjs:316/809）。证据文件只存聚合计数，故编排层以「聚合==源声明基线 + compare===0」复核，植入 +1 delta 即被咬（已实证）。
- **未执行项（属控制器/后续任务）**：Design Workbench（Step 3）、逐张目视验收（Step 4）、`docs/VALIDATION.md` 填写（R15-6）、云端/Deno 兼容性、发布（Task 16 授权）——本子代理范围外，未做。
- **TDD 说明**：按简报白名单纪律，未新增 tests/ 文件；以 e2e 真跑 + 负控自证作为验证（与 Task 13 run-all 一致）。

## 8. 回控制器

- 状态：**DONE**
- 一行摘要：run-all 五断言全部接进 overallRc 并经三跑负控自证（clean RC=0 → plant RC=1 全 FAIL → restore RC=0），`npm run build && npm run test:e2e` 真退出 0、48/48 场景、14 面冻结截图 + manifest 已落 artifacts，仅改 run-all.mjs/新建 capture.mjs。
- concerns：
  1. 「证据」与「移动抽屉」两面在 1440/390 各自字节重合（同一证据抽屉，无独立移动导航抽屉）——请控制器 Read 时知悉，若需真正不同的移动面请裁定。
  2. 390px 横向溢出仅由 DOM 探针证明（全 390===390），PNG 像素右缘未测（仪器下限）；目视 pass/fail 由控制器亲自裁定。
  3. Step 3/4 + VALIDATION 填 + Design Workbench 状态属控制器，尚未执行。
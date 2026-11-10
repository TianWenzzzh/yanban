# Task 10 实施报告：手动追新（FollowUp）与本地多课题切换（ProjectSwitcher）+ F6 缓存语义复检

- 项目：研伴 StudyHack（`D:/AIC智能体互联/code/yanban-studyhack`）
- 简报：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-10-brief.md`（含控制器裁决 1–8）
- 实施日期：2026-11-07
- 状态：DONE（全部闸门绿；已知限制见末节）

## 1. 执行经过

1. 读取简报与控制器裁决，确认文件白名单：新建 `src/components/FollowUp.tsx`、`src/components/ProjectSwitcher.tsx`、`e2e/follow-up.mjs`；修改 `src/App.tsx`；`src/globals.css` 仅追加新组件样式段（既有规则零改动）。`functions/core/*`、`src/lib/*`、既有组件、既有 e2e 全部只读。
2. TDD 先行：编写 `e2e/follow-up.mjs` 共 8 个场景（差分、排除项不算新、完整失败原子性、部分失败点名、12 条上限、切换器零自动请求、切换取消在途请求、F6 篡改缓存负控）。对当前构建跑 RED：0/8 通过、退出码 1，证据落 `artifacts/2026-11-07-task-10-red/`（经 `TASK10_EVIDENCE` 环境变量切换证据目录，RED 目录此后未被覆盖）。
3. 实现：
   - `FollowUp.tsx`：`section` aria-labelledby 追新；提示原文「不会自动推送，点击时检查。」；按钮「检查新文献」（disabled/loading）；`role=status` 进度、`role=alert` 失败；部分失败显示来源名 + 「结果可能不完整。」；成功列表 `MAX_FRESH_SHOWN = 12`，超出显示「另有 N 篇」；上次检查时间戳。
   - `ProjectSwitcher.tsx`：`当前课题` 下拉 + 新建/删除按钮；删除走原生 `<dialog>` `showModal()`，打开时默认焦点落在「取消」，关闭后焦点还原到触发按钮（沿用 EvidenceDrawer 模式）。
   - `App.tsx`：新增可选 `State.projects`（仅存已关闭课题）与 `State.followUp`；reducer 新增 `followup/submit|success|failure|stale` 与 `project/switch|create|delete`。成功经 `applyCheck(project, found, checkedAt, failedSources)` 合并论文/更新 seenKeys/lastCheckedAt；完整失败原子回滚（lastCheckedAt 与 seenKeys 不变）；切换/新建/删除重置检索、比较与追新状态，零自动 search/compare。持久化写 `[state.project, ...closed]`，关闭课题按引用透传不被重写；corrupt-storage 停写语义保留。追新请求用独立 AbortController，切换课题时取消在途请求（stale 哨兵防竞态）。
   - F6：显示路径 `revalidateCachedMatrix()` 将 localStorage matrixCache 还原为 payload 形状后经 `validateMatrixPayload`/`validateCell` 对当前 papers/columns 语义复检；伪造单元格渲染「未知」（`UNKNOWN_CELL_NOTE`），合法缓存幂等不变。
   - `globals.css` 仅追加 `/* follow-up (Task 10) */`、`/* project switcher (Task 10) */` 两段及一个新的 640px 媒体查询块。
4. GREEN：`npm run build` 后 `node e2e/follow-up.mjs` → 8/8 通过、退出码 0。期间修复一处测试夹具缺陷（非应用缺陷）：`context.addInitScript` 在 reload 时重跑，把空夹具覆盖到应用已持久化的状态上；改为仅当 `yanban.projects.v1` 为 null 时才播种。修复后 diff 场景「合并文库跨 reload 存活」通过。
5. 终检：`npm test`（167/167，13 文件）、`npm run typecheck`（tsc --noEmit）均退出码 0；node zlib level-9 复测 dist gzip 预算并记录 SHA-256/raw/gzip 指纹；7 张截图逐张目视（桌面/移动追新结果、切换器、删除确认框、F6 篡改缓存矩阵）。

## 2. RED/GREEN 命令与退出码

| 阶段 | 命令 | 退出码 | 结果 | 证据 |
|---|---|---|---|---|
| 前置构建 | `npm run build` | 0 | 构建成功（RED 基线） | — |
| RED | `TASK10_EVIDENCE=2026-11-07-task-10-red node e2e/follow-up.mjs` | 1 | 0/8 通过（追新区域/按钮不存在，全部 FAIL） | `artifacts/2026-11-07-task-10-red/{red-run.log,browser-evidence.json}` |
| 类型检查 | `npm run typecheck` | 0 | tsc --noEmit 无错误 | `artifacts/2026-11-07-task-10/typecheck.log` |
| GREEN 构建 | `npm run build` | 0 | 31 modules，built in 175ms | `artifacts/2026-11-07-task-10/build.log` |
| GREEN e2e | `node e2e/follow-up.mjs` | 0 | scenarios 8/8 passed in 5.9s，failures: [] | `artifacts/2026-11-07-task-10/{green-run.log,browser-evidence.json}` |
| 单测 | `npm test` | 0 | Test Files 13 passed (13)；Tests 167 passed (167) | `artifacts/2026-11-07-task-10/unit-tests.log` |
| 终检类型 | `npm run typecheck` | 0 | 无错误 | 同上 typecheck.log |

RED 失败样例（8 场景同因）：`follow-up button: not visible` / 等待 `region '追新' → button '检查新文献'` 超时 6000ms —— 证明测试先于实现且确实红。

## 3. 逐场景读数（GREEN，全部 PASS，failures: []）

测试环境：playwright-core + 本机 Edge headless，vite preview 真实 dist；全部数据来自同源 route mock，未调用任何真实模型/文献源。

| # | 场景 | search 调用 | compare 调用 | 关键断言读数 |
|---|---|---|---|---|
| 1 | 差分：3 篇新 → 仅第 4 篇 → 无新；reload 不重放 | 3 | 0 | 首轮 fresh=3；二轮仅第 4 篇；三轮「没有新文献」；reload 后合并文库 4 篇存活、零重放请求；移动端 scrollWidth 390 = innerWidth 390 |
| 2 | 被排除论文永不算新 | 1 | 0 | fresh 仅含 `Verbal Feedback for Language Agents`，排除项缺席 |
| 3 | 完整失败原子性 | 1 | 0 | 全源 500 后 `lastCheckedAt` 仍为 `2026-01-01T00:00:00.000Z`、seenKeys 不变；alert 提示检查失败；500 资源错误已声明计入预算 |
| 4 | 部分失败点名来源 | 1 | 0 | 区域文本含「部分来源未返回：OpenAlex，结果可能不完整。」；成功 2 篇照常入库 |
| 5 | 成功列表 12 上限 | 1 | 0 | listed=12、total=15，显示「另有 3 篇」 |
| 6 | 切换器：新建/切换/删除对话框 | 0 | 0 | 全程零自动 search/compare；删除对话框打开时焦点在「取消」；取消不删除、确认后删除并切到剩余课题；移动端无横向溢出 |
| 7 | 切换取消在途追新 | 1 | 0 | requestFailures 恰 1 条 `net::ERR_ABORTED`（cancel probe），无竞态写入 |
| 8 | F6：篡改 localStorage 缓存复检 | 0 | 0 | 手工注入伪造单元格（`ToolformerX 数据集`/`准确率 99.9%`）+ 1 个合法方法格；渲染 unknownCells=3、伪造字符串在页面缺席、合法格原样保留 |

所有场景 console 预算内（除场景 3 声明的 500 外无未声明错误/警告），无被拦截的外部请求（blocked=[]）。

## 4. dist 指纹表（node zlib gzipSync level 9 + SHA-256）

来源：`artifacts/2026-11-07-task-10/dist-fingerprint.json`（generatedAt 2026-11-07T04:50:34.915Z，研伴 v0.1.0）

| 文件 | SHA-256 | raw bytes | gzip bytes | gzip KiB |
|---|---|---|---|---|
| dist/index.html | a4ac3f9484dfdd0c08e8956e71fe7e49ad7e8f4f96eed65a2d6f24ad0cf2e7a4 | 457 | 331 | 0.32 |
| dist/assets/index-CUyDVAOh.css | ca52c82cf29ced9bfddf15624a2f9f8bd0eb3e153013e976602a56bda553283e | 12537 | 2309 | 2.25 |
| dist/assets/index-DM5H4c8N.js | 209428b293fb56649c559381acc4ff957abc2aa4306d4047efbccec6b5633141 | 233508 | 72321 | 70.63 |

预算判定：首屏 JS gzip **70.63 KiB ≤ 200 KiB**（通过）；总量 gzip **73.20 KiB ≤ 350 KiB**（通过）。

## 5. 截图清单（PNG，均已逐张目视）

目录：`D:/AIC智能体互联/code/yanban-studyhack/artifacts/2026-11-07-task-10/`

| 文件 | 视口 | 状态 |
|---|---|---|
| desktop-1440x1000-follow-up.png | 1440x1000 | 追新结果：仅第 4 篇为新 |
| mobile-390x844-follow-up.png | 390x844 | 追新结果（第三轮检查后「没有新文献」态），无横向溢出 |
| desktop-1440x1000-switcher.png | 1440x1000 | 切换器含两个播种课题 |
| mobile-390x844-switcher.png | 390x844 | 390px 切换器 |
| desktop-1440x1000-delete-dialog.png | 1440x1000 | 删除确认对话框，焦点在「取消」 |
| mobile-390x844-delete-dialog.png | 390x844 | 390px 删除确认对话框 |
| desktop-1440x1000-tampered-cache.png | 1440x1000 | F6 篡改缓存复检：1 合法格 + 3「未知」 |

目视结论：布局正常；移动端 scrollWidth=innerWidth=390 无横向溢出；删除对话框居中、取消/确认删除齐备；F6 矩阵伪造内容不可见。

## 6. 已知限制

1. 按控制器指令未运行 `e2e/library.mjs` / `e2e/matrix.mjs`（回归留给后续任务）；本任务以 `npm test` 167 项与新 e2e 8 场景覆盖。
2. F6 对合法缓存的回归安全性基于推理（validateMatrixPayload 幂等）+ 负控中合法方法格原样保留的断言，未对全部历史合法缓存形态做穷举测量。
3. 移动端追新截图捕获的是第三轮检查后的「没有新文献」结果态（桌面为 1 篇新文献态）；两者均为真实追新结果状态。
4. vite 构建报告的 JS gzip（73.21 KiB，其默认压缩级别）与权威口径 node zlib level-9（70.63 KiB）略有差异，两者均远低于 200 KiB 预算；指纹表以 node zlib level-9 为准。
5. 多课题持久化中关闭课题按引用透传（不重写），若未来需要迁移关闭课题的数据形状需另行处理；corrupt-storage 停写语义下切换器仍可用但不落盘（沿用既有约定）。

## 7. 文件清单

新建：
- `D:/AIC智能体互联/code/yanban-studyhack/src/components/FollowUp.tsx`
- `D:/AIC智能体互联/code/yanban-studyhack/src/components/ProjectSwitcher.tsx`
- `D:/AIC智能体互联/code/yanban-studyhack/e2e/follow-up.mjs`

修改：
- `D:/AIC智能体互联/code/yanban-studyhack/src/App.tsx`（追新状态机、多课题 reducer、持久化、F6 显示路径复检、组件接线）
- `D:/AIC智能体互联/code/yanban-studyhack/src/globals.css`（仅追加两段新组件样式 + 一个新媒体查询块，既有规则零改动）

证据（新建，非源码）：
- `artifacts/2026-11-07-task-10-red/`：red-run.log、browser-evidence.json（RED 原样保留）
- `artifacts/2026-11-07-task-10/`：green-run.log、browser-evidence.json、build.log、unit-tests.log、typecheck.log、dist-fingerprint.json、7 张 PNG

只读未动：`functions/core/*`、`src/lib/*`、既有组件（TopicSearch/PaperLibrary/ComparisonMatrix/EvidenceDrawer/ExportMenu）、既有 e2e（harness/library/matrix）、`tests/*`。未执行任何 git 操作；未派生子代理；未访问旧仓 `D:/AIC智能体互联/code/yanban/`。

## Fix round 1（I1 + M1/M5，2026-11-07）

- 简报：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-10-fix-1-brief.md`（控制器设计裁决 1–5 绑定）
- 范围：I1（HTTP 200 完全失败退化形态的原子性）+ M1（警告 reload 持久化）+ M5（新检索作废旧追新回执）+ 零新文献部分失败的诚实回执。M2/M3 按台账不修，M4 转 Task 11。
- 状态：DONE（全部闸门绿；已知限制见末节）

### 1. 执行经过

1. 动手前从项目根跑 `sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-10-head.sha256`：62 项全部 OK，活树与快照逐字节一致，无漂移。
2. 读简报与背景（task-10-review.md 的 I1/M1/M5、task-10-brief.md 补录裁决 4、首轮报告），读 `src/App.tsx`、`src/lib/api.ts`、`src/components/FollowUp.tsx`、`e2e/follow-up.mjs`、`e2e/harness.mjs` 全文与 `e2e/library.mjs` 检索驱动段（只读参考）。
3. TDD 先行：只在 `e2e/follow-up.mjs` 新增场景 9–12 与头注 map/证据目录说明（既有 8 场景一字不动）。`npm run build` RC=0 后跑 RED：RC=1、8/12，失败恰为场景 9–12，原因正是缺失行为（9 回执为「检查完成：没有新文献。」且无 alert；10 回执缺「返回的来源中」；11 reload 后 arXiv 警告消失；12 旧 FU_A fresh 列表残留）。既有 8 场景全绿，未触发停查条件。
4. 最小实现裁决 1–5：api.ts 三处（LIVE_SOURCES 常量、SearchErrorCode 加 `all_sources_failed`、SEARCH_ERROR_TEXT 条目；**未**加入 STABLE_CODES）；App.tsx 五处（import、追新 effect 退化判定、诚实回执、failedSources prop 回退、search/success 重置 followUp）。`src/components/FollowUp.tsx` 无需改动（prop 由 App 喂入）。
5. GREEN：`npm run build` RC=0；`TASK10_EVIDENCE=2026-11-07-task-10-fix-1 node e2e/follow-up.mjs` RC=0、12/12（7.9s）。本轮 RED/GREEN 各只跑一次，未发生 CDP 截图协议错误，无需重跑。
6. 终检：`npm test` RC=0（13 文件 167/167，含 tests/app-reducer.test.ts 2 项——证明 search/success 新增 followUp 字段未破坏字段级断言）；`npm run typecheck` RC=0；node zlib level-9 实测 dist 三件指纹并入预算判定；截图逐张目视（含一次像素探针调查，见 §5）。
7. 收尾再跑快照核对：仅 `e2e/follow-up.mjs`、`src/App.tsx`、`src/lib/api.ts` 三项 FAILED（即白名单三文件），其余 59 项 OK——证明零越界改动。历史证据目录（2026-11-06-task-8-*、2026-11-07-task-9-*、2026-11-07-task-10、2026-11-07-task-10-red、2026-11-07-task-10-controller、2026-11-07-task-10-regression-*）一个字节未碰；RED/GREEN 均显式传 TASK10_EVIDENCE，从未以默认 evidenceDir 运行。

### 2. RED/GREEN 命令与退出码

| 阶段 | 命令 | 退出码 | 结果 | 证据 |
|---|---|---|---|---|
| 前置快照核对 | `sha256sum -c …/task-10-head.sha256` | 0 | 62/62 OK | 会话输出 |
| RED 构建 | `npm run build` | 0 | 31 modules，dist 与首轮同指纹（尚未改源码） | 会话输出 |
| RED | `TASK10_EVIDENCE=2026-11-07-task-10-fix-1-red node e2e/follow-up.mjs` | 1 | 8/12；失败恰为场景 9–12 | `artifacts/2026-11-07-task-10-fix-1-red/run.log`、`browser-evidence.json` |
| GREEN 构建 | `npm run build` | 0 | 31 modules，built in 98ms | `artifacts/2026-11-07-task-10-fix-1/build.log` |
| GREEN e2e | `TASK10_EVIDENCE=2026-11-07-task-10-fix-1 node e2e/follow-up.mjs` | 0 | scenarios 12/12 passed in 7.9s，failures: [] | `artifacts/2026-11-07-task-10-fix-1/run.log`、`browser-evidence.json` |
| 单测 | `npm test` | 0 | Test Files 13 passed；Tests 167 passed (167) | `artifacts/2026-11-07-task-10-fix-1/unit-tests.log` |
| 类型 | `npm run typecheck` | 0 | tsc --noEmit 无错误 | `artifacts/2026-11-07-task-10-fix-1/typecheck.log` |
| 收尾快照核对 | `sha256sum -c …/task-10-head.sha256` | 1 | 仅白名单三文件 FAILED，其余 OK | 会话输出 |

RED 失败原文（run.log:9–16）：
- 9：`the 200 all-failed shape must surface the failure alert, receipt was: 检查完成：没有新文献。`
- 10：`zero fresh with partial failure needs the honest receipt, got: 检查完成：没有新文献。`
- 11：`the persisted arXiv warning must survive a reload`（until 5s 超时）
- 12：`the old FU_A fresh list must be invalidated by the new search`

### 3. 逐场景读数（GREEN，12/12 PASS，failures: []）

环境：playwright-core + 本机 Edge headless，vite preview 真实 dist（OS 临时 reserved 端口）；全部数据同源 route mock，未调用任何真实模型/文献源（每场景 blocked=[]、pageerror=[]）。

| # | 场景 | search | compare | 关键断言读数 |
|---|---|---|---|---|
| 1 | 差分 3→仅第 4→无新；reload 零重放 | 3 | 0 | 三轮 fresh=3/1/0；第三查回执「检查完成：没有新文献。」一字未改（正对照）；reload 后文库 4 篇存活、零重放；移动 scrollWidth=innerWidth=390 |
| 2 | 排除项永不算新 | 1 | 0 | fresh 仅 `Verbal Feedback for Language Agents`；排除状态与理由保留 |
| 3 | HTTP 500 完全失败原子性 | 1 | 0 | lastCheckedAt 仍 `2026-01-01T00:00:00.000Z`、seenKeys 不变；alert 不回显稳定码/原始 body；500 控制台错误已声明（declared=1） |
| 4 | 部分失败点名 | 1 | 0 | 警告含 OpenAlex + 「结果可能不完整」；`lastCheckFailedSources=['openalex']` 持久化 |
| 5 | 12 条上限 | 1 | 0 | listed=12、total=15、「另有 3 篇」；15 篇全部入库入 seenKeys |
| 6 | 切换器新建/切换/删除 | 0 | 0 | 全程零自动请求；dialog 默认焦点「取消」；取消不删、确认删并切换；移动 390 无溢出 |
| 7 | 切换取消在途追新 | 1 | 0 | requestFailures 恰 1 条已声明 `net::ERR_ABORTED`；stale 答案不渲染、不写关闭课题 |
| 8 | F6 篡改缓存复检 | 0 | 0 | unknownCells=3；伪造专名/数字缺席；合法证据格保留 |
| 9 | I1：200+零篇+全源 failed | 1 | 0 | alert=「所有文献来源均未返回，无法确认是否有新文献。」；status=「本次检查未成功，已见集合与上次检查时间保持不变。」；页面不含「检查完成：没有新文献。」；localStorage lastCheckedAt=`2026-11-01T00:00:00.000Z`、seenKeys 与 seed 逐值相等；search 恰 1 次；移动 390=390 |
| 10 | 2-of-3 负控 + 诚实回执 | 1 | 0 | 回执=「检查完成：返回的来源中没有新文献。」；警告点名 Crossref、OpenAlex + 「结果可能不完整」；无 alert、不含「所有文献来源均未返回」；lastCheckedAt 前进至 `2026-11-07T05:53:38.309Z` |
| 11 | M1 reload 警告持久化 | 1（reload 前后不变） | 0 | reload 后警告仍「部分来源未返回：arXiv，结果可能不完整。」；上次检查 `2026-11-07T05:53:38.592Z` 仍在且不变；零重放；fresh 列表不复活（count=0） |
| 12 | M5 新检索作废旧回执 | 2（q=A 追新、q=B 检索） | 0 | FU_A 不再出现在追新区域；status 回默认提示「点击「检查新文献」按当前检索式复查，不会自动推送。」；警告点名 OpenAlex（描述本次检索）；`lastCheckFailedSources=['openalex']` |

trace 预算：除场景 3 声明的 500 与场景 7 声明的 1 条 ERR_ABORTED 外，全部场景 console error/warning、pageerror、blocked、requestFailures 均为零（browser-evidence.json 逐场景可核）。

### 4. dist 指纹表（node zlib gzipSync level 9 + SHA-256，实测）

来源：`artifacts/2026-11-07-task-10-fix-1/dist-fingerprint.json`（generatedAt 2026-11-07T05:54:19.116Z，yanban-studyhack v0.1.0）

| 文件 | SHA-256 | raw bytes | gzip bytes | gzip KiB |
|---|---|---|---|---|
| dist/index.html | 911cd164a0e7185c7e44db3fdd9b2641aa380b9cfcbf089a99513987302a8abb | 457 | 329 | 0.32 |
| dist/assets/index-CUyDVAOh.css | ca52c82cf29ced9bfddf15624a2f9f8bd0eb3e153013e976602a56bda553283e | 12537 | 2309 | 2.25 |
| dist/assets/index-GhMaMXeH.js | 1763d90b88d5ab44dbc61aef72425c0b07669d9a23b04a640bb0bc79cd5b63ed | 233883 | 72426 | 70.73 |

预算判定：首屏 JS gzip **70.73 KiB ≤ 200 KiB**（通过）；总 gzip **73.30 KiB ≤ 350 KiB**（通过）。CSS 与首轮同指纹（本轮未改样式）；index.html 指纹变化仅因 JS _hash 文件名变化。

### 5. 截图清单与逐张目视结论

本轮 GREEN 目录 10 张（3 张新增 + 7 张未改场景重拍）、RED 目录 7 张（未改场景在修复前构建的副产物）、visual-probe 6 张（调查用），**全部逐张用 Read 目视**。

| 文件（相对 artifacts/） | 视口 | 目视结论 |
|---|---|---|
| 2026-11-07-task-10-fix-1/desktop-1440x1000-all-sources-failed.png | 1440x1000 | 新增。中文渲染正常；追新回执「本次检查未成功…保持不变。」+ 红框 alert「所有文献来源均未返回，无法确认是否有新文献。」+ 上次检查仍为 seed 时间戳；整页无裁切 |
| 2026-11-07-task-10-fix-1/mobile-390x844-all-sources-failed.png | 390x844 | 新增。alert 两行换行完整在框内；回执/时间戳齐全；scrollWidth=innerWidth=390 无横向溢出；无裁切 |
| 2026-11-07-task-10-fix-1/desktop-1440x1000-reload-warning.png | 1440x1000 | 新增。reload 后追新显示默认提示 + 上次检查时间戳 + 「部分来源未返回：arXiv，结果可能不完整。」；fresh 列表缺席；文库 FU_D 存活；中文正常无裁切 |
| 2026-11-07-task-10-fix-1/desktop-1440x1000-follow-up.png | 1440x1000 | 重拍。第二查态：回执「发现 1 篇新文献」、fresh 仅 FU_D、文库 4 篇；与 RED 同状态图一致；无裁切 |
| 2026-11-07-task-10-fix-1/mobile-390x844-follow-up.png | 390x844 | 重拍。第三查态回执「检查完成：没有新文献。」正对照文案未改；无溢出。**异常发现**：禁用态「开始比较」按钮在该张捕获中呈无文字直角色块；经像素探针与定向重拍判定为捕获瞬态渲染伪影（见下），非产品缺陷 |
| 2026-11-07-task-10-fix-1/desktop-1440x1000-switcher.png | 1440x1000 | 重拍。beta 课题打开态，切换器/新建/删除齐备；与 RED 同图一致；无裁切 |
| 2026-11-07-task-10-fix-1/mobile-390x844-switcher.png | 390x844 | 重拍。390px 切换器纵排正常；「开始比较」禁用态文字可见；无溢出 |
| 2026-11-07-task-10-fix-1/desktop-1440x1000-delete-dialog.png | 1440x1000 | 重拍。原生 dialog 居中、背景遮罩、取消/确认删除齐备（e2e 断言焦点在取消）；无裁切 |
| 2026-11-07-task-10-fix-1/mobile-390x844-delete-dialog.png | 390x844 | 重拍。dialog 完整落在 390px 视口内，文案换行正常 |
| 2026-11-07-task-10-fix-1/desktop-1440x1000-tampered-cache.png | 1440x1000 | 重拍。矩阵 1 合法证据格 + 3「摘要中未找到可核验依据」；伪造专名/数字不可见；无裁切 |
| 2026-11-07-task-10-fix-1-red/desktop-1440x1000-follow-up.png | 1440x1000 | RED 副产物。修复前同状态：与 GREEN 重拍逐区一致（场景 1 不受本轮改动影响）；无裁切 |
| 2026-11-07-task-10-fix-1-red/mobile-390x844-follow-up.png | 390x844 | RED 副产物。同状态「开始比较」文字可见——与 GREEN 该张的空白色块形成对照，触发探针调查 |
| 2026-11-07-task-10-fix-1-red/desktop-1440x1000-switcher.png | 1440x1000 | RED 副产物。与 GREEN 同图一致；无裁切 |
| 2026-11-07-task-10-fix-1-red/mobile-390x844-switcher.png | 390x844 | RED 副产物。与 GREEN 同图一致；无溢出 |
| 2026-11-07-task-10-fix-1-red/desktop-1440x1000-delete-dialog.png | 1440x1000 | RED 副产物。与 GREEN 同图一致 |
| 2026-11-07-task-10-fix-1-red/mobile-390x844-delete-dialog.png | 390x844 | RED 副产物。与 GREEN 同图一致 |
| 2026-11-07-task-10-fix-1-red/desktop-1440x1000-tampered-cache.png | 1440x1000 | RED 副产物。与 GREEN 同图一致（F6 不受本轮改动影响） |
| …/fix-1/visual-probe/mobile-compare-button-fix-1.png | 390 宽 2x 裁切 | 探针：证实 GREEN 该张按钮区确为无文字直角色块（客观像素证据，非目视错觉） |
| …/fix-1/visual-probe/mobile-compare-button-fix-1-red.png | 390 宽 2x 裁切 | 探针：RED 同区域按钮圆角 + 「开始比较」文字正常 |
| …/fix-1/visual-probe/mobile-recapture-1.png（及 -crop） | 390x844 | 探针：当前（修复后）dist 定向重拍同状态，按钮文字/圆角正常；整页无溢出 |
| …/fix-1/visual-probe/mobile-recapture-2.png（及 -crop） | 390x844 | 探针：第二次重拍同样正常 → 伪影为单次捕获瞬态，不随构建复现 |

探针结论：`ComparisonMatrix.tsx` 与 `globals.css` 本轮字节未动（快照核对 OK 且不在改动清单），同构建同状态两次定向重拍均正常，故 GREEN 套件该张的空白色块判定为 headless 捕获瞬态渲染伪影；套件原始捕获保留不改（诚实原始证据），探针脚本与产物存 `visual-probe/`（recapture.mjs 只写本目录）。

### 6. 自审（安全 / 缓存 / 竞态）

- **安全**：零新增网络面——退化判定只消费既有同源 `searchPapers` 的 outcome；`all_sources_failed` 是客户端合成码，**未**进 `STABLE_CODES`（服务端 `{error}` 信封白名单原样），服务端永远不发它；alert 文案只出自 `SEARCH_ERROR_TEXT`，场景 9 断言文案、场景 3 的「不回显稳定码/原始 body」负控仍绿。测试仅同源 route mock，blocked=[] 逐场景断言。
- **缓存/持久化语义**：FollowUp 的来源警告现在始终描述「最近一次成功的文库更新」：会话内优先 `fu.result.failedSources`，否则回退 `state.failedSources`（init/switch/delete 从 `project.lastCheckFailedSources` 恢复）；`search/success` 同时写 `state.failedSources` 与 `project.lastCheckFailedSources` 并重置 followUp，因此「追新部分失败 → 新一轮全来源成功检索」不会残留过期警告（场景 12 断言警告来自本次检索的 OpenAlex）；reload 后由持久化字段恢复（场景 11）。
- **竞态（search/success 重置 × 在途中止）**：重置把 `followUp.request` 置 null → 追新 effect 的 cleanup 同步 abort 在途 fetch 并置 `cancelled` 闸；迟到答案先被闸丢弃，即使万一 dispatch 也会被 reducer 的 id 守卫拒收（`fu.request === null`）。`nextId` 归零后新追新复用 id 1 不构成串答：旧请求的 dispatch 要么被闸拦（cleanup 先于任何新用户事件运行），要么被 null-request 守卫拦。场景 7（切换取消，恰 1 条声明 ERR_ABORTED）与场景 12（已完成追新被新检索作废）绿；「在途追新 × 新检索」重叠窗口未做专设 e2e 腿，靠上述机制推理 + 场景 7 的 abort 实测背书（见已知限制 2）。
- **语义不变量**：退化判定放 effect，reducer `followup/success` 语义未动（167 单测绿）；无失败时「检查完成：没有新文献。」一字未改（场景 1 第三查正对照绿）；失败路径复用既有原子回执与 role=alert。

### 7. 已知限制

1. 按指令未跑 `e2e/library.mjs` / `e2e/matrix.mjs`（历史证据目录；回归由控制器统一安排）。
2. 「在途追新被新检索取代」的重叠竞态窗口无专设 e2e 腿（brief 场景 12 只覆盖已完成追新）；结论依赖 effect cleanup + cancelled 闸 + id 守卫的机制推理与场景 7 的 abort 实测。
3. GREEN 套件 `mobile-390x844-follow-up.png` 含一次捕获瞬态伪影（禁用按钮空白色块）；已用像素探针 + 两次定向重拍排除产品缺陷，原始捕获保留未修图。
4. M2（stale 防御死分支）、M3（ISO 时间戳原样）按台账裁决不修；M4  coverage 扩展转 Task 11。
5. vite 自报 gzip（73.31 KiB）与权威口径 node zlib level-9（70.73 KiB）差异沿用首轮解释；指纹表以 level-9 为准。
6. 云端兼容性（无 Deno）本轮未复验，不在本轮范围；未做任何云/网络操作（除 harness 同源 mock）。
7. 本轮 RED/GREEN 各单次运行即符合预期退出码，未发生 CDP 协议错误，故无重跑记录。

### 8. 改动文件清单（file:line）

修改（恰为白名单三文件，收尾快照核对其余 59 项 OK）：
- `D:/AIC智能体互联/code/yanban-studyhack/src/lib/api.ts:27–29`（SearchErrorCode 加 `all_sources_failed` + 注释）、`:38–39`（`LIVE_SOURCES` 导出常量）、`:212`（SEARCH_ERROR_TEXT 条目）；STABLE_CODES 未动
- `D:/AIC智能体互联/code/yanban-studyhack/src/App.tsx:14`（import LIVE_SOURCES）、`:388–391`（search/success 返回态追加 `followUp: { ...EMPTY_FOLLOWUP }` + 注释）、`:754–759`（追新 effect 退化形态判定 → followup/failure）、`:889–895`（零新文献部分失败诚实回执）、`:971`（failedSources prop 回退 state.failedSources）
- `D:/AIC智能体互联/code/yanban-studyhack/e2e/follow-up.mjs:18–21`（头注 map 9–12）、`:24–26`（fix round 证据目录说明）、`:652–846`（场景 9–12 四个函数：654/717/757/805 起）、`:859–862`（SCENARIOS 注册）；既有 8 场景一字不动

未动：`src/components/FollowUp.tsx`（prop 由 App 喂入，无需改）、`functions/**`、`tests/**`、其余 `src/**`、`src/globals.css`、其余 e2e。

证据（新建，非源码）：
- `artifacts/2026-11-07-task-10-fix-1-red/`：run.log、browser-evidence.json、7 张未改场景 PNG（RED 原样保留）
- `artifacts/2026-11-07-task-10-fix-1/`：build.log、run.log、unit-tests.log、typecheck.log、dist-fingerprint.json、browser-evidence.json、10 张 PNG、`visual-probe/`（recapture.mjs、2 张重拍全图、4 张 2x 裁切探针）

未执行任何 git 操作；未派生子代理；未安装依赖；未访问旧仓与任何真实模型/文献源。
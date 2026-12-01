# Qoder 过程举证 — 2026-11-30 当前亮点页滚动修复发布（competition / qoder-evidence）

本文件由可复用模板填成**当前真实举证**：链接位与读数均现读核实存在的文件与实测结论；无证据的格子写 `未验证`，示例与真实结果明确标识。历史 SDD、T15、11-26、Bf 段落保留为过程证据，不冒充当前构建读数。

> **2026-11-30 当前发布身份（亮点页滚动修复版）**：入口 /assets/index-Bi4MwXxQ.js（432380 B，SHA 757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927），action d45b463b-9aeb-4f67-b8c1-4f94daac12cd／publish operation 01a22baa-6fe7-77f5-8b2d-b985a0ab214b；949/949（86 文件）、Deno 9/9、216/216×22、断言 5/5、capture 40；首屏 JS 133167 B gzip、总 147892 B gzip，dist 21。当前回执 `artifacts/20261130T155000Z-highlights/release-receipt.json`，公网指纹 `public-fingerprint.json` 证明入口与本地 dist 逐字节一致。
> **当前公网验收（完整主流程）**：artifacts/cloud/20261130T090950Z/evidence.json 与 artifacts/cloud/20261130T091423Z/evidence.json 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0。当前滚动专项另有 5 图，RED/GREEN 均保留。
> **当前验收边界**：429 已完成**源同版本地生产路由负控**（基线绿→植入 200 后红→按原字节还原→绿），未耗尽共享公网配额，因此不宣称公网真实配额耗尽已复验；数据库故障路径仍未复验。真实 BYO/vision/文件夹选择器需用户配 Key/headed 确认；当前版 58 帧签收、专门录像与离线包未重出；机器彩排×3 为屏幕流下界（非人工口播）。历史 T15/拖拽轮 acceptance 与人工 verdict 不继承为当前版材料。
> **历史 T15 证据**：`artifacts/20261129T125940Z-v5-t15-signoff/` 的 58 帧 pending/freeze BLOCKED、`artifacts/cloud/20261129T125434Z/` 与 `20261129T132120Z/` 主流程/补验、71 文件离线包均绑定旧入口 `/assets/index-BOz3e-sa.js`，只作历史。更早 `fe56874e/DxsVdVew` 画布发布亦只作历史。
> **历史故障**：`artifacts/cloud/20261129T101700Z/evidence.json` 曾因 Function 缺 `bundle.eszip` 失败；恢复探针与全流程回执分别为 `artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json`、`artifacts/cloud/20261129T125434Z/evidence.json`。
> **历史边界**：下文 D4、T15、`index-CBIGiyax.js`、`index-BfUIrr7C.js`、`20261125T*`、`20261124T*` 均为历史轮次，不得当作 2026-11-30 当前结果。
> **段落口径**：下文表格若仍出现 `224104Z`/16/16 拖拽、5/16/未知 11 或 `062207Z`/11/16/未知 5，均属历史轮次；当前轮以 §0 顶部 `20261130T090950Z`＋`20261130T091423Z`（比较 10/16/未知 6、真实导出未知 6/6、citation 27 行）为准。

**硬约束（项目记忆）：不编造数字 / 排名；排行榜数字不作社会效益证据。** 赛事结果不可承诺，本举证只证真实问题、核心流程、体验与 Qoder 过程，不虚构官方权重。

项目根：`D:/AIC智能体互联/code/yanban-studyhack/`。当前结论以不可变快照哈希、发布状态与真实浏览器验收为准。

本轮基准：`artifacts/20261130T155000Z-highlights/release-receipt.json`＋`public-fingerprint.json`＋`result.json`＋`artifacts/20261130T083804Z-verify/manifest.json`＋`artifacts/cloud/20261130T090950Z/evidence.json`＋`artifacts/cloud/20261130T091423Z/evidence.json`；T15、D4、B9、11-26、Bf 及更早轮次只作历史。

---

## 0. 竞赛要求的 ≥5 类证据映射（现读核实）

| 竞赛类别 | 当前真实证据（现读存在） | 状态 |
|---|---|---|
| ① 计划 | `docs/competition/implementation-plan-v5-20261114.md`、`docs/superpowers/specs/2026-11-23-model-diagnosis-design.md` | 实测存在 |
| ② 失败测试（RED） | 历史 `artifacts/20261125T162737Z-b3-instrument-red/tests-red.log`（4 failed／26 passed）；当前发布前透明页派生物红轮 `artifacts/20261129T085644Z-verify/manifest.json`（test rc=1，42 vs 36） | 当前与历史均实测存在 |
| ③ 调试（根因→修复） | 当前拖拽 RED `elementFromPoint=shell__main`→CSS 44px 命中区/grip→GREEN 8/8；历史透明页红轮后重生成、定向 21/21、再全量 889/889、215/215 | 当前红根因、最小修复与浏览器回归分文件留痕 |
| ④ 浏览器 QA | 当前 e2e 216/216×22、断言 5/5、capture 40；当前公网拖拽 16/16、4 图逐张 Read；当前完整主流程 8 图与补验 4 图逐张 Read；历史 T15 58 帧/PDF 58/58/篡改负控 RC=1 | 当前机器验收通过；当前版 58 帧与人工 verdict 未重出 |
| ④+ 公网真实闭环 | artifacts/cloud/20261130T090950Z/evidence.json 与 artifacts/cloud/20261130T091423Z/evidence.json 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0 | 当前 action 两次分证；429 源同版本地生产路由负控 PASS，公网真实配额耗尽未验证 |
| ⑤ Sites 发布 | 入口 /assets/index-Bi4MwXxQ.js（432380 B，SHA 757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927），action d45b463b-9aeb-4f67-b8c1-4f94daac12cd／publish operation 01a22baa-6fe7-77f5-8b2d-b985a0ab214b；949/949（86 文件）、Deno 9/9、216/216×22、断言 5/5、capture 40；首屏 JS 133167 B gzip、总 147892 B gzip，dist 21；published/public/committed/active | 当前回执与公网入口指纹一致；云端 Function 字节身份不可回传 |

> ①–④ 为本地真实过程证据；④+与⑤为公网真实运行证据。人工收益、作者身份动作与论坛发布不纳入 agent 自证完成。

---

## 1. 历史 SDD 台账 / 简报 / 报告 / 快照 / 评审包链接位（过程证据，非当前构建指纹）

以下文件证明早期 SDD 过程真实发生；当前构建指纹以 §0 的最终 verify、发布状态与公网验收为准，不能用 task-15-head 代替当前树。

| 证据类型 | 真实文件（本轮引用） |
|---|---|
| 计划 | `docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 1–17） |
| 规格 | `docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`（§1 评委三件事 / §6.3 损坏不静默覆盖 / §18 完成审计） |
| SDD 台账 | `.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md`（全程追加，含 #73 complete + 云授权段） |
| 任务简报 | `task-1-brief.md` … `task-15-brief.md`（每任务一份，含预裁决 R12/R13/R14/R15） |
| 任务报告 | `task-1-report.md` … `task-15-report.md`（含 fix-round 追加） |
| 快照清单（BASE/HEAD） | `task-1-head.sha256` … `task-15-head.sha256`、`task-10-fix-1-head.sha256`（61 项） |
| 评审包（diff） | `task-9-review-package.diff` … `task-15-review-package.diff`、`task-10-fix-1-review-package.diff` |
| 评审记录 | `task-1-review.md` … `task-15-review.md`、各 `*-review-final.md` / `*-fix-1-review.md` |
| 整项目 broad 复审 | `broad-fix-rereview-brief.md` + `broad-fix-rereview.md`（独立只读 **APPROVED，Critical=0/Important=0/Minor=0**） |
| 完成审计 | `goal-completion-audit.md`（14:19 UTC 改判：D1–D6 闭、D7/D8/D9 gated） |
| 授权闸门 runbook | `task-16-17-gate-runbook.md`（🛑A–G 停止点） |

**历史冻结产物（2026-11-07，仅作过程留痕）**：`node scripts/verify-dist.mjs` → `VERIFY_DIST_RC=0`，`artifacts/verify-dist-recheck-20261107T1418.log`：`ok:true / failures:[]`，3 文件——`assets/index-CqKRudFU.js` sha256 `7d5a7fcf6334e5851d22bdc6bb3345efafdf68a770c8f668a51bdf06b0ee5bad`（236355 B / gzip 73029）、`assets/index-C19EqQyq.css` sha256 `67da144cbfa76be2a51eff31683da26b7e4a0773ddf00ee4af36a460f8f70c63`（12746 B / gzip 2374）、`index.html` sha256 `f2153cebfcea04638c80072708d3e410ec6478d8f0674fd43f60285a8f7939de`（457 B / gzip 329）。与 QA 轮 `checkDist.log` 逐字一致 ⇒ QA 轮后无漂移。预算：首屏 JS 73029 B gzip ≤ 200 KiB、总 75403 B gzip ≤ 350 KiB，达标。2026-11-09 复跑 `npm run verify`（轮 `20261109T040313Z`）overallRc=0、48/48 场景、5/5 断言、capture 14 面逐张目视，dist 三文件 sha256 与上逐字相同 ⇒ **截至该历史轮**冻结树无漂移（`artifacts/20261109T040313Z-verify/VALIDATION-round.md`）。

> 每任务树快照（task-N-head.sha256）为该任务关闭时的历史基线；broad-fix 轮（#73）在 task-15 之后改了 src/e2e，故历史树不能代表当前最终修复版。当前最终修复版以 §0/§6 的发布 manifest、发布状态与公网验收为准。历史快照校验命令（自己接住退出码，从项目根跑，清单为 `./` 相对路径）：`sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-N-head.sha256; ec=$?; echo "RC=$ec"; exit $ec`

---

## 2. 历史工具使用举证（superpowers 工作流，早期实调记录）

| 工具 / 工作流 | 用途 | 本轮调用证据（实测） | 状态 |
|---|---|---|---|
| `subagent-driven-development` | 控制器派发实施子代理、一任务一评审 | ledger progress.md 派发段；task-1…15 brief/report/review 三件套齐全；每任务独立评审 + 修复轮 | 已调 |
| `test-driven-development` | 先写复现/无效输入测试再实现 | `task-3-red.txt`→`task-3-green.txt`；`task-8-fix-1-reducer-red.txt`→`-green.txt`；`task-8-fix-1-browser-red.txt`→`-green.txt`（RED/GREEN 分文件落盘） | 已调 |
| `systematic-debugging` | 遇 bug/失败先定位根因再修 | `task-11-controller-worksheet.md`（drift check→fresh gates→file:line 核实，先测量后修）；ledger broad 复审 runaway→bounded 重派恢复段 | 已调 |
| `verification-before-completion` | 宣称完成前重跑命令并贴输出 | manifest `20261107T135047Z-verify/manifest.json` overallRc 0 + 每步 rc 0；14:18 UTC verify-dist 复验 rc 0 | 已调 |
| `rendered-artifact-visual-verification` | 渲染产物逐张截图目视验收 | `artifacts/20261113T144704Z-e2e/capture/` 20 面（10 face × 1440/390，含暗色与命令面板）；历史记录中的逐张 Read 不构成当前会话目视证据；`capture-manifest.json` domProbe scrollWidth==clientWidth；VALIDATION-round.md §3 目视表 | 已调 |

配套项目 Skill（由控制器经官方 `skill-creator` 创建，按名引用，正文现读 `.qoder/skills/`）：
- `studyhack-qa`：现读明确发布目录并核对 action/entry；当前发布轮 949/949、216/216×22。
- `studyhack-release`：当前 action `d45b463b-9aeb-4f67-b8c1-4f94daac12cd`，匿名 headed 公网资产、亮点页滚动与完整主流程/真实导出/排除后追新已执行；T15/B9/11-26/Bf 验收仅历史。

当前实调状态：发布前闸 PASS；当前公网拖拽 16/16、资源身份与完整主流程/补验 PASS；当前版 58 帧、专门彩排/录像与离线包未重出。历史 T15 58 帧逐张 Read、PDF 与负控通过、71 文件离线包只作历史。

---

## 3. 历史恢复模式举证（代理失败 → 控制器实测 → 续跑）

| 阶段 | 动作 | 本轮证据（实测） |
|---|---|---|
| 例 A·1. 代理失败 | Task 11 前代理基础设施失败，不吞错 | ledger Task 11 恢复段；`task-11-controller-worksheet.md` 触发条件 |
| 例 A·2. 控制器实测 | 控制器亲自重跑取真实 rc，定位 partial=RED 脚手架 + 未运行 e2e | `task-11-controller-worksheet.md`（8 步：drift→fresh gates→指纹→目视→file:line→评审→修复→快照） |
| 例 A·3. done/remaining 映射 | 明确已完成 vs 待完成，保留有效 RED 脚手架不重置 | ledger done/remaining 段；新 brief 载重映射 |
| 例 A·4. 新代理续跑 | 以 BASE 快照派全新代理续做 remaining | `task-11-report.md` + `task-11-head.sha256`（关闭快照） |
| 例 B·1. 复审 runaway | broad 复审代理开放式"trace every consumer" runaway（~30min/4.78M tokens/49 工具，基础设施失败无报告） | ledger #73 恢复段 |
| 例 B·2. bounded 重派 | 改派**有界**只读复审（精确行锚 + 增量报告契约 + ~15 工具上限 + override） | `broad-fix-rereview-brief.md`（有界简报） |
| 例 B·3. 续跑完成 | 新代理 ~4.5min/26 工具返回 **APPROVED 0/0/0**，报告落盘并控制器 Read 核实 | `broad-fix-rereview.md`（VERDICT: APPROVED） |

恢复链本轮判定：**已触发并续跑完成（两例）**。沉淀：Agent 无 resume ⇒ 失败恢复模式（实测落盘→done/remaining 映射→全新代理续跑、保留 RED 脚手架）已入记忆 `feedback-agent-failure-recovery.md`；开放式复审 brief 会 runaway ⇒ 有界行锚 + 工具上限 + 增量报告（ledger #73 lesson）。

---

## 4. 证据真实性自检（2026-11-30 当前轮）

- [x] 当前引用均指向现读产物：当前 normalize publish receipt、release fingerprint/identity、亮点页滚动专项、两份完整业务 evidence 与当前 verify。
- [x] 当前亮点页滚动 RED/GREEN 分开：RED `wheelDelta=0`，GREEN `wheelDelta=344`；8 sections、3/3 图、返回可用、errors=[]。
- [x] 当前主流程与补验分运行：示例、真实检索、真实比较、示例导出、刷新、追新、并发比较、真实结果导出与排除后追新均有当前原始回执；历史 T15 业务结果不并入当前 action。
- [x] 当前两轮真实检索均如实标 `degraded` / `data_integrity=partial`，披露 OpenAlex 未返回；没有把降级结果写成全源完整通过。
- [x] 当前两轮真实比较与导出均从原始 Function 回执、CSV 和项目包重算为 10/16、未知 6；无连续原文证据的格为 `未知`，未为填格率削弱 `validateCell`。
- [x] 未编造排名、官方权重或社会效益；所有数字均有取数命令或原始产物。
- [x] 本地 e2e 不调用真实模型；真实模型调用只发生在授权公网验收与后续预注册实验。
- [x] 机器像素/DOM 检查与用户人工目视签收分开，不代填用户 verdict。
- [x] 当前 429 源同版本地生产路由负控：基线 RC=0、把 `quota_exhausted→429` 植入为 200 后 RC=1、按原字节还原后 RC=0，源码 SHA 前后一致；未耗尽公网共享配额，不冒充公网真实配额耗尽验收。
- [x] 当前材料门六臂真实落点负控均由同一 verifier RC=1 并命中精确判定，6/6 原字节＋SHA 还原后 FINAL_GREEN RC=0；首轮边界负控被旧正则放过，失败轮保留，收紧判据后重跑通过。证据：`artifacts/20261129T224104Z-public-resize/negative-controls.json`、`negative-controls-red.log`、`negative-controls-green.log`。

当前自检结论：**当前本地工程证据、当前亮点页滚动专项与完整公网主流程/补验通过；429 源同版本地生产路由负控通过**。当前版 58 帧人工签收、专门彩排/录像、数据库故障路径、Phase 0 全量、当前 G1 A/B 与用户动作未闭，不宣称整个目标完成。

---

## 5. 当前待签收材料与历史对照

- **当前 18 张公网验收截图**：5 张亮点页专项图位于 `artifacts/20261130T155000Z-highlights/`；完整主流程 8 张位于 `artifacts/cloud/20261130T090950Z/`；补验 4 张位于 `artifacts/cloud/20261130T091423Z/`。均已逐张 Read；agent 目视不代替用户 verdict。
- **当前 14 张公开配图**：`public/shots/`＝10 张 T15 历史 UI＋4 张更早真实课题；当前公网字节与 dist 一致，但内容轮次不是当前 action。当前公开资产指纹见 `artifacts/20261130T155000Z-highlights/public-fingerprint.json`。
- **当前版 58 帧/彩排/录像/离线包**：均未重出。历史 T15 58 帧包为 `artifacts/20261129T125940Z-v5-t15-signoff/`，acceptance 8＋capture 40＋post 10；frameSetSha256 `1550dc606b9c34ff35fca8d33609dc0af4edb9d0d41a4912ae320108c9b7ff22`；PDF 7208001 B、SHA `ca0bad93ecdb3fc808bd7943698abd2c744ec21eec5652f70e09aa7217592c1e`；58/58 页 PASS，pending 篡改负控 RC=1。不得把 11-26 的 52 帧或 Bf 的 53 帧改名为当前包。
- **历史 T15 离线包**：71 文件位于 `artifacts/20261129T125940Z-v5-t15-signoff/roadshow-pack/`，manifest 校验 RC=0、dist 与 T15 一致；Function 为当时工作树而非发布时快照。T15 专门机器彩排/录像未重出；人工口播秒表彩排×3、离线回退仍待用户执行。
- **历史 T15 pending freeze**：`artifacts/20261129T125940Z-v5-t15-signoff/freeze/freeze-manifest.json` 为 `FREEZE_READY=BLOCKED`、`FREEZE_RC=1`，原因是 58 帧人工 verdict 全 pending；不伪造 approved，也不是当前版 freeze。
- **当前发布源码快照**：本次未捕获发布前精确源码快照；dist 与公网资源身份已核，但不能宣称云端 Function 源码逐字节身份。
- **历史 11-26 52 帧包**：`artifacts/20261125T213148Z-b16-final/`，acceptance 6＋capture 34＋post 12；frameSetSha256 `e8adbfae7c5e619b3bc622b03b6e4d9c459b97005b22a3423bbf5bc83129fd04`；PDF 7174916 B、SHA `5cdf85f564b049d12c3109d548d4b3778016c6912240304b3e574f58bf78d9a3`、52/52 页；pending freeze BLOCKED。
- **历史 11-26 彩排/录像/离线包**：`artifacts/20261125T212606Z-rehearsal/rehearsal.json` 3/3、14641/15030/15281 ms、5/8；`artifacts/demo-video-20261125T213141Z/` 91.96 s、6/8、导出 21142 B；`artifacts/roadshow-pack-20261125T214149Z/` 61 文件、8/8。均不替代当前运行。
- **历史 Bf 53 帧/彩排/视频/离线包**：`artifacts/cloud/20261124T092300Z-visual-signoff/`、`artifacts/20261124T014534Z-rehearsal/`、`artifacts/demo-video-20261124T020050Z/`、`artifacts/roadshow-pack-20261124T092242Z/`；frameSet `74fcb1e079df735f8d1926c0c91a7664e119d9785ccd19f332db7ad2f4eb918f` 不属于当前版。

## 6. 当前指纹、取数命令与未验证项

**当前发布身份**：`APP_VERSION=0.2.1-roadshow`；入口 /assets/index-Bi4MwXxQ.js（432380 B，SHA 757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927），action d45b463b-9aeb-4f67-b8c1-4f94daac12cd／publish operation 01a22baa-6fe7-77f5-8b2d-b985a0ab214b；949/949（86 文件）、Deno 9/9、216/216×22、断言 5/5、capture 40；首屏 JS 133167 B gzip、总 147892 B gzip，dist 21；published/public/committed/active。

**当前发布前闸**：`artifacts/20261130T083804Z-verify/manifest.json` overallRc=0；949/949（86 文件）、Deno 9/9、e2e 216/216×22、断言 5/5、capture 40。最终复跑 `artifacts/20261130T092907Z-verify/manifest.json` 亦 overallRc=0；其重新生成的本地产物未发布，当前线上身份不变。发布后另有五轮 overallRc=0：`artifacts/20261130T150412Z-verify/manifest.json`、composer 帧时序修复后 `artifacts/20261130T175213Z-verify/manifest.json`、截图证据时序批＋a11y 焦点圈定后 `artifacts/20261130T184700Z-verify/manifest.json`、二批改造＋卫生门后 `artifacts/20261130T192307Z-verify/manifest.json`、settle 口径修正后 `artifacts/20261130T194740Z-verify/manifest.json`（六步 `test/deno-contract/typecheck/build/checkDist/run-all` 全 0、216/216、capture PASS）；这几轮只动测试仪器与本地无障碍修复，均未发布，线上入口仍是 `index-Bi4MwXxQ.js`。

**当前公网资源与验收**：`artifacts/20261130T155000Z-highlights/public-fingerprint.json` 证明当前线上入口与本地 dist 逐字节一致；`result.json` 为当前 action 的未登录 headed 亮点页专项 PASS（8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]）。完整主流程与补验见 `artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json`。

```bash
node -e 'const x=require("./artifacts/20261130T155000Z-highlights/release-receipt.json");console.log(JSON.stringify(x,null,2))'
node -e 'const x=require("./artifacts/20261130T155000Z-highlights/public-fingerprint.json");console.log(JSON.stringify(x,null,2))'
node -e 'const x=require("./artifacts/20261130T083804Z-verify/manifest.json");console.log(JSON.stringify({rc:x.overallRc,steps:x.steps.map(s=>[s.name,s.rc]),e2e:[x.e2e.totalPassed,x.e2e.totalScenarios,x.e2e.suites.length]},null,2))'
node -e 'const x=require("./artifacts/20261130T155000Z-highlights/result.json");console.log(JSON.stringify({status:x.status,sections:x.sections,images:x.images,wheelDelta:x.wheelDelta,errors:x.errors},null,2))'
node -e 'const x=require("./artifacts/cloud/20261130T090950Z/evidence.json");console.log(JSON.stringify({stamp:x.stamp,base:x.base,steps:x.steps,console:x.console,requestFailures:x.requestFailures},null,2))'
node -e 'const x=require("./artifacts/cloud/20261130T091423Z/evidence.json");console.log(JSON.stringify({stamp:x.stamp,base:x.base,steps:x.steps,console:x.console,requestFailures:x.requestFailures},null,2))'
node -e 'const fs=require("node:fs");for(const d of ["20261130T090950Z","20261130T091423Z"]){const x=require(`./artifacts/cloud/${d}/evidence.json`);const m=x.functionCalls.find(c=>c.url.endsWith("/compare")&&c.body.matrix?.total===16)?.body.matrix;const cells=m?.rows.flatMap(r=>Object.values(r.cells))??[];console.log(d,{rows:m?.rows.length,columns:m?.columns.length,total:m?.total,filled:m?.filled,unknown:m?.unknown,recomputedUnknown:cells.filter(c=>c.value==="未知").length,evidenceMissing:cells.filter(c=>c.value!=="未知"&&!c.evidence?.trim()).length})}'
node -e 'const fs=require("node:fs");const p=require("./artifacts/cloud/20261130T091423Z/real-project-package.json");const m=Object.values(p.payload.project.matrixCache)[0];const csv=fs.readFileSync("./artifacts/cloud/20261130T091423Z/real-matrix.csv","utf8");console.log({packageKind:p.kind,packageSha256:p.sha256,rows:m.rows.length,filled:m.filled,unknown:m.unknown,csvUnknown:(csv.match(/未知/g)||[]).length})'
node -e 'const x=require("./artifacts/prompt-evolve-20261130T121518Z/result.json");console.log(JSON.stringify({status:x.status,provider:x.provider,results:x.results,winner:x.winner},null,2))'
node -e 'const x=require("./artifacts/model-diagnosis-ledger.json");const ts=Object.values(x.tasks);const attempts=ts.flatMap(t=>t.attempts);console.log(JSON.stringify({completed:ts.filter(t=>t.status==="completed").length,failed:ts.filter(t=>t.status==="failed").length,days:[...new Set(attempts.filter(a=>a.status==="completed").map(a=>a.day))]},null,2))'
```

**仍未验证 / 未闭**：

- 数据库故障路径未复验；健康接口 `quotaRemaining` 是共享读数，不是负控。
- 429 已完成源同版本地生产路由负控；**未耗尽共享公网配额，不是公网真实配额耗尽验收**。
- 当前版 58 帧、专门彩排/录像与离线包未重出；历史 T15 58 帧人工 verdict 全 pending，不能代替当前版签收。
- 人工口播秒表彩排×3、离线回退、5 名学生邀测仍待用户执行；认证/作者/发帖已留痕。
- 真实 provider CORS 与自定义 Key 未公网调用。
- T14 第二回退臂 COMPLETE：`glm-4-flash` 3 次比较，三变体均 5/8、macroPrecision=1.000，winner=base、未采纳；无运行时 RSI，结论不外推生产模型。
- Phase 0 PARTIAL 16/144、12 failed；`glm-4-flash` 已有成功，`glm-4-plus` 多轮 `upstream_rate_limited`；尚未完成两臂各两遍，因此不出主结论。最新证据 `artifacts/20261130T161018Z-model-diagnosis/summary.md`。
- RepoWiki：正确仓库 `yanban-studyhack` 已注册进 Qoder CN 工作区并打开 RepoWiki 视图。升级前只读 preflight 为 `admission.status=blocked`、`reason=planRestricted`（账户 `personal_standard`、加购剩余 21 credits）。账户升级后（`personal_professional`、加购 7900/已用 715/剩余 7185）`planRestricted` 消失，同一 target 的 preflight 经两轮共 105 次轮询持续 `indexing`，2026-12-01 19:07:06Z 转 `admission.status=ready`（fileCount 1404）；19:08Z `knowledge.operation.start`（`domain=wiki`、`intent=generate`）返回 `disposition=accepted`（operationId `0f4c1f2a-6d3b-4e59-9a2f-1c7b8d9e0a11`、`runIds.wiki=c01141a9-…`）；排队 52 分 14 秒后于 20:00:53Z admitted。就绪态是 `ready` 而非 `allowed`，`indexing` 期间会被 `indexingInProgress` 拒，未抢跑。
- RepoWiki 生成结果**运行侧与读取侧不一致，按实测双方登记**：运行记录 `status=succeeded`、`outcome=done/full`、20:00:56Z→20:02:29Z（93398ms）、executions=5、`knowledge.page.completed=5`、工具调用 63 次含 **2 次失败**、credits=0；而 `list_wiki(project_path=…\code\yanban-studyhack)` 默认语言与 `zh` 各读一次仍 `wiki_not_generated`。同一时刻 `list_wiki(project_path=D:\AIC智能体互联)` 返回 12 个顶层条目的完整目录（含 `/系统架构设计` 5 项、`/核心组件` 7 项，逐页 336–768 行）。旁证：yanban 分区文件时间戳停在 19:01Z（db 4096B，运行期未碰），工作区 `wiki.v1.db-wal` 写在 20:04Z。⇒ **不写「StudyHack 的 RepoWiki 已生成」**，写「生成成功产出 5 页；工作区寻址可读、子项目寻址未生成」，两种成因无证据区分；复算命令 `node artifacts/20261130T161200Z-repowiki/probe-list-wiki.mjs`，详情 `EVIDENCE-5.md`、`op-start-result-1.json`。
- Sites 白名单：申请已提交（回执 `artifacts/20261130T175000Z-sites-whitelist/receipt.json`）；12-01 现读未登录 `curl` 入口页/JS/CSS 全 `http=200`、无重定向，入口 JS sha256 `757d22c3…` 与发布身份逐字相等 ⇒ 公网可达为实测，但“次数限制已解除”的平台读数仍未观测到，不写已开通。证据 `artifacts/20261130T173100Z-sites-whitelist-result/`。
- G1 历史 P1/P2/P3 PASS、flag on、P4 call2 增量未知；当前 v3/abstract-only A/B 未闭，旧质量实验引用必须附完整表。

---

## 7. 历史发布身份（只作过程证据）

- **2026-11-29 T15**：入口 `/assets/index-BOz3e-sa.js`，CSS `/assets/index-BA8NojHR.css`，action `96c230e6-91b2-4ff7-b03e-0808c05cc875`，publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`；889/889、215/215×22、121800/134794 B gzip。`artifacts/cloud/20261129T125434Z/evidence.json` 主流程与 `artifacts/cloud/20261129T132120Z/evidence.json` 补验、`artifacts/20261129T125940Z-v5-t15-signoff/` 58 帧/71 文件离线包只对应 T15。
- **2026-11-29 pre-grip 画布发布**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`，publish operation `01a22961-443e-7deb-aeae-b502bc032682`；入口 `/assets/index-DxsVdVew.js`。1/3 上限公式有效，但分隔线命中区过窄；当前 44px 命中区修复后取代。

- **2026-11-29 D4 故障与恢复**：`artifacts/cloud/20261129T101700Z/evidence.json` 为 Function 缺 `bundle.eszip` 的失败轮；恢复探针 `artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与全流程 `artifacts/cloud/20261129T125434Z/evidence.json` 证明运行恢复。恢复轮为 degraded/partial。
- **2026-11-29 B9**：入口 `/assets/index-B9PV6lrU.js`，action `259940b4-0242-4b72-a7e9-f8622ccaf49b`，publish operation `01a22690-047a-74f2-86f0-1ac594873326`；878/878、215/215×22、120977/133944 B gzip。`artifacts/cloud/20261129T091028Z/evidence.json` 的 12 篇、5/16、3 并发只对应 B9。
- **2026-11-26**：入口 `/assets/index-CBIGiyax.js`，SHA `06863837d484422bd5b354be76e312a4b0f73f567271b12b75b6f00204ec77f6`；action `b7db14da-b99d-40f1-b86f-f646c40cb5cf`，publish operation `01a21491-2a8e-7250-bd29-509f73224244`；发布闸 762/762、工具后闸 769/769、e2e 160/160×14，105428/115668 B gzip。
- **Bf**：入口 `/assets/index-BfUIrr7C.js`，SHA `b3742445ffaa29abebce6acd1e3baa62286d1c44d256dcaab6e85171093ac97b`；action `6a0350f4-15b5-4db9-98dc-0d12b59e16bf`，publish operation `01a20cd7-617e-77e9-9f1a-1d5c989c7716`；`artifacts/20261124T090923Z-verify/manifest.json` 672/672、113/113×12、99714/108588 B gzip。
- **更早**：`20261123T193800Z-release-final/`、`20261123T193134Z-verify/`、`20261123T194000Z-v5-final-acceptance/`、`20261123T163328Z-v5-b3/freeze/` 均为历史身份。

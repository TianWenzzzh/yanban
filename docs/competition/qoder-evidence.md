# Qoder 过程举证 — 冻结绿轮 20261107T135047Z（competition / qoder-evidence）

本文件由可复用模板填成**本轮真实举证**：链接位与读数均现读核实存在的文件与实测结论；无证据的格子写 `未验证`，示例与真实结果明确标识。下一轮可照此骨架重填（模板结构保留）。

**硬约束（项目记忆）：不编造数字 / 排名；排行榜数字不作社会效益证据。** 赛事结果不可承诺，本举证只证真实问题、核心流程、体验与 Qoder 过程，不虚构官方权重。

项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库，禁止 git 命令；举证靠不可变快照哈希 + 台账，而非 commit）。

本轮基准：本地冻结绿树，QA 轮 `artifacts/20261107T135047Z-verify/`（PASS）。云端发布 / 学生验证 **未验证**（云读态持续 `sites_request_failed`，🛑C 已授权但被阻；见 §5）。

---

## 0. 竞赛要求的 ≥5 类证据映射（现读核实）

| 竞赛类别 | 本轮真实证据（现读存在） | 状态 |
|---|---|---|
| ① 计划 | `docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（17 任务）、`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`、`.superpowers/sdd/2026-11-06-studyhack-workbench/short-term-plan-2026-11-07.md` | 实测存在 |
| ② 失败测试（RED） | `task-3-red.txt`、`task-8-fix-1-reducer-red.txt`、`task-8-fix-1-browser-red.txt`、`task-8-fix-1-browser-red-important.txt`（均在 SDD 目录） | 实测存在 |
| ③ 调试（根因→修复） | `task-11-controller-worksheet.md`、`task-15-controller-worksheet.md`；ledger 恢复段（代理基础设施失败→控制器实测→续跑；broad 复审 runaway→bounded 重派） | 实测存在 |
| ④ 浏览器 QA | `artifacts/20261113T144704Z-e2e/capture/`（20 面截图含暗色与命令面板，控制器逐张 Read）、各 suite `browser-evidence.json`、`artifacts/20261113T144704Z-verify/VALIDATION-round.md` §4 | 实测存在 |
| ④+ OSS 批新轮 | `artifacts/20261113T194910Z-e2e/`（72/72、5 断言、28 面含核对面板/筛选计数/故事线/对照演示）、`artifacts/20261113T191541Z-attribution/report.json`、`artifacts/20261113T183629Z-span-impact/`；增补见 `oss-batch-addendum.md` | 实测存在（本地；服务端停发布闸） |
| ⑤ Sites 发布 | 云资源闸门 🛑A/🛑B 已执行+核实（Site/Functions/DB + 迁移）；**公开发布 🛑D 未授权未执行**，云读态 `sites_request_failed`（官方回复 #2 确认**账号不一致**：站点属另一账号、当前账号读不到 ⇒ 非云端故障、不需等云恢复；已提交官方反馈并获两次回复） | **未验证**（待切换回原账号或重建发布 + 🛑D/E 授权） |

> ①–④ 为本地真实过程证据；⑤ 云端发布臂如实标未验证，不拿本地绿冒充公网验收。

---

## 1. SDD 台账 / 简报 / 报告 / 快照 / 评审包链接位（现读确认存在）

所有过程证据落在 `.superpowers/sdd/2026-11-06-studyhack-workbench/`。本轮真实文件（ls 现读）：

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

**当前冻结产物不可变指纹（现读复验，14:18 UTC）**：`node scripts/verify-dist.mjs` → `VERIFY_DIST_RC=0`，`artifacts/verify-dist-recheck-20261107T1418.log`：`ok:true / failures:[]`，3 文件——`assets/index-CqKRudFU.js` sha256 `7d5a7fcf6334e5851d22bdc6bb3345efafdf68a770c8f668a51bdf06b0ee5bad`（236355 B / gzip 73029）、`assets/index-C19EqQyq.css` sha256 `67da144cbfa76be2a51eff31683da26b7e4a0773ddf00ee4af36a460f8f70c63`（12746 B / gzip 2374）、`index.html` sha256 `f2153cebfcea04638c80072708d3e410ec6478d8f0674fd43f60285a8f7939de`（457 B / gzip 329）。与 QA 轮 `checkDist.log` 逐字一致 ⇒ QA 轮后无漂移。预算：首屏 JS 73029 B gzip ≤ 200 KiB、总 75403 B gzip ≤ 350 KiB，达标。2026-11-09 复跑 `npm run verify`（轮 `20261109T040313Z`）overallRc=0、48/48 场景、5/5 断言、capture 14 面逐张目视，dist 三文件 sha256 与上逐字相同 ⇒ 冻结树至今无漂移（`artifacts/20261109T040313Z-verify/VALIDATION-round.md`）。

> 每任务树快照（task-N-head.sha256）为该任务关闭时的历史基线；broad-fix 轮（#73）在 task-15 之后改了 src/e2e，故当前树以 verify manifest + 上述 dist 指纹背书，不以 task-15-head 当当前树。历史快照校验命令（自己接住退出码，从项目根跑，清单为 `./` 相对路径）：`sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-N-head.sha256; ec=$?; echo "RC=$ec"; exit $ec`

---

## 2. 工具使用举证（superpowers 工作流，逐条本轮实调）

| 工具 / 工作流 | 用途 | 本轮调用证据（实测） | 状态 |
|---|---|---|---|
| `subagent-driven-development` | 控制器派发实施子代理、一任务一评审 | ledger progress.md 派发段；task-1…15 brief/report/review 三件套齐全；每任务独立评审 + 修复轮 | 已调 |
| `test-driven-development` | 先写复现/无效输入测试再实现 | `task-3-red.txt`→`task-3-green.txt`；`task-8-fix-1-reducer-red.txt`→`-green.txt`；`task-8-fix-1-browser-red.txt`→`-green.txt`（RED/GREEN 分文件落盘） | 已调 |
| `systematic-debugging` | 遇 bug/失败先定位根因再修 | `task-11-controller-worksheet.md`（drift check→fresh gates→file:line 核实，先测量后修）；ledger broad 复审 runaway→bounded 重派恢复段 | 已调 |
| `verification-before-completion` | 宣称完成前重跑命令并贴输出 | manifest `20261107T135047Z-verify/manifest.json` overallRc 0 + 每步 rc 0；14:18 UTC verify-dist 复验 rc 0 | 已调 |
| `rendered-artifact-visual-verification` | 渲染产物逐张截图目视验收 | `artifacts/20261113T144704Z-e2e/capture/` 20 面（10 face × 1440/390，含暗色与命令面板）控制器逐张 Read；`capture-manifest.json` domProbe scrollWidth==clientWidth；VALIDATION-round.md §3 目视表 | 已调 |

配套项目 Skill（由控制器经官方 `skill-creator` 创建，按名引用，正文现读 `.qoder/skills/`）：
- `studyhack-qa`：现读 `functions/config.ts` 的 `APP_VERSION` → 跑 `npm run verify` 取真实 rc → 逐张 Read 截图 → Deno/云端记为未验证 → **拒绝把 HTTP 200 当功能通过** → 不发布。**本轮已实调**：QA 轮 20261107T135047Z 判 **PASS（local）**，落 `VALIDATION-round.md`；2026-11-09 再次实调复跑，轮 `20261109T040313Z` 同判 **PASS（local）**、指纹不变。
- `studyhack-release`：固定顺序 QA 全绿 → 比对 dist manifest → **请求云操作/发布授权（停下问）** → sites-hosting → 未登录浏览器主流程 → 保存版本+截图；QCA/PAT、Secret、数据库迁移各自独立确认。**本轮已实调至闸门**：🛑A 云资源创建、🛑B 迁移 apply 已执行+核实；🛑C 已授权但被云读态阻；🛑D/E 未授权未执行。

本轮实调状态：studyhack-qa **已实调（PASS local）**；studyhack-release **已实调（闸门 A/B 执行，C 被阻，D/E 待授权）**。

---

## 3. 恢复模式举证（代理失败 → 控制器实测 → 续跑，本轮真实触发两例）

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

## 4. 证据真实性自检（本轮必过）

- [x] 所有引用的文件路径本轮 `ls` / Read 确认存在（SDD 目录 ls + dist 复验 log + manifest + capture 现读；无悬空链接）。
- [x] 示例快照与真实结果分别明确标识（产品内示例标"冻结示例"；本举证 §0 ⑤ 云发布标未验证，未把本地绿描述成公网实时结果）。
- [x] 无证据 / 证据非连续原文 / 含伪造数字专名的格子均为 `未知`（产品 matrix.ts validateCell + EvidenceDrawer.highlight 强制；run-all-summary 断言 2 示例零模型、断言 3 导出可解析核实）。
- [x] 未编造任何数字、排名、官方权重或社会效益结论（指纹/rc/计数均现读产物；云发布/学生验证如实标未验证）。
- [x] 排行榜数字（若有）仅作赛事过程记录，**不作社会效益证据**（本轮未引用任何排行榜数字）。
- [x] 实测项附命令 + 退出码 + 原始输出路径（verify-dist rc 0 + log；manifest overallRc 0）；推断项写明依据；未验证项写明原因（§5）。

本轮自检结论：**通过（本地过程证据）**；遗留未验证项见 §5，待切换回原账号或重建发布 + 用户授权后补。

---

## 5. 未验证项（如实陈述，待用户动作 / 切换账号或重建发布）

- [x] **Sites 公开发布（竞赛类别⑤）**：🛑A–🛑E 逐项授权执行完毕。账号不一致根因经官方回复 #2 确认后切回创建号、读态恢复；🛑C prepare + 用户本人 Sites Settings 输入 GLM_API_KEY；🛑D 发布+公开（含示例入口与网关路由修复）；limit-2 云端负控 3 并发 = [200,429,429] 且 `model_call_started`=2；🛑E 恢复 60 + 费用证据（用户确认 worst-case ≤¥8.4/天）。公网**未登录**三主流程实测通过。证据：`artifacts/cloud/20261113T094906Z/`、`artifacts/cloud/20261113T103515Z/`、`artifacts/cloud/20261113T101129Z-cost/COST-evidence.md`；发布 op `01a1d479-5b28-7a0b-8b15-5047516009d8`。
- **Deno / edge-Function 运行时兼容性**：本机无 Deno，保留到授权云环境验证。
- **云配额 fail-closed 实测**：本地负控已绿（handler.ts:169-174 + quota-store.ts:57,63）；云端 limit-2 并发负控（数 get_function_logs `yanban_model model_call_started` ≤2）待 🛑D 发布后实测。
- **五名学生验证（🛑F）**：须用户邀请 5 名有真实课题的学生，依赖公网版；本轮无真实学生记录，标未验证。
- **旧质量实验对照表**：若引用须附 G1/G2/GA/GB/GC/GD 完整表（n=36、每组 n=6、实验日期、最低分）；本轮未引用旧实验数字，不将其当参赛版性能结果。
- **论坛发帖（🛑G）/ 大学生认证**：须用户单独授权 / 本人动作，本轮未执行。
- **冻结轮（2026-11-24，v0.2.0-roadshow）现读＋取数命令**：`npm run verify` → `artifacts/20261123T163513Z-verify/manifest.json` overallRc=0（六步 rc 全 0：vitest 522/522／Deno 契约 9/9／typecheck／build／checkDist 入口 JS 97030 B＋dist 总量 104791 B gzip／e2e 94/94×10 套件＋5 编排断言＋34 面目视页）；发布动作 `f2025112-4114-4a7b-9c31-8e6d0a4b2f17`、发布操作 `01a20948-5146-7dcb-9d10-279084ffbfe0`（public，入口 `assets/index-dSO8Xvsh.js` sha256 `8420f9c4…`，与本地 `dist` 逐字节一致）；公网未登录 headed 验收 RC=0（`artifacts/cloud/20261123T164127Z-v5-freeze-acceptance/`：真实检索→排除理由经重搜取回→2 篇真实比较填 4/8（未知 4）→逐格证据→Markdown 导出 21244 B 六项内容检查全过→重开恢复→手动追新；0 console error/0 失败请求）；凭据 smoke 5/5（`node scripts/public-smoke.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/`）；彩排×3 机器墙钟 F1≈1.0–1.1 s／F2≈9.7–10.6 s／F3≈3.0–5.7 s、合计 13.8–17.3 s 全过（`node dev/rehearsal-timing.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/ 3`，`artifacts/20261123T164226Z-rehearsal/`）；离线包 `artifacts/roadshow-pack-20261123T164149Z/`（58/58 sha256 OK）；证据包 `artifacts/evidence-pack-20261123T164150Z.zip` sha256 `b6b01f34…`（`npm run evidence-pack`）；演示视频 `artifacts/demo-video-20261123T164355Z/demo.mp4`（基址＝现役冻结版）；冻结凭据 `artifacts/20261123T163328Z-v5-b3/freeze/`。**诚实缺口**：agent 图像通道对 PNG/JPEG 无可见像素（纯色正对照自证）⇒ 逐帧目视签收由人工完成（签收页 `artifacts/20261123T163328Z-v5-b3/visual-signoff/signoff.html`），人工秒表彩排未实测。
- **v5 轮（2026-11-14）现读＋取数命令**：e2e **92/92**×10 套件＋5 编排断言＋capture 34 面（`artifacts/20261114T044301Z-e2e/run-all-summary.json`；取数 `node scripts/verify.mjs`）；checkDist initial JS 95266 B / total 103027 B gzip、12 files（`node scripts/verify-dist.mjs`）；T17 W1 引文探索单元 13+9+7+5、e2e 3/3（`node node_modules/vitest/vitest.mjs run tests/citations.test.ts tests/citations-provider.test.ts tests/handler-citations.test.ts tests/citations-reducer.test.ts`、`HEADED=1 node e2e/citations.mjs`）；公网未登录 headed 验收 run1/run2 RC=0、引文真实 OpenAlex rows=12 top 被引 2096（`HEADED=1 node dev/cloud-acceptance2.mjs`，`artifacts/cloud/20261114T045122Z/`）；彩排×3 agent 墙钟 sample 1.464/1.455/1.477 s（`HEADED=1 node dev/cloud-timing.mjs` ×3，`artifacts/cloud/20261114T0453{28,49}Z-timing/`、`…045414Z-timing/`）；证据包 `artifacts/evidence-pack-20261114T045341Z.zip` sha256 `f7c2db2c9c36ff7d7fe1fcc5dbc836cb388d89cb21178564204be307aef80fbe`（`npm run evidence-pack`）；发布 op `01a1d863-1e33-7948-8e58-d673ac3d441c`（public）。
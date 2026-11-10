# Qoder 过程举证模板（competition / qoder-evidence）

本文件是**可复用过程举证模板**，不是已完成的举证报告。每轮把 `<...>` 链接位 / 读数填成真实存在的文件与实测结论；无证据的格子写 `未知`，示例与真实结果必须明确标识。

**硬约束（项目记忆）：不编造数字 / 排名；排行榜数字不作社会效益证据。** 赛事结果不可承诺，本模板只举证真实问题、核心流程、体验与 Qoder 过程，不虚构官方权重。

项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库，禁止 git 命令；举证靠不可变快照哈希 + 台账，而非 commit）。

---

## 1. SDD 台账 / 简报 / 报告 / 快照 / 评审包链接位

所有过程证据落在 `.superpowers/sdd/2026-11-06-studyhack-workbench/`（现读该目录确认文件名，勿凭记忆）。下表为链接位模板，`N` 替换为真实任务号：

| 证据类型 | 路径模式（现读确认存在） | 本轮引用 |
|---|---|---|
| 计划 | `docs/superpowers/plans/2026-11-06-studyhack-workbench.md` | `<行号 / 任务段>` |
| 规格 | `docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md` | `<章节>` |
| SDD 台账 | `.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md` | `<本轮追加段>` |
| 任务简报 | `.superpowers/sdd/2026-11-06-studyhack-workbench/task-N-brief.md` | `<真实文件名>` |
| 任务报告 | `.superpowers/sdd/2026-11-06-studyhack-workbench/task-N-report.md` | `<真实文件名>` |
| 快照清单（BASE/HEAD） | `.superpowers/sdd/2026-11-06-studyhack-workbench/task-N-head.sha256` | `<真实文件名 + 校验 rc>` |
| 评审包（diff） | `.superpowers/sdd/2026-11-06-studyhack-workbench/task-N-review-package.diff` | `<真实文件名>` |
| 评审记录 | `.superpowers/sdd/2026-11-06-studyhack-workbench/task-N-review.md` | `<真实文件名>` |
| 完成审计 | `.superpowers/sdd/2026-11-06-studyhack-workbench/goal-completion-audit.md` | `<本轮段>` |

**真实存在的示例（仅示范命名形态，内容属该轮）：** `task-13-head.sha256`、`task-13-report.md`、`task-13-review-package.diff`、`task-14-brief.md`。引用前 `ls` 确认本轮文件确已生成。

快照校验命令（自己接住退出码，不信管道尾 rc）：
```
sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-N-head.sha256; ec=$?; echo "RC=$ec"; exit $ec
```
本轮校验读数：`<OK 数 / FAILED 数 / RC>`（实测）。

---

## 2. 工具使用举证（superpowers 工作流）

逐条记录本轮**实际调用**的工作流与产物落点；未实际调用的不得打勾，标 `未验证`。

| 工具 / 工作流 | 用途 | 本轮调用证据（实测） | 状态 |
|---|---|---|---|
| `subagent-driven-development` | 控制器派发实施子代理、一任务一评审 | `<台账派发段 / 子报告路径>` | `<已调 / 未验证>` |
| `test-driven-development` | 先写复现/无效输入测试再实现 | `<task-N-red 证据 → green 证据>` | `<...>` |
| `systematic-debugging` | 遇 bug/测试失败先定位根因再修 | `<诊断记录 / 假设更换>` | `<...>` |
| `verification-before-completion` | 宣称完成前重跑命令并贴输出 | `<本轮 verify manifest + rc>` | `<...>` |
| `rendered-artifact-visual-verification` | 渲染产物逐张截图目视验收 | `artifacts/<UTC>-e2e/<suite>/browser-evidence.json` + 截图 Read 记录 | `<...>` |

配套项目 Skill（由控制器经官方 `skill-creator` 创建，本模板只按名引用，不臆造正文）：
- `studyhack-qa`：现读 `functions/config.ts` 的 `APP_VERSION` → 跑 `npm run verify` 取真实 rc → 逐张 Read 截图 → Deno/云端记为未验证 → **拒绝把 HTTP 200 当功能通过** → 不发布。
- `studyhack-release`：固定顺序 QA 全绿 → 比对 dist manifest → **请求云操作/发布授权（停下问）** → sites-hosting → 未登录浏览器主流程 → 保存版本+截图；QCA/PAT、Secret、数据库迁移各自独立确认。

本轮实调状态：`<studyhack-qa 已实调 / 待控制器实调>`（Step 4 实调由控制器复核阶段执行，子代理标"待控制器实调"）。

---

## 3. 恢复模式举证（代理失败 → 控制器实测 → 续跑）

当实施子代理失败或产物不可信时，按以下恢复链留证，每步都要有可核对读数：

| 阶段 | 动作 | 本轮证据（实测） |
|---|---|---|
| 1. 代理失败 | 记录失败现象、失败命令与 rc，不吞错 | `<失败日志 / 子报告>` |
| 2. 控制器实测 | 控制器亲自重跑命令取真实 rc，定位根因 | `<控制器 worksheet / 实测输出>` |
| 3. done/remaining 映射 | 明确已完成 vs 待完成，映射到任务/文件 | `<done 清单 / remaining 清单>` |
| 4. 新代理续跑 | 以 BASE 快照为基线派发新代理续做 remaining | `<新 brief / 新 head.sha256 / 新报告>` |

**真实存在的示例（仅示范命名形态）：** `.superpowers/sdd/2026-11-06-studyhack-workbench/task-11-controller-worksheet.md`、`task-10-fix-1-*` 系列（brief / head.sha256 / review / re-review）。引用前现读确认。

恢复链本轮判定：`<未触发 / 已触发并续跑完成>`，依据 `<...>`。

---

## 4. 证据真实性自检（每轮必过）

- [ ] 所有引用的文件路径本轮 `ls` / Read 确认存在（无悬空链接）。
- [ ] 示例快照与真实结果分别明确标识，未把示例描述成实时结果。
- [ ] 无证据 / 证据非连续原文 / 含伪造数字专名的格子均为 `未知`。
- [ ] 未编造任何数字、排名、官方权重或社会效益结论。
- [ ] 排行榜数字（若有）仅作赛事过程记录，**不作社会效益证据**。
- [ ] 实测项附命令 + 退出码 + 原始输出路径；推断项写明依据；未验证项写明原因。

本轮自检结论：`<通过 / 不通过>`，遗留项 `<逐条列出>`。
# 短期目标计划 — 2026-11-07（依据长期目标：StudyHack 赛道第一）

长期目标：2026-11-30 18:00 截止前交付一个评委未登录即可走通三主流程、证据可核对、工程过程可举证的参赛版，争第一。
本文件只排「现在 → 下一个里程碑」的短期序列；完整 17 任务规格见 docs/superpowers/plans/2026-11-06-studyhack-workbench.md。

> 交接提示词（新对话粘贴用，自包含）：`handoff-prompt-2026-11-08.md`（同目录）。本文件是它的「当前位置/短期序列」底稿。

## 当前位置（实测更新，2026-11-08 05:06 UTC / 13:06 本地）

> 旧版（15:42）"Task 11 active / 12–15 brief ready"已 stale。现读任务列表 #23–#27 全 completed、
> verify manifest 20261107T135047Z 全链 rc 0（48/48）、broad-fix-rereview.md APPROVED 0/0/0、
> 14:18 UTC dist 复验 rc 0 无漂移 ⇒ Task 11–15 + 整项目 broad 复审（#73）均已关闭。
> 复探（11-08 03:25 UTC，用户重启 Qoder 后）云读态仍 `sites_request_failed`，无 deletedSites。官方产品团队回复确认：账号接口 `getUserPlan` 200、网络诊断可达、同账号其他项目站点请求正常，但官方回复 #2 进一步澄清为**账号不一致**（站点在另一账号下创建部署、当前账号读不到 ⇒ 非云端故障、不需等云恢复；原「Sites 端点 404 / 服务器侧故障」与「待云恢复」说法均取代，裸 origin 404 仅根路径无路由的正常现象）。已提交官方反馈（accepted）并获两次回复；用户决定本地优先收尾、云端收尾阶段切换/重建后复验读态。新对话只读复探（11-08 05:04 UTC）仍 `sites_request_failed`、无 deletedSites；同期只读复验 dist 指纹无漂移（`artifacts/verify-dist-recheck-20261108T050554Z.log` rc 0）、冻结后 src/functions/dist 零写入、🛑C/D staged inputs 预检全匹配。

- Task 1–15：**全部完成并快照**。三视图、示例/真实路径、search/compare Function、本地持久化、多课题切换、移动/无障碍/异常状态、每日配额槽 fail-closed、一键 verify + 会开火负控、/studyhack-qa + /studyhack-release Skill + Wiki 计划、完整浏览器回归 + 14 面冻结截图均落地。QA 轮 20261107T135047Z 判 PASS（local），VALIDATION-round.md 落盘。
- 整项目 broad 复审（#73）：独立只读复审 **APPROVED（Critical=0/Important=0/Minor=0）**，3 修复（深度恢复校验/Markdown 纯文本/stale banner 抑制）+ 2 pushback（非模态隐私提示/标题+摘要依据）逐项核实；ledger #73 complete。
- Task 16（#28，in_progress）：**云端被阻**。🛑A 云资源创建、🛑B 迁移 apply 已执行+核实；🛑C 已授权但**未执行**——云读态持续 `sites_request_failed`（get_context unavailableSites `.研伴.qoder.site`，11-08 03:25 UTC 用户重启后复探仍阻、无 deletedSites）。根因经官方回复 #2 确认为 **账号不一致**（站点属另一账号、当前账号读不到 ⇒ 非云端故障、不需等云恢复；同账号其他项目正常因那些属当前账号）；原「服务器侧404」「待云恢复」说法已取代；已提交官方反馈（accepted）并获两次回复；用户决定本地优先收尾后切换回原账号或显式授权重建 → 控制器复验读态成功才 prepare；🛑D（发布+公开）/🛑E（费用）各自待单独授权。
- Task 17（#29，pending）：非云材料并行巩固——README.md 已落盘（脚本名对 package.json 核实）、qoder-evidence.md 已填实证版（4 类非云证据 + 恢复链；Sites 发布/学生验证标未验证）、submission-post.md 作品帖草稿已落盘（标题固定，用户项【待填】/公网【待发布】/学生【待验证】，发帖须 🛑G）、rehearsal.md 路演模板已就绪（拟用本地 QA 实证填读数、公网项标未验证）。**未闭**：5 名真实学生（🛑F，依赖公网版）+ 发帖（🛑G）+ §18 终审 + 冻结 + 每周自测，均待用户动作/切换账号或重建发布。

## 短期序列（每步：目标 → 完成判据 → 闸门）

> 状态（11-08 05:06 UTC）：步骤 1–5（Task 11–15）已闭；步骤 6（Task 16）云端被阻于 🛑C（重启后复探仍 `sites_request_failed`，根因账号不一致·官方回复 #2 确认非云端故障、不需等云恢复，已提交官方反馈并获两次回复；用户决定本地优先收尾、云端收尾阶段切换/重建）；步骤 7（Task 17）非云材料并行巩固（README/qoder-evidence/submission-post 已落盘、rehearsal 拟填本地实证）、学生/发帖 gated。下文保留原计划论证。

1. **Task 11 续跑关闭**（进行中）
   - 目标：11 项延期裁决全部 RED→GREEN，移动/异常/无障碍状态完整，真实构建浏览器验收 + 逐张目视。
   - 判据：npm test 全绿、typecheck 绿、states/a11y/matrix/library(10/10)/follow-up(12/12+M4) 全 PASS、dist 预算达标、截图逐张 Read、task-11-report.md 落盘。
   - 闸门：控制器独立复核（8 步清单已在 ledger）→ 评审包 → 独立评审 → 修复轮 → 快照 task-11-head。

2. **Task 12 每日配额槽**（brief ready）
   - 目标：claimDailyQuota fail-closed 算法 + 平台 quota-store + schema.sql + 并发/错误负控。
   - 判据：真实 createHandler 路由并发负控（limit-2，3 并发，model_call_started===2，第三 429）；三类 no-model 负控→503；error≠conflict 两侧；npm test + typecheck 绿。
   - 闸门：R12-2 禁止本任务接线 index.ts（Secret 属 Task 16）；独立评审 → 快照 task-12-head。

3. **Task 13 一键验证 + 资源预算 + 负控**
   - 目标：verify-dist/verify/public-smoke/run-all 编排，真实退出码，checkDist 负控会开火。
   - 判据：超预算 entry JS / mermaid chunk / Secret 资产负控先红；npm run verify 全绿；manifest 落盘。
   - 预裁决：R13-1 保留已交付 harness（拒绝 plan 的硬编 4173 + channel:'msedge'，后者触发禁用的浏览器下载）；R13-2 run-all 给每套件独立证据子目录（文件名跨套件冲突）。

4. **Task 14 项目 Skill + Wiki + 证据模板**
   - 目标：/studyhack-qa、/studyhack-release 两个可发现工作流 + Wiki 计划 + VALIDATION/竞赛证据文档。
   - 判据：经 skill-creator 创建、/skills list 可见、**实际调用一次 studyhack-qa 完成验收**（未调用不得打勾）。
   - 工具：skill-creator、qoder-repowiki:knowledge-plan。

5. **Task 15 完整浏览器回归 + Design Workbench**
   - 目标：run-all 强化（网络计数/导出解析/console/证据）+ capture.mjs + Sites Design Workbench 初始化 + 冻结截图集。
   - 判据：刷新零重放、示例零模型调用、导出可解析、console 无未解释错误；1440×900 与 390×844 截图逐张目视。
   - 工具：sites open_design_workbench / update_design_workbench（本地 dev server 可运行后）。

—— 里程碑闸门：Task 10–15 须在 2026-11-16 前完成（作战节奏）。以上 1–5 即该里程碑的剩余路径。

6. **Task 16 云端验收与发布**（11-17–20，**须停下取得显式云授权**）
   - 目标：index.ts compare/quota 接线（R12-2  deferred 至此）、migration apply（accessPolicies:[]）、GLM_API_KEY 平台安全输入、云端 limit-2 配额负控（数 get_function_logs 的 model_call_started）、恢复 60。
   - 闸门：创建云资源/Function/DB/Secret/改公开访问/发布逐项单独授权；无 Deno ⇒ 云端兼容性验证如实保留为未执行。

7. **Task 17 学生验证 / 提交 / 冻结**（11-21–29，**外部发帖须授权**）
   - 目标：学生试用、提交材料、§18 完成审计、冻结；12-01/08/15 每周未登录自测。
   - 闸门：11-30 仅 P0；外部发帖单独授权。

## 工具使用与优化迭代

- 已用：subagent-driven-development（每任务新代理 + 独立评审）、systematic-debugging（失败根因评估）、test-driven-development（RED/GREEN 分目录）、verification-before-completion（控制器实测 partial）、rendered-artifact-visual-verification（截图目视纪律）。
- 本轮优化：Agent 无 resume ⇒ 失败代理的恢复改为「控制器实测落盘状态 → 精确 done/remaining 映射写进 brief → 全新代理续跑」，保留有效 RED 脚手架而非重置；此 fallback 已记入 ledger 与 brief，后续代理失败可直接复用此恢复模式。
- 待迭代：Task 13 把一键 verify 沉淀为可复跑闸门；Task 14 把 QA/发布沉淀为项目 Skill（软件 3.0：重复工作流变命令）。

## 纪律

- 连续执行不中途请示；裁决记 ledger 不停摆。四类停摆例外：不可逆/破坏性操作、安全敏感、worktree 外副作用（merge/push/publish）、计划broken到每条路都是猜。
- 云操作（Task 16）与外部发帖（Task 17）是硬授权闸门，到点停下问。
- 不主动 git commit/push（项目非 git 仓）；旧仓只读；测试不调真实模型/文献源；凭据不进上下文。
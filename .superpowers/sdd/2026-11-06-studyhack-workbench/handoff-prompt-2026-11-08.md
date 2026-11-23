# 交接提示词 — 研伴 StudyHack 参赛版（2026-11-08 冻结绿树）

> ⚠️ **已被 `handoff-prompt-2026-11-13.md` 取代**（2026-11-13：账号已切回创建号 `01a1b53b…`、云端读态恢复、🛑C 前置就绪、重建路径不再需要）。请改用新份；本份保留作历史。

> 用法：把下面整段（从「你接手」到结尾）复制进一个**新对话**发送，即可继续高质量开工。
> 本提示词自包含：新代理没有本会话历史，靠它 + 现读权威文件重建现场感。

---

你接手一个**已本地冻结绿、云端发布被阻（官方回复 #2 确认：**账号不一致**——站点在另一 Qoder 账号下创建部署、当前登录账号读不到；非云端故障、不需等云恢复）**的参赛项目。继续高质量开工，争 2026 Qoder 高校创造力大赛 **StudyHack 学习科研**赛道第一。全程中文回复，技术术语保留英文。先只读重建现场感，再按「下一步」推进；云写入与外部发帖是硬授权闸门，到点停下问。

## 0. 第一件事：重建现场感（只读，别凭记忆）

项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（所有相对路径从此解析）。旧仓 `D:/AIC智能体互联/code/yanban/` **只读**。按顺序 Read：

1. 台账（恢复地图，append-only）：`.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md` — 尤其尾部 **594–600 行**（云阻塞根因更正 + 官方反馈 + 锚点 + 下一步）、**514 行**（post-migration schemaRef）、**505–526 行**（🛑A/🛑B 执行 + 导入扩展名修复）。台账有 `Task <N>: complete` 行的任务**已 DONE，不要重派**。
2. 短期计划：`.superpowers/sdd/2026-11-06-studyhack-workbench/short-term-plan-2026-11-07.md`（当前位置 + 7 步序列）。
3. 闸门 runbook：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-16-17-gate-runbook.md`（A–G 停止点 + C/D/E staged inputs + Task 17 六步）。
4. 完成审计：`.superpowers/sdd/2026-11-06-studyhack-workbench/goal-completion-audit.md`。
5. 完整 17 任务规格：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（**Global Constraints 行 15–27**；Task 16/17 行 1115–1179）+ 对应 spec（spec 是权威，plan 是论证，冲突按 spec 裁）。
6. 项目规则：`.qoder/rules/product.md` + `.qoder/rules/delivery.md`；`AGENTS.md`。

## 1. 长期目标与里程碑节奏

长期：**2026-11-30 18:00 截止**前交付一个**评委未登录即可走通三主流程、证据可核对、工程过程可举证**的参赛版，争第一。

三主流程（product.md 固定，别加戏）：①30 秒示例核对摘要证据；②3 分钟真实检索筛选比较导出；③复访保留本地状态 + 手动追新。每次比较选 2–4 篇有摘要论文；示例与真实路径明确标识；追新仅用户主动触发、只报相对已见集合的新论文、不自动推送。

节奏：Task 10–15 须 11-16 前（**已闭**）；16 云 11-17–20；17 学生 11-21–24 / 材料 11-25–27 / 审计冻结提交 11-28–29；**12-01、12-08、12-15 每周未登录自测**。11-30 只修 P0。

## 2. 当前状态（冻结绿，实测锚点）

- Task 1–15 全部完成并快照；整项目 broad 复审 **#73 APPROVED（Critical/Important/Minor = 0/0/0）**，3 修复 + 2 pushback 逐项核实。
- QA 轮 **20261107T135047Z PASS（local）**：`npm run verify` 全链 rc 0，e2e **48/48**（library 10 / matrix 12 / follow-up 12 / states 10 / accessibility 4），5 断言 PASS，capture **14 面**逐张目视。
- dist 冻结指纹（checkDist 权威）：`index-CqKRudFU.js` sha256 `7d5a7fcf…` **73029 B gzip JS / 75403 B 总**，≤ 200/350 KiB 预算；14:18 UTC 复验 rc 0 无漂移（`artifacts/verify-dist-recheck-20261107T1418.log`）。
- Task 17 非云材料全部起草/实证 backing：`README.md` ✓ / `docs/competition/qoder-evidence.md` 实证版 ✓ / `docs/competition/submission-post.md` 草稿 ✓ / `docs/competition/rehearsal.md` 本地实证 backing ✓。
- 🔴 自冻结以来**无 src 写入、dist 未重建**。任何 src 改动 ⇒ 必须重跑完整 `npm run verify` + 新 QA 轮 + Read 截图 + 新 `VALIDATION-round.md`；**旧轮不得替新构建背书**。

## 3. 云阻塞（关键，别误判成登录问题）

- 现象：`get_context`（空对象 `{}`）⇒ `unavailableSites .研伴.qoder.site error sites_request_failed`，`sites:[]`，**无 deletedSites**。
- 根因（官方产品团队回复 #2 确认，2026-11-09）：**账号不一致**——该站点在**另一个 Qoder 账号**下创建并完成部署，当前客户端登录账号与它不一致 ⇒ 当前账号读不到该站点、恒 `sites_request_failed`；**非云端故障、不需等待云端恢复**。同账号账号类接口与其他项目站点请求正常（那些属当前账号）。官方首推：切换回创建/部署该站点的那个账号再按原流程 prepare/publish；若原账号不可用，可在当前账号下显式新建并发布（**地址会变**、公网验收按新地址）；**不要删除本地 `.研伴.qoder.site` 描述文件**。🔴 **更正链**：早先「Sites 端点服务器侧 HTTP 404 / 路由回归」被回复 #1 取代；回复 #1 的「云端读取本项目站点数据失败·待云恢复」再被回复 #2 取代为账号不一致。裸 origin 404 仅根路径无路由的正常现象（台账 line 536）；账号接口 200、网络可达、本机最新 0.5.6 等读数仍成立。🛑A/🛑B 早先成功 ⇒ 原账号有 Sites 权限。
- 已提交官方反馈（用户显式同意）：`accepted, requestId 0b0f0f49-e705-48ea-b2d4-68a91cd46f3e`。🔴 **不要重复提交**（accepted = 上传已受理异步处理，非已创建记录）。
- 处置（用户决定 2026-11-09：**本地优先收尾、云端最后重建/切换**）：先把本地能完善的工作做完，云端动作收尾阶段执行。届时二选一：① 切换回原账号（首推、地址不变、绑定自动恢复）→ 从 🛑C 续做；② 原账号不可用且用户**显式授权** → 当前账号 `prepare_site` `createNewSite:true`+新 actionId/displayName/slug+omit projectId 重建（换地址）。🔴 账号变更/读取失败本身不授权建替代站点；不 `resume_site`（仅暂停用）；**不删本地描述文件**；未获逐项授权前**零云写入**。
- 最后复探：2026-11-08 14:14 UTC（仍 `sites_request_failed`；官方回复 #2 确认根因为账号不一致、非云端故障、不需等云恢复）。新对话先只读复探一次取最新态，但不再 idle-wait 云恢复；按本地优先收尾、云端收尾阶段切换/重建推进。

## 4. 恢复锚点（私有/未发布，原样复用，别新建）

- projectId `01a1b5e4-6f6a-73a8-a52b-fca38c9e79f5`
- siteId `01a1b5e4-6f6b-7253-a400-eae4136aeee9`
- host `yanban-studyhack-4yv4jmtng37.qoder.zone`
- bootstrap actionId `f7dfc16e-faec-4b98-b403-263c7a01297c`（🛑A 已用）
- 🛑C **未用** actionId `cdbf8103-e1e8-47a5-8995-9c1e0ed3e150`
- SECRET_REQ_ID `8a6ee0b0-b9a8-4836-bcd9-894bbf29a8a9`
- post-migration schemaRef：台账 **514 行**（prepare 前**重读 `get_database_schema` 取新鲜 schemaRef**，旧值仅作对账锚；reference 冲突须读当前态，别硬刷旧 ref 强写）。

## 5. 授权闸门（用户已选「授权，逐项确认推进」= 每个敏感云写单独确认，非 blanket）

- 🛑A 云资源创建：**已执行 + 核实**（Site / Functions / Function-Backend DB）。
- 🛑B 迁移 apply：**已执行 + 核实**（`UNIQUE(day,slot)` + 索引）。
- 🛑C prepare 私有草稿 + 用户 Sites Settings 安全输入 `GLM_API_KEY`：**已授权但被云阻塞未执行**。
- 🛑D 发布 + 公开访问：**待单独显式授权**。
- 🛑E 费用上限：**待用户核实 + 单独授权**。
- 🛑F 邀请 5 名真实学生：**待用户动作**（依赖公网版）。
- 🛑G 论坛发帖：**待单独显式授权**。

🔴 到每个停止点停下问；Secret 必须**用户本人**在 Sites Settings 安全输入，绝不进聊天/CLI/源码。

## 6. 下一步（本地优先收尾后，切换账号或重建发布按序，每步先读态后写）

1. **只读复探** `get_context`（`{}`）。仍 `sites_request_failed` ⇒ 如实报告、零写入、不重复反馈。读态成功（sites 列表返回、无 `sites_request_failed`）⇒ 继续。
2. **复验** `get_site(siteId, include backend/functions/secrets)` + `get_publish_status` 成功（私有/未发布/backend ready）**才** prepare。
3. **🛑C** `prepare_site`：actionId `cdbf8103…`（未用）、projectId、projectRoot `D:\AIC智能体互联\code\yanban-studyhack`、webDirectory `dist`、functionDirectory `functions`、databaseAccess `read_write`、schemaRef（重读）、secretNames `["GLM_API_KEY"]`、displayName `研伴`；**OMIT** spa/slug/subdomain/createNewSite（单页无路由）。保持私有/未发布。然后请用户 Sites Settings 安全输入 `GLM_API_KEY`，`get_site(include secrets)` 核实同步。未配置/未同步 ⇒ compare 安全失败 `service_not_configured`，示例仍可验收。
4. **🛑D**：`functions/config.ts` `DAILY_COMPARE_LIMIT` 临时设 **2** ⇒ 重跑完整 QA ⇒ 取得发布 + 公开授权 ⇒ `publish_site` ⇒ 未登录验证 search/compare/health ⇒ 并发 **3** compare ⇒ `get_function_logs(type:'output')` 数 `yanban_model model_call_started` **≤2**（needle 现读自 `functions/providers/glm.ts:53/123`；🔴 不能用前端响应数冒充模型调用数）。失败 ⇒ 关闭真实 compare，**不调大上限/删负控**。
5. **🛑E**：恢复 **60** ⇒ 重跑 QA + 新 manifest ⇒ prepare + publish 新版 ⇒ 未登录浏览器真实检索/比较/证据/刷新/追新 ⇒ 逐一记录 Crossref/OpenAlex/arXiv **云端**成功/失败（🔴 不拿本机结果替代）⇒ 费用上限用户核实否则 **sample-only**。
6. Desktop（`filePreview true`）⇒ 发布核实后 `show_publish_confirmation({actionId})` + **原样** `deliveryMarkdown`（单独一行，别加本地预览 URL/标题）。
7. **Task 17**：🛑F 用户邀请 5 学生（每人六项任务：示例/排除理由/比较·未知解释/刷新恢复/导出/手动追新；目标示例 5/5、真实主流程 ≥4/5）⇒ 填 `submission-post.md` 的【待填】/【待发布】/【待验证】⇒ **§18 逐项终审**（只有真实证据才勾）⇒ 🛑G 发帖授权 ⇒ 冻结路演版（存 release ID/dist manifest/未登录截图/五步脚本）⇒ 12-01/08/15 每周未登录自测。

## 7. Global Constraints（规格行 15–27，约束每个任务，原样）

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

## 8. 安全与执行边界（原样，持续生效）

- **绝不打印/复制进上下文**：`auth.json`、API key、token、密码、cookie、私钥、凭据存储内容。
- 默认不主动 git commit/push/发帖/部署；**项目非 git 仓，不 Git init**；评审包只用控制器 `git diff --no-index` 且**恰好两个路径**。
- 旧仓只读；不改动无关文件；不可再生数据动前确认备份。
- 不安装 Deno；无 Deno ⇒ 云端兼容性验证如实保留**未执行**；测试不调真实模型/文献源（e2e 全打本地 fixture）。
- **不读子代理 output_file/transcript 内容**（ls 元数据可以；task-notification `<result>` 摘要可以）。
- 库 API/版本/配置不确定先查文档（context7 / WebSearch / 官方 docs），不凭记忆写。
- Sites：权限拒绝/404/空列表 ≠ 删除，不建替代站点；不确定执行结果先查实际状态再写；登录/同意必须用户本人（可代唤起授权页，但登录与同意本人）。
- 中文回复，技术术语英文。

## 9. 执行模型与工具纪律

- **subagent-driven-development**：每任务新实现代理 + 独立任务评审（spec + quality 双判）+ 控制器新鲜核实；UI 任务必须**真实构建产物浏览器验收 + 控制器逐张目视截图**；连续执行不中途请示；裁决记 ledger（`Ruling: 决定 — 理由 — 错了的代价`）。四类停摆例外：不可逆/破坏性、安全敏感、worktree 外副作用（merge/push/publish）、计划 broken 到每条路都是猜。
- 🔴 **Task 16/17 是控制器 + 用户协作工作流，不是子代理 brief**（多处停下取授权、须用户本人动作）。
- 项目 Skill（用 Skill 工具调用）：`studyhack-qa`（只读 QA 验收）、`studyhack-release`（六阶段 gated 发布：QA PASS → dist manifest → **停下问云授权** → sites-hosting → 未登录浏览器 → 存版本/截图）。
- 验证纪律：任何 src 改动 ⇒ 完整 `npm run verify` + 新 QA 轮 + Read 截图 + 新 `VALIDATION-round.md`；e2e 服务 dist（**先 build**）；checkDist 是权威 gzip 尺；**后台 rc 陷阱**（读日志 `VERIFY_RC=` 不读通知末端 rc）。
- e2e 诚实：所有 e2e 网络打本地 `127.0.0.1:<port>/functions/v1/app/*` **fixture** ⇒ 证明 UI 机制/失败处理/导出解析，**不证明真实文献源检索**（真实源 = Task 16 云端未登录验收，未验证）；suite `durationMs` 是自动运行时长**非人工秒表** ⇒ 人工计时未实测。
- 工具迭代：Agent 无 resume ⇒ **失败恢复模式**（控制器实测落盘 → 精确 done/remaining 写进 brief → 全新代理续跑，保留 RED 脚手架）；一键 verify 沉淀为可复跑闸门；QA/发布沉淀为项目 Skill（软件 3.0）；**本交接提示词本身是可复用的会话恢复工装**。
- 记忆纪律：不编造数字/排名；排行榜数字不作社会效益证据；对照实验对外要出全表（G1/G2/GA/GB/GC/GD、n=36、每组 n=6、日期、最低分）；刷新源后重派生内容耦合派生物；核实现状核到 file:line。

## 10. 不要做

- 不重派已完成任务（Task 1–15 + #73 已闭，台账有 complete 行）。
- 不因 turn 预算/停止工作标 complete；不因本地全绿冒充云端/学生/发帖已验收。
- 云读态失败期间**零云写入**；不建替代站点；不重复提交反馈；不打印 Secret；不发帖（🛑G）。
- 完成审计：只有真实证据存在才勾 §18；产品长期目标 gated 在切换账号/重建发布 + 用户授权，在新对话里推进。

---

## 附：本对话已交付（供你核对，不必重做）

回顾巩固（A）+ 流程分析（B）+ 短期计划（C）+ 本交接提示词（D0）+ 工具使用/迭代（E）均已落盘核实。产品长期目标 D1–D6 已闭、D7/D8/D9 gated（账号不一致·官方回复 #2 确认·本地优先收尾后切换/重建 / 学生 / 发帖），由你在新对话按上面「下一步」推进。
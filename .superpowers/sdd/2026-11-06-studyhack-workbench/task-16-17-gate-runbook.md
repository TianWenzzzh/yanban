# Task 16–17 授权闸门 Runbook（预起草，到闸门启用）

这不是实施子代理 brief——Task 16/17 是控制器+用户协作工作流，多处须停下取得显式授权、须用户本人动作。本 runbook 固定计划序列与每个授权停止点，防止跳步。前置：Task 12 schema、Task 13 verify、Task 15 浏览器回归全部关闭。计划原文见 docs/superpowers/plans/2026-11-06-studyhack-workbench.md 行 1115–1179。

## 路径 B 路由（账号不一致・用户已选定・执行待放行）

根因（官方回复 #2 确认）：旧站点在**另一 Qoder 账号**下创建部署，当前账号读不到 ⇒ 非云端故障、不需等云恢复。用户已选定**路径 B＝在当前账号重建发布（换地址）**，但明确"现在不要动"⇒ 本节仅为执行前准备，**未放行前零云写入**。

- 保留本地 `.研伴.qoder.site` 描述符，🔴 不删除；旧 projectId/siteId/actionId **不复用**于路径 B。
- 路径 B 输入（sites-hosting deployment 口径）：`createNewSite:true` + **全新** actionId/displayName/slug + **省略 projectId**；产出**新地址**，公网未登录验收按**新地址**做。
- 与"🔴 不创建第二个同名站点替代排错"的区别：路径 B 是**用户显式选定**的新站点（不同 slug/地址、不同账号归属），不是为排错而建的替代站；仍须用户**放行口令**后才执行，且逐闸门 🛑A–🛑E 重新走（新站点的云资源/迁移/Secret/发布/费用不继承旧站）。
- 执行序：放行 → 🛑A 新站云资源 → 🛑B 迁移 → 🛑C Secret 本人输入 → 🛑D 发布+公开 → 🛑E 费用 → 未登录新地址三主流程 → 更新 submission-post/rehearsal/qoder-evidence 的公网链接与地址 → 🛑F/G。
- 未放行前：本节只读准备；任何 prepare/publish/Secret/迁移调用都禁止。

## Task 16：云端最小切片、配额负控与公开发布（11-17–20）

产物：可公开访问 Sites 链接 + 真实 Function 验收；或云依赖未通过时明确的 sample-only 版本。证据落 artifacts/cloud/<UTC>/。

**Step 1 — 云资源授权 + 最小部署**
- 加载 sites:sites-hosting + sites:sites-management。
- 🛑 **授权停止点 A**：向用户说明将创建 Sites、Functions、Function Backend 数据库，取得明确同意后才动手。
- 按官方 first-publication-with-database 顺序：同一项目目录、webDirectory:'dist'、functionDirectory:'functions'、databaseAccess:'none' 取真实 Project/Site ID → 启用后端读初始 schema → 迁移完成重读 schemaRef 后才用 databaseAccess:'read_write' 准备含 DB 依赖的新 draft。
- 🔴 不创建第二个同名站点替代排错。
- 此步含 R12-2 deferred 的 index.ts compare/quota 接线：`quota: { claim: (day,limit) => claimDailyQuota(createQuotaStore(db), day, limit) }`，平台注入 _qoder/backend.mjs（deploy 生成，禁本地创建）。

**Step 2 — 配额迁移授权 + apply**
- 🛑 **授权停止点 B**：向用户展示 Task 12 的 SQL、accessPolicies:[]、目标站点，取得该精确计划授权后 create/check/apply migration。
- 读 schema 验证唯一约束 (day,slot) + 索引；🔴 不把本地 fixture 当云端策略证明。

**Step 3 — 模型 Secret（用户本人输入）**
- 只声明 GLM_API_KEY。
- 🛑 **用户动作 C**：请用户在 Sites Settings 安全输入中填写并确认同步；🔴 不得要求粘贴到聊天/命令行/源码（凭据不进上下文）。
- 未配置/未同步时 compare 安全失败（service_not_configured），示例仍可验收。

**Step 4 — 云端临时上限 2 负控 + 发布授权**
- 发布前 functions/config.ts DAILY_COMPARE_LIMIT 临时设 2，重跑完整 QA。
- 🛑 **授权停止点 D**：取得发布 + 公开访问授权后发布，未登录验证 search/compare/health。
- 并发 3 个 compare，保存响应/requestId + Sites get_function_logs(type:'output') 的 model_call_started 记录数；🔴 必须最多 2 次，不能用前端响应数冒充模型调用数。
- 失败 ⇒ 关闭真实 compare；🔴 不通过调大上限或删除负控解决。

**Step 5 — 恢复 60 + 发布候选版**
- 恢复每日 60，重跑 QA、构建新 manifest、准备并发布新版本。
- 未登录浏览器完成真实检索/比较/证据/刷新/追新；逐一记录 Crossref/OpenAlex/arXiv 云端成功/失败（🔴 不拿本机结果替代）；检查手机/console/网络目的地/公开访问。
- 🛑 **授权停止点 E（费用）**：服务商费用上限必须由用户核实并记录为证据；否则只发布 sample-only 比较。

## Task 17：学生验证、参赛材料与冻结（11-21–29）

产物：作品帖草稿、五步使用说明、真实 Qoder 过程证据、路演与最终完成审计。

**Step 1 — 五名学生测试（用户邀请）**
- 🛑 **用户动作 F**：用户邀请 5 名有真实课题任务的学生。
- 每人六项任务：示例、排除理由、比较/未知解释、刷新恢复、导出、手动追新；记录独立完成否/耗时/误点/原话。
- 目标：示例 5/5、真实主流程 ≥4/5；未达标只修阻断和高频误解。

**Step 2 — 与当前版本一致的材料**
- 作品帖标题：`【StudyHack】研伴——记得你筛选理由的课题跟踪工作台`。
- 正文：自我介绍/作品是什么/为什么做/五步以内使用/Qoder 制作过程/Qoder 账号/公网链接。
- Qoder 证据 ≥5 类真实截图+说明：计划、失败测试、调试、浏览器 QA、Sites 发布。

**Step 3 — 限制与完整对照**
- README 明示摘要依据/手动追新/本地存储/外部源·模型降级。
- 若引用旧质量实验：附 G1/G2/GA/GB/GC/GD 完整表、n=36、每组 n=6、实验日期、最低分；🔴 不把旧实验当参赛版性能结果（项目记忆：对照实验对外要出全表）。

**Step 4 — 最终完成审计（规格 §18）**
- 逐项核对：核心算法负控/浏览器三路径/移动·无障碍/云端 Function/配额并发/Skill 实际调用/Repo Wiki/五名学生/公开链接/论坛帖/大学生认证。🔴 只有真实证据存在才勾选。
- 🛑 **授权停止点 G（发帖）**：用户单独授权后才发帖。
- 11-29 目标提交，11-30 只修 P0。

**Step 5 — 冻结路演版本**
- 保存最终 release ID/dist manifest/公网未登录截图/五步路演脚本。
- 🔴 此后任何改动生成新候选版本并重新执行完整 QA，不覆盖已背书证据。

**Step 6 — 决赛前每周未登录自测**
- 12-01、12-08、12-15 各用无凭据浏览器打开冻结公网链接，跑示例/真实 search·compare（若该臂公开）/刷新恢复/手动追新，核对 release ID + dist manifest，保存截图与失败来源。
- 发现 401/死链/功能退化 ⇒ 先保留上一已验证版本与证据，再按授权流程修复；🔴 不得把 published:true 当可用性证明。

## 闸门汇总（须用户显式授权/动作，缺一不可跳过）

A 云资源创建 · B 迁移精确计划 · C Secret 本人安全输入 · D 发布+公开访问 · E 费用上限核实 · F 邀请学生 · G 发帖。
任一未验证 ⇒ 写入已知限制；云依赖未通过 ⇒ sample-only 版本。无 Deno ⇒ 云端兼容性验证如实保留为未执行。

## 用户动作具体步骤（2026-11-13 补充；🛑A–🛑E 已执行完毕，公网版已上线）

公网链接：`https://yanban-studyhack-4yv4jmtng37.qoder.zone`（已公开、未登录三主流程实测通过）。

### 🛑F 邀请 5 名真实学生（用户本人发起）

1. 把公网链接发给 **5 名有真实课题任务的学生**（微信/邮件均可；须用户本人发，不代邀）。
2. 每人**独立**完成六项任务（不指导、不代操作）：
   ① 点「打开示例课题」，点开一个非 `未知` 格核对摘要原文；
   ② 用自己的课题词真实检索，排除一篇并写理由；
   ③ 选 2–4 篇有摘要论文比较，并口头解释一个 `未知` 格为什么未知；
   ④ 刷新页面，确认课题/状态/排除理由/矩阵仍在；
   ⑤ 导出一份 Markdown 或 CSV 并打开确认内容；
   ⑥ 手动点「检查新文献」，口述看到什么。
3. 每人记一行（秒表计时）：`编号 | 独立完成否 | ①–⑥各耗时(s) | 误点/卡点 | 原话 | 是否需帮助`。
4. 目标：示例 5/5、真实主流程 ≥4/5。未达标**只修阻断与高频误解**；任何代码改动须重跑全量 QA + 目视 + 再取发布授权。
5. 把记录表发控制器 → 填入 `submission-post.md`【待验证】与 §18-514，并作为人工秒表证据（补 §18-505）。

### 作者信息（用户本人提供，不代编）

- 真实姓名 / 学校 / 专业 / 年级；一句为什么关心科研课题跟踪（原话）。
- Qoder 账号标识（设置→账号页可见昵称/UID）。
- 发控制器后填入作品帖「自我介绍」「Qoder 账号」两节。

### 🛑G 发帖（学生记录 + 作者信息齐备后）

1. 用户明确说「授权发帖」才发；在此之前作品帖只是草稿。
2. 发帖前逐项过 `submission-post.md` 末尾检查清单（标题固定、链接已实测、证据 ≥5 类、学生记录真实、限制如实、旧实验出全表）。
3. 论坛标题固定：`【StudyHack】研伴——记得你筛选理由的课题跟踪工作台`；赛道以标题前缀为准。

### RepoWiki 生成（§18-513，用户触发）

- Qoder **Knowledge Center → 本项目 → 生成 Repo Wiki**（语言 zh）。MCP 的 list/write_wiki 在未生成时回 `wiki_not_generated`，只能编辑已生成页。
- 生成后告诉控制器；控制器按 `.qoder/repowiki/wiki_plan.yaml` 五页（产品闭环/架构/证据校验/持久化与差分/QA 与发布）核对并补写 grounded 内容。

### 决赛前每周未登录自测（12-01 / 12-08 / 12-15）

- 用**无痕/InPrivate 窗口**打开公网链接，跑示例/真实检索/比较/刷新/追新，核对页面版本与 dist manifest；截图留存。
- 发现 401/死链/功能退化 ⇒ 先保留上一已验证版本与证据，再按授权流程修复；不得把 published:true 当可用性证明。
- 可由控制器以 headed 真实窗口匿名 context 代跑（headless 会被平台 bot 防护拦截）。

### 大学生认证（用户自查）

- `university.aliyun.com` 走支付宝认证（独立于天池实名）；卡获奖资格与 1 个月 Qoder Pro；接口判不出来，须用户本人确认。
# Task 14 报告：项目 Skill、Repo Wiki 与证据模板（控制器合并）

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 14，行 1056–1081）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`
- BASE：`task-13-head`（72 文件 manifest，编辑前 `sha256sum -c` RC=0 / 72 OK / 0 FAILED，控制器与 docs 子代理各核一次）
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库，全程无 git 命令）
- 执行模型：**CONTROLLER-HYBRID（R14-1 分支①）**——控制器亲自调用宿主级 skill-creator / knowledge-plan 创建 `.qoder/` 产物；docs 子代理只写三个 docs/ 模板（文件不相交，并行）。

## R14-1 分支裁定（谁调用了官方流程）

- **skill-creator**：控制器经 Skill 工具调用一次，加载其官方创建流程指引；两个 SKILL.md 均在该流程下 authored + 按 Step 5 清单 validate。skill-creator 是流程指引型技能（非逐文件生成器），一次调用覆盖两个技能的创建过程。
- **qoder-repowiki:knowledge-plan**：控制器经 Skill 工具调用，现读其当前 schema（`version: 1`、`repowiki.documents` 页面白名单、`scope` 本期不支持），据此 author wiki_plan.yaml。
- **docs 子代理**：background general-purpose（agentId ageneral-purpose-c539c25767f45a41），范围仅三个 docs 模板，未碰 `.qoder/`、未调 skill-creator/knowledge-plan、未跑 /skills、未派生子代理、未跑 git。子报告：`task-14-docs-subreport.md`（状态 DONE）。

## Step 1：QA Skill（studyhack-qa）

产物：`.qoder/skills/studyhack-qa/SKILL.md`（5729 B，114 行）。

- frontmatter **只含** `name: studyhack-qa` + 单行 `description`（333 字符，≤1024）。无多余字段。
- 目录内仅 SKILL.md，无 README/CHANGELOG 等冗余文件；0 个 TODO；body < 500 行。
- R14-2 六条硬要求逐条覆盖：
  1. 现读 `functions/config.ts` 的 `APP_VERSION`（workflow §1，明令不硬编/不抄历史值）；
  2. 跑 `npm run verify` 取真实退出码（§2，spawnSync result.status、null→1、读 manifest overallRc + 每步 rc + 真实 e2e 计数，0/0 不算过）；
  3. 逐张 Read 截图（§3，明令存在性≠review，引 rendered-artifact-visual-verification 纪律）；
  4. Deno/云端记为「未验证」（§5，本机无 Deno、云属 Task 16 授权）；
  5. **拒绝把 HTTP 200 当功能通过**（The Iron Rule + §6，须浏览器主流程 + 证据核对 + 截图目视）；
  6. **不执行发布**（Overview + §6 + Never，发布属 studyhack-release + 授权）。

## Step 2：release Skill（studyhack-release）

产物：`.qoder/skills/studyhack-release/SKILL.md`（6027 B，118 行）。

- frontmatter **只含** `name: studyhack-release` + 单行 `description`（414 字符，≤1024）。目录内仅 SKILL.md，0 TODO，body < 500 行。
- R14-3 固定顺序逐条覆盖（The Fixed Order 六阶段）：
  1. QA 全绿（§1，调 studyhack-qa 要求 PASS）→
  2. 比对 dist manifest（§2，SHA-256/字节/gzip、200/350 预算、禁用词、Secret 不泄漏）→
  3. **请求云操作/发布授权——STOP AND ASK**（§3，硬门，未答不动）→
  4. 使用 sites-hosting（§4，引 sites:sites-hosting，.qoder.site 由工具生成不手写）→
  5. 未登录浏览器主流程验收（§5，public-smoke 仅授权后对公网跑）→
  6. 保存版本与截图（§6，APP_VERSION 现读、引证据路径不重抄数字）。
- QCA/PAT、Secret、数据库迁移**各自独立确认**（§3 三条独立子门）；任一未验证写入「已知限制」（Known Limitations 节）。Never 节钉死不自动发布/发帖、不开 QCA/PAT、不装 Deno、不打印 Secret、不复制旧仓数据。

## Step 3：Repo Wiki 计划（knowledge-plan）

产物：`.qoder/repowiki/wiki_plan.yaml`。

- 经 knowledge-plan 现读当前 schema 后创建：顶层 `version: 1`；页面白名单走 `repowiki.documents[{title, goal, parent, hints}]`；**无 `scope` 块**（schema 明示本期不支持）。
- **只登记五个页面**（均 `parent: ""` 顶层）：产品闭环 / 架构 / 证据校验 / 持久化与差分 / QA 与发布。
- 结构校验（node 实测）：VERSION_LINE=`version: 1`；TITLE_COUNT=5；SCOPE_LINES=0；HINT_COUNT=42；MISSING_HINT_PATHS=[]（42 条 hint 路径全部现读存在）；PARENT_EMPTY_COUNT=5。
- 本任务**只建计划，不生成全量 Wiki**（R14-4：核心页面完成后才生成/刷新）。

## Step 4：可发现性与实际调用（硬门）——状态：DONE（已打勾，2026-11-07 18:36–18:41 实调）

- **可发现性已解决**：会话恢复后宿主已加载两个项目技能，`studyhack-qa` 与 `studyhack-release` 均出现在本会话 available-skills 清单（独立评审会话亦确认两者可见）。R14-6 原先的「宿主不热重载」阻塞随会话恢复消除，无需用户再键入 reload。
- **经技能机制实调一次 `studyhack-qa`**：控制器经 Skill 工具调用 `studyhack-qa`（成功加载其 SKILL.md 正文），并按其六步工作流完成一次真实验收：
  1. 现读 `functions/config.ts`：`APP_VERSION='0.1.0'`、`DAILY_COMPARE_LIMIT=60`、`GLM_MODEL='glm-4-flash'`。
  2. `npm run verify` 真实退出码 **RC=0**；manifest `artifacts/20261107T103710Z-verify/manifest.json` overallRc=0，五步 rc 全 0（test 1726ms / typecheck 1786ms / build 572ms / checkDist 172ms / run-all 102804ms）；e2e overallRc=0、48/48、五 suite 全 PASS（library 10、matrix 12、follow-up 12、states 10、accessibility 4）。
  3. 逐张 Read 核心截图 10 张（覆盖五 suite、桌面+移动、三主流程、429/抽屉/焦点负控）：样本/真实标识清晰、未知格诚实、证据抽屉连续原文高亮、移动无页面级溢出、429 缓存保留告警诚实；无截断/对比度/空白/布局缺陷。其余 41 张分支变体的逐张+冻结七面验收属 Task 15 Step 4 专职交付，本轮不冒充已全查。
  4. 证据核对：五 suite failures=0；sample/offline 场景 compareCalls=0（示例不调真实模型）；console 错误与 declaredResourceErrors 完全一致（均为负控故意 429，无未解释错误）；三个导出（export-matrix.csv / export-papers.csv / export-project.md）可解析且带真实内容；drawerMarks 为连续逐字摘要原文。
  5. 未验证清单：Deno/edge 运行时兼容、云端配额 fail-closed 对真实库、公网未登录主流程、Secret GLM_API_KEY 部署接线（均 Task 16 授权范围）。
  6. 判定：**PASS**（链绿 + 浏览器主流程实跑 + 核心截图目视 + 证据核对）。
- **独立评审**（reviewer #2，144399ms）：VERDICT A（spec）✅、VERDICT B（quality）Approved；Critical=0、Important=0、Minor=5。三个 targeted spot-check 确认引用常量/脚本行为/49 个引用路径全真实。
- **评审后 minor 打磨**（控制器应用评审建议之 4 项实质项，均白名单内、非 load-bearing，无需复审席）：qa SKILL.md suite 列表加「现读 run-all-summary.json 确认」；qoder-evidence.md 删除死的首个 `ec=$?;`；rehearsal.md「途径」改「路演」；VALIDATION.md 真实模型调用行状态改 `<未验证 / 实测>` 并澄清理由。第 5 项（行尾换行）按 Task 13 先例接受为 cosmetic 不改。评审包 task-14-review-package.diff 保留评审所见字节；冻结快照为打磨后最终字节，差集即上述 4 项评审建议。

## docs 分支（子代理 DONE，控制器复核）

三个模板（均含 `<...>` 填写位，非已完成报告，无伪造本轮数字）：
- `docs/VALIDATION.md`（8398 B，116 行）：实测/推断/未验证三分；构建指纹表（productName/APP_VERSION/dist/SHA-256/字节/gzip）；浏览器四面（桌面+移动+console+截图目视）；公网仅授权后未登录；Deno/云端未验证如实列；引真实 artifacts 路径并标注示例数字属该轮不得抄。
- `docs/competition/qoder-evidence.md`（5938 B，82 行）：SDD 台账/简报/报告/快照/评审包链接位；五个工作流（subagent-driven-development/TDD/systematic-debugging/verification-before-completion/rendered-artifact-visual-verification）；恢复模式四阶段；不编造数字/排名、排行榜不作社会效益证据。
- `docs/competition/rehearsal.md`（6977 B，89 行）：三主流程脚本（30 秒示例 / 3 分钟真实检索筛选比较导出 / 复访本地状态+手动追新）；未登录自测清单；已知限制话术。

控制器独立复核（trust but verify，实测）：
- `.qoder/rules/product.md`、`.qoder/rules/delivery.md` 存在；
- `functions/core/export.ts` 导出名精确：`papersToCsv`(:20)、`matrixToCsv`(:31)、`projectToMarkdown`(:39)；
- browser-evidence.json 三字段 `compareCalls`/`consoleMessages`/`declaredResourceErrors` **真实存在**（嵌套于 `scenarios[]`，scenario0 实测 compareCalls=0、consoleMessages=[]、declaredResourceErrors=[]；顶层键为 baseUrl/generatedAt/scenarios/failures）；
- qoder-evidence.md 引用的真实示例文件全部存在：task-13-head.sha256 / task-13-report.md / task-13-review-package.diff / task-14-brief.md / task-11-controller-worksheet.md / task-10-fix-1-*（brief/head.sha256/re-review/re-review-package.diff）。
- 子代理编辑后重跑 BASE：RC=0 / 72 OK / 0 FAILED，三新文件不在 manifest（clean creates）。

## 文件白名单自检

- 新建 6 个，全部白名单内：`.qoder/skills/studyhack-qa/SKILL.md`、`.qoder/skills/studyhack-release/SKILL.md`、`.qoder/repowiki/wiki_plan.yaml`、`docs/VALIDATION.md`、`docs/competition/qoder-evidence.md`、`docs/competition/rehearsal.md`。
- `docs/competition/` 为本轮新建目录（白名单隐含）；快照源集根含 `docs`，会自动收录。
- 未改产品代码、未装依赖、未做云操作、未跑 git、未自动发布/发帖、未生成全量 Wiki。
- BASE manifest 覆盖的 72 个文件零改动（docs 子代理编辑后重核 RC=0；控制器创建 `.qoder/` 产物均为 clean create，不在 72 文件内）。

## 已知限制

1. **Step 4 已 DONE**（会话恢复后宿主加载技能，控制器经 Skill 机制实调 studyhack-qa 一次并得 PASS，见上）；不再待用户 reload。
2. 三个 docs 为填写位模板，本轮未跑 verify/浏览器验收填真实数字（设计如此，非 docs 职责）；后续验收轮按填写位现读采集。
3. Wiki 仅建计划，未生成全量页面（R14-4 要求核心页面完成后再生成）。
4. 本机无 Deno，云端兼容性验证保留至 Task 16 授权环境。

## 回控制器

- 状态：DONE（六产物完成且校验通过；独立评审 Approved；Step 4 经技能机制实调 studyhack-qa 得 PASS，硬门已闭）
- 一行摘要：skill-creator×2 + knowledge-plan 由控制器亲自调用，六个白名单产物创建并校验通过；评审 Approved（0 Crit/Imp）；会话恢复后宿主加载技能，控制器实调 studyhack-qa 一次完成验收（verify RC=0、48/48、核心截图目视、证据核对）⇒ Step 4 硬门闭。
- concerns：见「已知限制」2–4（docs 为模板、Wiki 仅计划、无 Deno）；Step 4 已闭，无遗留硬门。
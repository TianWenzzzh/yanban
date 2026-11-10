# Task 14 简报：项目 Skill、Repo Wiki 与证据模板

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 14，行 1056–1081）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`
- Base snapshot：`task-13-head`（Task 13 关闭时创建；**派发前确认清单 `task-13-head.sha256` 存在**，从项目根 `sha256sum -c` 全 OK 才许编辑）。本 brief 为预起草，BASE 名以 Task 13 实际快照为准。
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`；**非 Git 仓库**：禁止任何 git 命令。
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

## 计划 Task 14 原文

### Task 14: 项目 Skill、Repo Wiki 与证据模板

**Files:**
- Create: `.qoder/skills/studyhack-qa/SKILL.md`, `.qoder/skills/studyhack-release/SKILL.md`
- Create: `.qoder/repowiki/wiki_plan.yaml`
- Create: `docs/VALIDATION.md`, `docs/competition/qoder-evidence.md`, `docs/competition/rehearsal.md`

**Interfaces:**
- Produces: `/studyhack-qa`、`/studyhack-release` 两个可发现工作流。

- [ ] **Step 1: 通过官方 Skill 流程创建 QA Skill**
调用 `skill-creator`，参数明确项目目录和名称 `studyhack-qa`。frontmatter 只含必需的 `name` 和单行 `description`。正文要求：读取当前版本、执行 `npm run verify`、检查截图、记录未执行 Deno/云端检查、拒绝把 HTTP 200 当功能通过；不执行发布。

- [ ] **Step 2: 创建 release Skill**
同样通过 `skill-creator` 创建 `studyhack-release`。正文固定顺序：QA 全绿 → 比对 dist manifest → 请求云操作/发布授权 → 使用 sites-hosting → 未登录浏览器主流程 → 保存版本与截图。QCA/PAT、Secret、数据库迁移各自需要独立确认，任一未验证必须写入限制。

- [ ] **Step 3: 通过 knowledge-plan 建立 Wiki**
调用 `qoder-repowiki:knowledge-plan`，以当前 0.5.5 Schema 创建 `version: 1` 起步的计划，只登记产品闭环、架构、证据校验、持久化/差分、QA/发布五个页面；不使用旧版 `scope` 字段。核心页面完成后再生成/刷新 Wiki。

- [ ] **Step 4: 验证可发现性和实际调用**
Run: 在 Qoder 中执行 `/skills reload` 和 `/skills list`；若当前宿主不支持热重载，则重开该项目会话。
Expected: 两个 Skill 均出现，并实际调用一次 `studyhack-qa` 完成验收。未实际调用前不得在完成清单打勾。

## 控制器裁决（派发前已定 / 派发时须确认）

**R14-1（执行模型：Skill/Wiki 创建可能须控制器层执行）**：`skill-creator` 与 `qoder-repowiki:knowledge-plan` 是本宿主会话的 user-invocable skills。实施子代理能否正确调用 Skill 工具与 repowiki MCP 须在**派发时确认**：
- 若子代理有 Skill 工具与 repowiki MCP 访问 ⇒ 子代理按计划调用，控制器复核产物。
- 若子代理无此访问 ⇒ **控制器亲自调用** skill-creator / knowledge-plan 创建产物，子代理只负责 docs/ 证据模板与复核清单；此分支在派发时由控制器现读子代理工具面后裁定，不在 brief 里硬编。
- 为何：Skill/Wiki 创建是宿主级工具动作，强行让无访问的子代理做会失败或伪造。若判错代价：产物未真正经官方流程创建——控制器复核 frontmatter/ schema 可发现。

**R14-2（QA Skill 正文硬要求，逐条）**：`studyhack-qa/SKILL.md` frontmatter 只含 `name: studyhack-qa` + 单行 `description`（不含多余字段）。正文必须要求：
1. 读取当前版本（`functions/config.ts` 的 `APP_VERSION` 现读，不硬编）；
2. 执行 `npm run verify`（Task 13 产物）并取真实退出码；
3. 检查截图（逐张 Read，非仅存在性）；
4. 记录未执行的 Deno/云端检查为「未验证」（本机无 Deno，云属 Task 16 授权）；
5. **拒绝把 HTTP 200 当功能通过**（须浏览器主流程 + 证据核对）；
6. **不执行发布**（发布属 release Skill + 授权）。

**R14-3（release Skill 正文固定顺序，逐条）**：`studyhack-release/SKILL.md` frontmatter 只含 `name` + 单行 `description`。正文固定顺序：
1. QA 全绿 → 2. 比对 dist manifest（SHA-256/字节）→ 3. **请求云操作/发布授权**（停下问，不自动）→ 4. 使用 sites-hosting → 5. 未登录浏览器主流程验收 → 6. 保存版本与截图。
- QCA/PAT、Secret、数据库迁移**各自独立确认**；任一未验证必须写入「已知限制」。不自动发布/发帖。

**R14-4（Wiki 计划 schema）**：`.qoder/repowiki/wiki_plan.yaml` 用当前 0.5.5 Schema、`version: 1` 起步；**只登记五个页面**：产品闭环、架构、证据校验、持久化/差分、QA/发布。**不使用旧版 `scope` 字段**。派发时经 knowledge-plan 现读 schema 确认字段形态（不凭记忆写 yaml）。核心页面完成后才生成/刷新 Wiki（本任务只建计划，不强制生成全量 Wiki）。

**R14-5（证据模板内容）**：
- `docs/VALIDATION.md`：验收口径——实测/推断/未验证三分；每轮构建指纹表（productName/APP_VERSION/dist 清单/SHA-256/字节/gzip）；浏览器验收覆盖桌面+移动+console+截图目视；公网仅授权后未登录验收；Deno/云端未执行如实列出。引用 artifacts 证据文件名，不重抄过期数字。
- `docs/competition/qoder-evidence.md`：Qoder 过程举证模板——SDD 台账/简报/报告/快照清单/评审包链接位；工具使用（subagent-driven-development/TDD/systematic-debugging/verification-before-completion/rendered-artifact-visual-verification）；恢复模式（代理失败→控制器实测→done/remaining 映射→新代理续跑）。**不编造数字/排名**；排行榜数字不作社会效益证据（项目记忆约束）。
- `docs/competition/rehearsal.md`：路演排练模板——30 秒示例核对摘要证据 / 3 分钟真实检索筛选比较导出 / 复访本地状态+手动追新 三主流程脚本；未登录自测清单；已知限制话术。

**R14-6（Step 4 实调硬门）**：两个 Skill 创建后须 `/skills reload` + `/skills list` 确认出现（宿主不支持热重载则重开会话——此动作须控制器/用户层，子代理无法重开宿主会话，派发时裁定由谁执行）。**必须实际调用一次 `studyhack-qa` 完成验收**才算 Step 4 通过；未实调不得打勾。实调由控制器在 Task 14 复核阶段执行（子代理报告里标「待控制器实调」）。

## 文件白名单（超出即违规）

- 新建：`.qoder/skills/studyhack-qa/SKILL.md`、`.qoder/skills/studyhack-release/SKILL.md`、`.qoder/repowiki/wiki_plan.yaml`、`docs/VALIDATION.md`、`docs/competition/qoder-evidence.md`、`docs/competition/rehearsal.md`
- 只读：`functions/config.ts`（APP_VERSION）、`scripts/verify.mjs`（Task 13 产物，引用）、`docs/superpowers/**`、`.superpowers/sdd/**`（台账/报告链接）、其余 src/tests/e2e
- 禁止：改产品代码、装依赖、云操作、git、自动发布/发帖、生成全量 Wiki（本任务只建计划）。

## 验证与报告契约

1. 两个 SKILL.md frontmatter 只含 name+description；正文逐条覆盖 R14-2/R14-3。
2. wiki_plan.yaml 经 knowledge-plan 现读 schema 创建，version:1、五页面、无 scope。
3. 三个 docs 模板内容覆盖 R14-5，引用真实 artifacts 路径（不重抄过期数字）。
4. `/skills list` 两个 Skill 可见（控制器/用户层执行，子代理标待确认）；studyhack-qa 实调由控制器复核阶段执行。
5. 完整报告写入 `.superpowers/sdd/2026-11-06-studyhack-workbench/task-14-report.md`：执行经过、谁调用了 skill-creator/knowledge-plan（R14-1 分支）、产物路径、frontmatter/schema 核对、Step 4 实调状态（已调/待控制器调）、已知限制、文件清单。
6. 回给控制器仅：状态、一行摘要、concerns 列表。不要贴整份报告。
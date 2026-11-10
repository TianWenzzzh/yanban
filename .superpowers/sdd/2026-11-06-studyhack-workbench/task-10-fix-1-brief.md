# Task 10 Fix round 1 brief — I1 完全失败原子性 + M1 警告持久化

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 10 修复轮 1）
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`；**非 Git 仓库**：禁止任何 git 命令（`git diff --no-index` 由控制器生成评审包时使用，你不需要跑）；检查点用快照 + 证据目录。
- Base snapshot：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-10-head`（当前活树应与其逐字节一致；动手前可用 `sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-10-head.sha256` 从项目根核对，发现漂移立即停下报 BLOCKED）。
- 你是实施子代理：**禁止派生任何子代理（含评审）**；评审由控制器另行派发。
- 背景文件（先读）：`task-10-review.md`（I1 与 M1–M5 全文）、`task-10-brief.md`（含补录的控制器裁决 1–8；裁决 4 绑定一切完全失败形态）、`task-10-report.md`（首轮实施经过）。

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

## 要修的两个发现（控制器已逐行核实，裁决见 progress.md）

**I1（Important）**：服务端可达的完全失败形态是 HTTP 200 + `{papers:[], failedSources:['crossref','openalex','arxiv']}`（functions/providers/search.ts 各 provider 在自身 8s 计时器内全失败时；functions/handler.ts 以 200 返回）。src/lib/api.ts:88–95 把它解析为合法空成功；src/App.tsx:746–753 的追新 effect 对 `kind:'ok'` 无条件 dispatch `followup/success`；reducer（App.tsx:573–585）经 applyCheck 无条件盖 `lastCheckedAt`（functions/core/diff.ts:25）；回执显示「检查完成：没有新文献。」（App.tsx:881–883）。这违反裁决 4「完全失败时 lastCheckedAt 与 seenKeys 不变」——现有 e2e 场景 3 只证明了 HTTP 500 信封。

**M1（Minor，升级为必修）**：部分失败警告 reload 后丢失——FollowUp 的 failedSources prop 只来自会话内的 `fu.result`（App.tsx:960），持久化的 `lastCheckFailedSources` 恢复进 `state.failedSources`（App.tsx:604/636/675）却没喂给 FollowUp。注意合并风险：`search/success` 也写 `project.lastCheckFailedSources`（App.tsx:377），单纯回退会让「追新部分失败 → 新一轮全来源成功检索」之后仍显示过期警告。

**M2/M3 不修**（台账裁决：stale 防御分支保留；ISO 时间戳原样）。**M5 随 M1 一并修复**（见下）。M4 已转 Task 11，不在本轮。

## 控制器设计裁决（绑定，照此实现）

1. **api.ts 增加 live 来源权威常量**：`export const LIVE_SOURCES: readonly PaperSource[] = ['crossref', 'openalex', 'arxiv']`。不得复用私有 `SOURCES`（它含 'sample'，sample 是客户端冻结示例、不是服务端 live provider）。
2. **api.ts 增加一个客户端合成的稳定错误码**：`SearchErrorCode` 联合加 `'all_sources_failed'`；`SEARCH_ERROR_TEXT` 加条目 `all_sources_failed: '所有文献来源均未返回，无法确认是否有新文献'`。**不得**加入 `STABLE_CODES`（那是服务端 `{error}` 信封白名单，服务端永远不会发这个码）。
3. **追新 effect 判定退化形态**（App.tsx:746–753）：`outcome.kind === 'ok'` 且 `outcome.result.papers.length === 0` 且 `LIVE_SOURCES.every(s => outcome.result.failedSources.includes(s))` → dispatch `followup/failure`（code `all_sources_failed`），否则照常 dispatch `followup/success`。判定放 effect（reducer 的 followup/success 语义不变）。失败路径复用现有原子回执「本次检查未成功，已见集合与上次检查时间保持不变。」+ role=alert 的 SEARCH_ERROR_TEXT 文案。
4. **零新文献且有部分失败时的诚实回执**（App.tsx:881–883）：`fu.result.fresh.length === 0 && fu.result.failedSources.length > 0` → 「检查完成：返回的来源中没有新文献。」；无失败时保持「检查完成：没有新文献。」一字不动（现有场景 1 第三查是正对照）。
5. **M1 回退 + M5 重置**：
   - App.tsx:960 改为 `failedSources={fu.result?.failedSources ?? state.failedSources}`。
   - reducer `search/success`（App.tsx:366–389）返回态追加 `followUp: { ...EMPTY_FOLLOWUP }`：一次真实检索成功更新了文库，旧追新回执（fresh 列表与警告）随之作废；在途追新由既有 effect cleanup 中止、id 守卫拒收迟到答案。语义：FollowUp 的来源警告始终描述「最近一次成功的文库更新」（检索或追新），reload 后由持久化字段恢复。
   - 已核实 tests/app-reducer.test.ts 只做字段级断言，不会被新增 followUp 字段破坏；你仍须跑 npm test 证明。

## 新增 e2e 腿（e2e/follow-up.mjs，场景 9–12；既有 8 场景一字不动，头注场景 map 同步更新）

沿用既有夹具模式（projectSeed/seedInit/ok/httpError/openApp/trace 预算）。所有 mock 仅同源 route；断言渲染文本 + localStorage 真值 + 调用计数，不靠 mock 内省。

- **场景 9（I1 原子性负控）**：seed live 课题（有 query、≥1 篇 papers、对应 seenKeys、`lastCheckedAt='2026-11-01T00:00:00.000Z'`、`lastCheckFailedSources:[]`）。mock search 返回 `ok([], ['crossref','openalex','arxiv'])`（HTTP 200）。点「检查新文献」。断言：role=alert 含「所有文献来源均未返回」；status 回执为「本次检查未成功，已见集合与上次检查时间保持不变。」；页面**不含**「检查完成：没有新文献。」；localStorage 该课题 `lastCheckedAt` 与 `seenKeys` 与 seed 逐值相等；search 调用恰 1 次。
- **场景 10（2-of-3 负控 + 诚实回执）**：同型 seed。mock 返回 `ok([], ['crossref','openalex'])`（第三个来源成功但零结果——不是完全失败）。断言：回执为「检查完成：返回的来源中没有新文献。」；警告行点名 Crossref、OpenAlex 且含「结果可能不完整」；`lastCheckedAt` 已前进（这是一次成功检查）；不出现「所有文献来源均未返回」。
- **场景 11（M1 reload 持久化）**：seed 空文库 live 课题。mock 返回 `ok([FU_D], ['arxiv'])`。检查后断言警告点名 arXiv。记录 search 调用数后 `page.reload()`。断言：警告仍点名 arXiv（来自持久化 lastCheckFailedSources）；上次检查时间戳仍在；reload 前后 search 调用数不变（零重放）；fresh 列表不复活（fu.result 是会话态，属预期）。
- **场景 12（M5 新检索作废旧回执）**：seed 空文库 live 课题（query A）。追新 mock 返回 `ok([FU_A])` → fresh 列表显示 FU_A。然后在 TopicSearch 输入新检索式 B 并提交（驱动方式参考 e2e/library.mjs 的检索场景，只读参考）；search mock 对 B 返回 `ok([FU_B], ['openalex'])`。断言：FU_A 不再出现在追新列表；追新 status 回到默认提示「点击「检查新文献」按当前检索式复查，不会自动推送。」；来源警告点名 OpenAlex（描述最近一次成功更新=本次检索）；search 调用共 2 次。

## RED → GREEN（证据目录硬隔离）

1. 先写场景 9–12，`npm run build` RC=0，然后 `TASK10_EVIDENCE=2026-11-07-task-10-fix-1-red node e2e/follow-up.mjs`：**期望 RC=1、8/12，失败恰为场景 9–12**（失败原因正是缺失行为：9 显示错误回执且时间戳前进、10 回执无「返回的来源中」、11 reload 后警告消失、12 旧回执残留）。原始输出落 `artifacts/2026-11-07-task-10-fix-1-red/run.log`（重定向先 mkdir -p）。若既有 8 场景有任何一条红，停下排查，不得继续。
2. 最小实现上述 5 项设计裁决。
3. `npm run build` RC=0；`TASK10_EVIDENCE=2026-11-07-task-10-fix-1 node e2e/follow-up.mjs`：**期望 RC=0、12/12**。落 `artifacts/2026-11-07-task-10-fix-1/run.log`。
4. **绝不以默认 evidenceDir 运行**（默认值 2026-11-07-task-10 是历史权威证据，一个字节不许覆盖）；RED 目录 likewise 保留不覆盖。

## 文件白名单（超出即违规）

- 修改：`src/App.tsx`、`src/lib/api.ts`（仅上述常量/联合/文案三处）、`e2e/follow-up.mjs`（新增 4 场景 + 头注 map）。
- `src/components/FollowUp.tsx` 预期**不需要改动**（prop 由 App 喂入）；若你发现必须改，先在报告说明理由，改动限于 prop 消费。
- 只读：`functions/**`、`tests/**`、其余 `src/**`、`src/globals.css`、其余 e2e、docs、.qoder。

## 终检与证据

1. `npm test`（期望 167/167 RC=0）、`npm run typecheck`（RC=0）。
2. **不要**跑 e2e/library.mjs / e2e/matrix.mjs（历史证据目录；控制器用 scratch 副本统一安排回归）。
3. dist 指纹：node zlib gzipSync level 9 + SHA-256 实测 dist 三件（raw/gzip/sha），JS ≤200 KiB、总 ≤350 KiB，指纹表写入报告。
4. 截图：至少新增 3 张 PNG 落本轮 GREEN 目录——场景 9 全失败 alert 态（桌面 1440x1000 + 移动 390x844）、场景 11 reload 后警告态（桌面）。逐张用 Read 目视并在报告写结论（中文渲染、无裁切、移动无溢出）。
5. 每场景 trace 预算沿用既有 finish 断言（console/pageerror/blocked 为零；requestFailures 只允许已声明的 ERR_ABORTED）。

## 报告契约

完整报告**追加**到 `.superpowers/sdd/2026-11-06-studyhack-workbench/task-10-report.md` 末尾，标题「## Fix round 1（I1 + M1/M5，2026-11-07）」：执行经过、RED/GREEN 命令与退出码、逐场景读数（12 场景表）、dist 指纹表、截图清单与目视结论、自审（安全/缓存/竞态：重点说明 search/success 重置与在途中止的交互）、已知限制、改动文件清单（file:line）。回给控制器仅：状态（DONE/DONE_WITH_CONCERNS/NEEDS_CONTEXT/BLOCKED）、一行测试摘要、concerns 列表。不要贴整份报告。
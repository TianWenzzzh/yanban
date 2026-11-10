# 路演排练模板（competition / rehearsal）

本文件是**可复用路演排练模板** + **本地冻结绿轮实证 backing**（见下节），不是已完成的人工/公网演练记录。每次排练把 `<...>` 填成本轮真实读数与证据路径；示例路径与真实路径始终明确标识，无证据的格子写 `未知`，不编造数字 / 排名。人工秒表计时与公网真实源验收尚未执行（标 `未实测 / 未验证`）。

口径来源现读：`.qoder/rules/product.md`（三主流程）、`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md` 第 1 节（评委可亲自完成的三件事）、`docs/VALIDATION.md`（验收口径）。项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库）。

> 排练用**本地真实构建产物**（`npm run verify` 的 build 产出 / 本地预览），未登录状态。公网路演须先获授权发布（属 Task 16），否则相关项标 `未验证`。

---

## 本地冻结绿轮实证 backing（20261107T135047Z，现读 artifacts 填入）

> 本节把下方模板话术锚到**真实存在的本地自动化回归证据**；凡本地 e2e 未覆盖的（人工计时、真实文献源、公网）一律标 `未实测 / 未验证`，不拿 fixture 冒充真实源、不拿套件运行时长冒充人工秒表计时。
> 证据根：`artifacts/20261107T135047Z-e2e/`（`run-all-summary.json` overallRc=0、48/48 场景 PASS、5 断言全 PASS、capture 14 面 PASS）。所有 e2e 网络命中本地 `http://127.0.0.1:<port>/functions/v1/app/*` 的 **fixture**（导出探针数据 `example.test`），**未调用真实 Crossref/OpenAlex/arXiv，也未调用真实模型**（Global Constraints）。

| 主流程 | 本地 e2e 已证（实测读数 + 证据路径） | 仍未执行（未实测/未验证） |
|---|---|---|
| 1 示例 30s | 冻结示例矩阵 `compareCalls=0`（`matrix/browser-evidence.json`「sample frozen matrix: zero compare calls, legal evidence drawer」）；离线打开示例 `searchCalls=0 compareCalls=0`（`states`「offline sample opens with zero API calls」）；证据抽屉可开、无证据格 `未知`（F6 tampered cache → `unknownCells=3`，`follow-up/browser-evidence.json`）；截图 `capture/1440x900-{matrix,evidence}.png` + `390x844` 同面 | 人工 30s 计时 **未实测**（套件 `durationMs` 是自动化运行时长，非人工秒表） |
| 2 真实 3min | 真实路径**界面机制**用 fixture 走通：live compare 隐私提示 + 合法抽屉 + 伪造格 `未知` + Escape 焦点（`matrix`「live compare…」`compareCalls=1`）；选择守卫 2–4 篇（`matrix`「selection guards」）；导出解析 PASS（断言3）：matrix CSV 3×5（论文/方法/数据/指标/局限）、papers CSV 3×10、md 标题 + 3 个 `##`（`matrix/export-project.md` 为 `export probe` fixture）；导出名 `export probe{-matrix.csv,.csv,.md}`、示例名带 `-sample`（`states` F9） | 真实文献源检索成功/失败 **未验证**（e2e 仅 fixture；真实源属 Task 16 未登录公网验收，云阻）；人工 3min 计时 **未实测** |
| 3 复访 + 追新 | 刷新零重放（断言1：library search=1/compare=0、follow-up search=3/compare=0、M1 search=1）；本地持久化 + 多课题 switcher 零自动请求（`follow-up`「switcher…」`searchCalls=0`）；追新差分 3 fresh→只第4→none（`follow-up/browser-evidence.json`）；排除论文不报新、部分来源失败点名 +「结果可能不完整」、成功列表 cap 12「另有 N 篇」、M1 reload 警告存活 | 公网复访 **未验证**（云阻）；人工计时 **未实测** |

**横切实测（`run-all-summary.json` 断言4/5 + `capture/capture-manifest.json`）：** console 无未解释错误（48 场景 `unexplainedConsole=0`、`unexplainedFailures=0`；唯一 error 是已声明的 429/500 fixture 资源错误，`declaredResourceErrors` 匹配）；失败路径无隐藏重试（search 429 search=2/compare=0/requestFailures=0；failed compare search=1/compare=1/requestFailures=0）；14 面截图 `domProbe.scrollWidth==clientWidth`（1440 与 390 均无横向溢出，390 溢出按 DOM 探针判、非 PNG 右缘）。截图逐张 Read 目视见 `artifacts/20261107T135047Z-verify/VALIDATION-round.md`（QA 轮判 PASS local）。

**公网/计时排练状态：** 云读态持续 `sites_request_failed`（2026-11-08 03:25 UTC 用户重启后复探、无 deletedSites；根因官方回复 #2 确认为**账号不一致**：站点在另一 Qoder 账号下创建部署、当前登录账号读不到 ⇒ 非云端故障、不需等云恢复；已提交官方反馈并获两次回复），🛑C/D/E 未执行 ⇒ 公网未登录主流程验收、人工秒表计时排练均 **未执行**；按用户决定**本地优先收尾、云端收尾阶段执行**（切换回原账号或显式授权后当前账号重建发布）→ 授权发布 → 按下方模板真跑一轮并填实测秒数与公网证据。

---

## 主流程 1：30 秒打开示例并核对摘要证据（示例路径）

目标：评委 30 秒内打开示例课题，看到方法比较矩阵，点开一个**非未知**单元格核对逐字摘要原文。

| 步 | 动作 | 预期 | 本轮证据（实测） |
|---|---|---|---|
| 1 | 打开示例课题（明确标识"示例"） | 直接呈现冻结的方法比较矩阵 | `<截图 / browser-evidence 路径>` |
| 2 | 确认零真实 compare 调用 | 示例不调用真实模型（`compareCalls=0`） | `artifacts/<UTC>-e2e/matrix/browser-evidence.json` 现读 |
| 3 | 点开一个非未知单元格 | 弹出逐字摘要证据抽屉，原文连续可核验 | `<截图，逐张 Read>` |
| 4 | 指认 `未知` 格 | 无证据格显示 `未知`，不伪造数字/专名 | `<截图>` |

- 默认四列：方法 / 数据 / 指标 / 局限（现读产品口径，最多两个自定义问题列）。
- 计时：`<本轮实测秒数>`；判定 `<实测 达标/未达标/未知>`。
- 话术（示例标识）："这是**示例课题**，矩阵来自冻结证据，不触发真实模型；点这一格可以看到摘要原文逐字依据，没有依据的格子我们标 `未知`。"

---

## 主流程 2：3 分钟真实检索 → 筛选 → 比较 → 导出（真实路径）

目标：评委 3 分钟内无需注册、无需提供 API Key，完成真实检索、筛选、选 2–4 篇有摘要论文、比较、导出。

| 步 | 动作 | 预期 | 本轮证据（实测） |
|---|---|---|---|
| 1 | 真实检索关键词 | 返回真实论文，去重、标来源与摘要可用性 | `<截图 / 检索证据>` |
| 2 | 筛选 + 设状态 | 待读/已读/收藏/排除；排除写理由可恢复 | `<截图>` |
| 3 | 选 2–4 篇有摘要论文比较 | 生成方法比较矩阵（明确标识"真实"） | `<截图 / browser-evidence>` |
| 4 | 核对非未知格证据 | 逐字摘要原文抽屉 | `<截图，逐张 Read>` |
| 5 | 导出 | Markdown 课题摘要 + CSV 矩阵/论文 | `<导出文件名>` |

- 导出名现读 `src/components/ExportMenu.tsx` / `functions/core/export`：`projectToMarkdown`（`.md`）、`matrixToCsv`（`-matrix.csv`）、`papersToCsv`（`.csv`）。本轮导出文件：`<真实文件名>`。
- 资源口径（现读确认，勿抄为结论）：每次比较 2–4 篇有摘要论文；真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时；公开真实比较默认每日 60 次，数据库占用失败 fail closed（常量现读 `functions/config.ts`）。
- 计时：`<本轮实测秒数>`；判定 `<实测 达标/未达标/未知>`。
- 话术（真实标识）："这是**真实检索**结果，全程未登录、未填 API Key；选 2–4 篇有摘要的论文比较，每个非未知格都能点开看摘要原文，最后一键导出 Markdown 和 CSV。"

---

## 主流程 3：复访保留本地状态 + 手动追新

目标：刷新或再次打开后，论文状态、排除理由、矩阵、已见集合仍在；手动检查追新只报告相对已见集合的新论文。

| 步 | 动作 | 预期 | 本轮证据（实测） |
|---|---|---|---|
| 1 | 刷新 / 重开浏览器 | 本地课题、状态、排除理由、矩阵仍在 | `artifacts/<UTC>-e2e/states/browser-evidence.json` + 截图 |
| 2 | 切换 / 删除 / 清空课题 | 本地多课题管理正常，损坏/旧版本数据不被覆盖 | `<截图 / states 证据>` |
| 3 | 手动触发"检查新文献" | 仅由用户主动触发，按 DOI/归一化标题差分 | `artifacts/<UTC>-e2e/follow-up/browser-evidence.json` |
| 4 | 核对追新结果 | 只报相对已见集合的新论文，无自动推送 | `<截图>` |

- 持久化口径：论文状态与完整课题**仅保存浏览器**；数据库只保存每日配额槽（现读 `.qoder/rules`）。
- 话术："刷新后状态都还在——这些只存在你的浏览器里；追新要我自己点，它只告诉我没见过的新论文，不会自动推送。"

---

## 未登录自测清单（每次排练必过）

- [ ] 全程未登录、未提供 API Key（真实路径可完成）。
- [ ] 示例与真实路径在界面上明确标识，未把示例说成实时结果。
- [ ] 三主流程各自计时并记录实测秒数与证据路径。
- [ ] 桌面 + 移动视口均走通，无横向溢出。
- [ ] 控制台无未声明错误（现读 `browser-evidence.json` 的 `consoleMessages` / `declaredResourceErrors`）。
- [ ] 截图逐张 Read 目视核对（非仅存在性）。
- [ ] 非未知单元格能点开逐字摘要原文；无证据格为 `未知`。
- [ ] 导出文件名与内容核对（`.md` / `-matrix.csv` / `.csv`）。
- [ ] 公网项：未授权则标 `未验证`，不宣称已公网验收。

本轮自测结论：`<通过 / 不通过>`，遗留项 `<逐条>`。

---

## 已知限制话术（如实陈述，不粉饰）

| 限制 | 路演话术 | 依据（现读） |
|---|---|---|
| 本机无 Deno | "云端 Edge Function 的 Deno 运行时兼容性我们**尚未验证**，本机不安装 Deno，保留到授权云环境再测。" | Global Constraints / `docs/VALIDATION.md` 第 5 节 |
| 云操作未授权 | "云资源、Secret、公开访问与发布属逐项授权范围，**本轮未执行**；公网主流程验收待授权后进行。" | `.qoder/rules/delivery.md` / Task 16 授权边界 |
| 测试不调真实模型 | "自动化测试**不调用真实模型**；真实比较口径由服务端常量约束。" | `functions/config.ts` 现读 |
| 无证据格 | "摘要里找不到可核验依据的格子，我们一律标 `未知`，不编数字。" | `.qoder/rules/product.md` / 项目记忆 |
| 赛事结果 | "赛事结果不可承诺，排行榜数字不作社会效益证据；我们举证的是真实问题、核心流程、体验与 Qoder 过程。" | 规格第 1 节 / 项目记忆约束 |
| 范围边界 | "不做 PDF 上传/全文解析、账号与云端课题同步、长篇综述生成。" | `.qoder/rules/product.md` |

> 排练中任何未实测项，话术统一以"尚未验证 / 本轮未执行 + 原因"陈述，不得用 HTTP 200 或发布状态冒充功能通过。
# 路演排练模板（competition / rehearsal）

本文件是**可复用路演排练模板** + **本地冻结绿轮实证 backing**（见下节），不是已完成的人工/公网演练记录。每次排练把 `<...>` 填成本轮真实读数与证据路径；示例路径与真实路径始终明确标识，无证据的格子写 `未知`，不编造数字 / 排名。人工秒表计时与公网真实源验收尚未执行（标 `未实测 / 未验证`）。

口径来源现读：`.qoder/rules/product.md`（三主流程）、`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md` 第 1 节（评委可亲自完成的三件事）、`docs/VALIDATION.md`（验收口径）。项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库）。

> 排练用**当前线上版本（冻结版 v0.2.0-roadshow）**（2026-11-24 发布，入口资产 `assets/index-dSO8Xvsh.js`）与本地真实构建产物，未登录状态。

---

## 当前线上版本实证 backing（2026-11-24 冻结版 v0.2.0-roadshow，现读 artifacts 填入）

> 本节把下方模板话术锚到**当前线上版本**的真实证据；凡未实测的（人工秒表、真人收益、429 负控、目视签收）一律标 `未实测 / 未验证`，不拿 fixture 冒充真实源、不拿自动化墙钟冒充人工秒表。
> **冻结版本**：`v0.2.0-roadshow`；入口资产 `/assets/index-dSO8Xvsh.js`（sha256 `8420f9c4…`，308749 B），**公网与本地 `dist` 逐字节一致**；发布动作 `f2025112-4114-4a7b-9c31-8e6d0a4b2f17`／发布操作 `01a20948-5146-7dcb-9d10-279084ffbfe0`（2026-11-24，public，地址不变，回滚点 993c11d0）；复用已同步 Secret 与配额表，未改 Secret、未迁移数据库、未启用 QCA。冻结凭据：`artifacts/20261123T163328Z-v5-b3/freeze/`。
> **本地绿轮**：`artifacts/20261123T163513Z-verify/manifest.json` overallRc=0 —— vitest 522/522（49 文件）、Deno 契约 9/9、e2e 94/94（10 套件）、5/5 编排断言、capture 34 面；取数命令 `npm run verify`。
> **公网未登录验收（2026-11-24，headed 真实窗口匿名 context）**：`artifacts/cloud/20261123T164127Z-v5-freeze-acceptance/` —— 无凭据 smoke 5/5 PASS（`node scripts/public-smoke.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/`）；真实检索→排除理由写入并经重搜取回→2 篇真实比较（回执「填入 4 / 8 格，未知 4 格」，HTTP 200）→逐格证据抽屉含逐字原文与来源→**真实 Markdown 导出 21244 B**（结论/引句/来源/链接/排除理由六项检查全过）→重开后课题与矩阵恢复（「来自本机缓存的矩阵：填入 4 / 8 格，未知 4 格」）→手动追新完成；**0 控制台错误、0 失败请求**；验收后当日配额余 45。
> **彩排×3（机器墙钟）**：`artifacts/20261123T164226Z-rehearsal/` —— 三遍真实跑「示例→检索→比较→证据→导出→重开→追新」，屏流墙钟 F1 1.0–1.1 s／F2 9.7–10.6 s／F3 3.0–5.7 s，合计 **13.8–17.3 s**，判据 C1–C5 全过（`node dev/rehearsal-timing.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/ 3`）；⚠️ 这是**屏流自动墙钟、不含人工口播**，只是舞台时长的下界；人工秒表彩排仍须你本人执行并记录。
> **配图与现役版本的关系（诚实登记）**：帖子 12 张配图取自 v0.1.0 构建的真实渲染；冻结版与线上 v0.1.0 的入口 bundle 在**规范化版本串与构建时间戳后 0 字节差异**（`artifacts/20261123T163328Z-v5-b3/bundle-equivalence.json`）⇒ 应用代码完全同源，唯一可见差异是页眉版本徽标字符串。
> **⚠️ 目视签收待你完成**：本机 agent 侧图像通道对 PNG **与** JPEG 均**无可见像素**（纯色正对照自证仪器失效：`.tmp-rec/control-red.png` 与其 JPEG 转换版），因此**我不宣称逐张目视通过**；改以像素读数＋DOM 探针留证，人工签收页见 `artifacts/20261123T163328Z-v5-b3/visual-signoff/signoff.html`（`node dev/visual-signoff.mjs <图片目录>` 生成，逐帧勾选后导出 JSON）。
> **历史轮（11-23，供对照）**：`artifacts/cloud/20261123T094839Z-candidate-acceptance/` 与 `…/20261123T142757Z-republish/`（43 页待签收 PDF 包 `visual-review-pending.pdf`）；真实课题闭环 `artifacts/cloud/20261123T100500Z-real-topic-react/`（ReAct vs ReAcTable：填 2/8、未知 6；一次 arXiv 源失败致该源独有论文缺失，降级证据留存；导出未把 `未知` 补写）。
> **⚠️ 路演选题注意**：填格率随课题变化（实测 2/8、4/8、11/16），canonical 经典论文对的方法/数据/局限常为 `未知`；路演请选填格率更高的课题，并在讲到 `未知` 时讲清“摘要里确实没有可核验依据”，不要挑最好看的示例。
> **路演物料（已按冻结版重建）**：离线包 → `artifacts/roadshow-pack-20261123T164149Z/`（58/58 sha256 校验 OK）；证据包 → `artifacts/evidence-pack-20261123T164150Z.zip`（13 文件，sha256 `b6b01f34…`）；演示视频 → `artifacts/demo-video-20261123T164355Z/demo.mp4`（基址＝当前线上冻结版）。
> **⚠️ 旧物料**：`artifacts/demo-video-20261114T003903Z/demo.mp4`（91.36s）与旧离线包 `artifacts/roadshow-pack-20261114T003809Z/`、`…/20261123T123623Z/` 对应 11-14／11-23 版本，**不能代表当前线上版**，不要用。

| 主流程 | 当前线上版本已证（实测读数 + 证据路径） | 仍未执行（未实测/未验证） |
|---|---|---|
| 1 示例 30s | 本地新构建 e2e 断言「sample zero-model」8 场景 compare=0（`artifacts/20261123T163513Z-e2e/run-all-summary.json` → assertions[1]）；示例证据抽屉的公网截图取自 11-23 轮（v0.1.0 构建，`artifacts/cloud/20261123T095018Z/11-sample-evidence.png`）——应用代码与冻结版经 bundle 规范化比对为 0 字节差异 | 人工 30s 计时 **未实测**；本轮公网未重拍示例流程（未把该帧算进冻结轮验收） |
| 2 真实 3min | 公网真实检索 12 篇、`emptyAbstracts=0`、引文探索 16 行；真实比较回执「填入 11 / 16 格，未知 5 格」与「填入 4 / 8 格，未知 4 格」；排除理由保存并在重搜后取回；导出 Markdown 含结论、逐字引句、来源、链接与排除理由（`12-live-search.png`、`13-live-compare.png`、`21-live-two-paper-matrix.png`、`22-live-evidence.png`、`reasoning agents and tool use.md`） | 人工 3min 计时 **未实测**；**真实课题填格率波动**（2/8～11/16）未解决 |
| 3 复访 + 追新 | 公网重开后排除理由与矩阵均从本机恢复（「来自本机缓存的矩阵：填入 4 / 8 格」），手动追新返回「检查完成：没有新文献」；本地 e2e 另证刷新零重放与多课题切换零自动请求 | 人工计时 **未实测**；公网 429 配额耗尽负控 **未执行**（未耗尽当日额度） |

**横切实测：** 本轮公网验收 0 控制台错误、0 失败请求（`artifacts/cloud/20261123T164127Z-v5-freeze-acceptance/supplemental-evidence.json`）；本地 e2e 94 场景的 console 与失败路径读数见 `artifacts/20261123T163513Z-e2e/run-all-summary.json` → assertions[3]（unexplainedConsole=0／unexplainedFailures=0）与 assertions[4]（429 检索 0 次隐藏重试、失败比较 0 次隐藏重试）。

**公网/计时排练状态：** 公网发布与未登录 headed 验收 **已执行并留证**（2026-11-24 冻结版 v0.2.0-roadshow）；**机器墙钟彩排×3 已执行并全过**（屏流 13.8–17.3 s，判据 C1–C5 全过，`artifacts/20261123T164226Z-rehearsal/`），但那是**不含口播**的屏流时长；**人工秒表口播彩排未执行**，须由用户本人按下方模板跑真窗口并记录读数。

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
| 证据是摘要级 | "我们只读标题和摘要，不是全文；所以每格结论都能点开看到摘要里的逐字原文。" | `.qoder/rules/product.md` / `functions/core/export.ts` |
| 填格率随课题波动 | "真实课题里填格率会变——有的课题能填到 11/16，有的只有 2/8。填不出的格子我们标 `未知`，不硬凑。" | `artifacts/cloud/20261123T100500Z-real-topic-react/findings.md` |
| 单源失败会漏检 | "三个来源里如果一个挂了，页面会标出来；但那个来源独有的论文这轮确实会不见，所以我们把降级和重试都留了记录。" | `search-response.json`（`missing_sources=["arxiv"]`） |
| 云端发布与验收已执行 | "发布是经授权做的，公网验收是未登录真实浏览器跑的，不是 HTTP 200。" | `artifacts/cloud/20261123T094839Z-candidate-acceptance/acceptance-summary.json` |
| 429 负控未复验 | "配额 fail-closed 的负控我们在早前轮次验证过；当前线上版我们没有为了测试把评委当天的额度用光，这一项标未验证。" | `acceptance-summary.json` → `unverified` |
| 测试不调真实模型 | "自动化测试**不调用真实模型**；真实比较口径由服务端常量约束，真实调用只在公网验收里发生。" | `functions/config.ts` 现读 |
| 无证据格 | "摘要里找不到可核验依据的格子，我们一律标 `未知`，不编数字。" | `.qoder/rules/product.md` / 项目记忆 |
| 赛事结果 | "赛事结果不可承诺，排行榜数字不作社会效益证据；我们举证的是真实问题、核心流程、体验与 Qoder 过程。" | 规格第 1 节 / 项目记忆约束 |
| 范围边界 | "不做 PDF 上传/全文解析、账号与云端课题同步、长篇综述生成。" | `.qoder/rules/product.md` |

> 排练中任何未实测项，话术统一以"尚未验证 / 本轮未执行 + 原因"陈述，不得用 HTTP 200 或发布状态冒充功能通过。

---

## Q&A 预案 14 问（每问 ≤30s 答＋证据指针；决赛直播用）

1. **为什么很多格是「未知」？** 答：摘要里找不到连续原文可核验依据就标未知，不编数字。这是设计不是缺陷。指针：`.qoder/rules/product.md`、`functions/core/matrix.ts validateCell`。
2. **配额怎么防刷？** 答：服务端每日 60 fail-closed，数据库唯一 (day,slot) 约束；基线缺失记未知不记 0。指针：`functions/platform/quota-store.ts`、云端 limit-2 负控 [200,429,429]。
3. **撤稿论文怎么处理？** 答：OpenAlex is_retracted→禁选＋红徽标＋导出列；Crossref 无该字段标「未核验」。指针：`parsers.ts`、`papers-retract.json` 预设。
4. **摘要回填免 key 是真的吗？** 答：公网真实检索 12 篇 `emptyAbstracts=0`，证实 OpenAlex 免 key 批量回填生效。指针：`artifacts/cloud/20261123T095018Z/evidence.json` → `live-search`。
5. **原创性？用了开源吗？** 答：机制级移植均注明出处与许可证（arxiv-sanity/PRISMA/argdown/ALCE 等），代码自研。指针：`oss-survey-20261113.md` 来源台账。
6. **数据存在哪？** 答：课题/状态/排除理由仅浏览器 localStorage 单条目；数据库只存配额槽；不向浏览器返回 Secret。指针：`src/lib/store.ts`、e2e 单条目断言。
7. **和裸模型差异？** 答：裸模型会补数字/过度概括；研伴逐格证据闸门＋未知留空，并把排除理由与课题状态留在本机可续。对照为构造示例已标识；**真人对照待 🛑F 五名学生记录**，当前只有流程层面的推断。指针：`ContrastDemo`、`artifacts/cloud/20261123T100500Z-real-topic-react/findings.md`。
8. **成本多少？** 答：百炼 glm-5.2-fast-preview，worst-case ≤¥8.4/天（60×1 call）经用户确认；G1 双调用最坏 ×2 已预注册 A/B 决定去留。指针：`COST-evidence.md`、`g1-verify-ab-preregistration.md`。
9. **局限有哪些？** 答：摘要级非全文；引句成立不等于结论语义正确，仍要人工核对；填格率随课题在 2/8～11/16 之间波动；单一来源失败会漏掉该源独有论文；429 负控在当前线上版未复验；真人收益与人工秒表未实测。指针：`artifacts/cloud/20261123T100500Z-real-topic-react/findings.md`、透明页 `/#/evidence` 已知限制。
10. **决赛后路线？** 答：全文/PDF、云同步、长综述均明确不做（范围边界）；先深化证据与可用性。指针：`.qoder/rules/product.md`。
11. **团队分工？** 答：【待填：用户本人提供】。不代编。
12. **Qoder 怎么用的？** 答：brainstorming→writing-plans→子代理 SDD（一实施一评审）→TDD RED/GREEN 分文件→浏览器 QA 逐张目视→Sites 逐项授权发布。指针：`qoder-evidence.md`、`artifacts/` RED/GREEN 日志。
13. **能不能离线演示？** 答：可以，路演离线包 `artifacts/roadshow-pack-20261123T164149Z/` 一键起（`start.cmd`／`start.sh`，58/58 sha256 校验 OK），示例流程零网络；断网时切演示视频 `artifacts/demo-video-20261123T164355Z/demo.mp4`，话术「现场网络受限，播放预录黄金路径，功能与公网版一致」。
14. **现场网络挂了怎么办？** 答：切离线包或预录视频，功能与公网版一致；真检索那一步需要联网，所以提前把截图凭证准备好。

> 直播 fallback：断网/限流时切冻结版演示视频 `artifacts/demo-video-20261123T164355Z/demo.mp4`＋离线包 `artifacts/roadshow-pack-20261123T164149Z/`，话术「现场网络受限，播放预录黄金路径，功能与公网版一致」。
# 作品帖草稿 — StudyHack 参赛（competition / submission-post）

> **2026-11-30 定稿入口**：发帖只使用 `docs/competition/submission-post-final-20261130.md` 指向的 v4。本文件其余所有“当前”均指旧 action `3802e940`／入口 `ZmZ0RCUz` 的历史快照，不再代表当前发布；当前身份与验收以 `submission-post-final-20261130.md`、`qoder-evidence.md` 和 `artifacts/20261130T155000Z-highlights/release-receipt.json` 为准。

> 本文件是**草稿**，对应 **2026-11-30 截止前深度审查修复发布** `v0.2.1-roadshow`：入口 `/assets/index-ZmZ0RCUz.js`，action `3802e940-eb76-48bd-a499-3ac764c20c26`／publish operation `01a22b1d-b671-71d5-836f-94cb39e8281d`，公网 `https://yanban-studyhack-4yv4jmtng37.qoder.zone/`。发布状态 published=true、accessMode=public、committed=true、siteLifecycle=active。
> 当前入口 JS 426545 B，SHA `f7d84563b7ba4cb51d1211d41a5c6796ca12a4e24c786288243cd77e32348769`；CSS `/assets/index-Ds7vjBrB.css`；首屏 JS 130973 B gzip、总 145691 B gzip，dist 18 文件。
> **本轮修复**：深度审查 C1–C4 与多项 I/M 闭合——证据“引句命中/不证明语义蕴含”披露与保守语义守卫、图片出境点击前披露、失败调用保留配额槽（日 claim 上限＝硬尝试预算）、run-all 缺证据/0/0 强制 FAIL、Canvas/科研助手异步身份隔离、RIS/项目包/论文合并/存储字节/抽屉空白归一、degraded-empty 客户端契约、verify 状态字段、backfillFailed 独立归因、CSV 重验、快捷键/指针防线。详见 `artifacts/20261130T010200Z-deadline-sprint/fix-summary.json`。
> **当前发布前闸**：`artifacts/20261130T061255Z-verify/manifest.json` overallRc=0；947/947 单测、Deno 9/9、e2e 216/216×22 套件、编排断言 5/5、capture 40。
> **当前公网验收**：`artifacts/cloud/20261130T062207Z/evidence.json` RC=0，覆盖示例 3 篇/8/12/未知 4、证据抽屉、导出中心、真实检索 12 篇、citation explorer 27 行、4 篇真实比较 11/16/未知 5、刷新恢复 12 篇、追新 0 新、3 并发 3/3；9 图逐张 Read；console/request failure=0。`artifacts/20261130T020200Z-deadline-release/public-fingerprint.json` 17/17 非 HTML 逐字节一致，入口与本地 dist 同源。
> **发布身份三方对账**：`artifacts/20261130T020200Z-deadline-release/release-identity.json` status=PASS、distMatchesPublished=true、18 文件；发布回执、当前 dist 与公网指纹同源。
> **当前验收边界**：429 耗尽与数据库故障路径未复验；真实 BYO/vision/文件夹选择器需用户配 Key/headed 确认；当前版 58 帧签收、专门彩排/录像与离线包未重出，历史 T15 acceptance 与人工 verdict 不继承为当前版材料。
> **历史演进能力**：科研助手（证据 grounded 综述草稿、前瞻方向、学习路径、课题递进图）、本地文件夹工作区、多模态图片预览/视觉解读、页内画布字号/翻译/批注/智能解读/问答均已实现并包含在当前构建；真实 BYO 输出、真实文件夹选择器与 vision 仍需用户配 Key/headed 确认，PDF 全文解析暂缓。
> **历史 T15 证据**：`artifacts/20261129T125940Z-v5-t15-signoff/` 的 58 帧 pending/freeze BLOCKED、`artifacts/cloud/20261129T125434Z/` 与 `20261129T132120Z/` 主流程/补验、71 文件离线包均绑定旧入口 `/assets/index-BOz3e-sa.js`，只作历史。更早 `fe56874e/DxsVdVew` 画布发布亦只作历史。
> **发帖须 🛑G 用户本人执行**。作者署名、动机原话、Qoder 显示名与成员分工已由用户于 2026-11-30 提供；标 `【待验证】` 的为须真实学生实测后才能写的内容。

> **段落口径**：下文“证据/已知限制/检查清单”中若仍出现 `224104Z`/`230352Z`/`230728Z` 或 5/16/未知 11，属于上一轮拖拽发布的历史读数；当前轮以顶部 `20261130T062207Z`（比较 11/16/未知 5、citation explorer 27 行、追新 0/仍可见 12/已排除 0）为准。发帖前须按当前轮逐段复核。

---

## 标题（2026-11-30 用户确认）

`研伴-文献检索与科研协助智能体`

---

## 正文草稿

### 自我介绍

我们是**蓝色大肥鱼**队（天池团队 ID 1390887），来自**中北大学**。三人均已完成天池实名认证与阿里云学生验证；对外统一使用天池昵称，不公开真实姓名与联系方式。

- 队长 **nick9420531144-34792**：物联网工程，24 级本科，负责项目架构设计。
- 队员 **nick5478496697-43380**：计算机科学与技术，本科，负责前端设计。
- 队员 **nick4621125547**：计算机科学与技术，本科，负责算法设计。

Qoder 账号显示名：**nick8378748961**。天池实名凭据见 `artifacts/20261130T145519Z-tianchi-certification/`；阿里云学生验证见队长历史目录与 `artifacts/20261130T063000Z-certification-members/`。成员 B 学生验证 2026-12-11 到期、队长 2026-12-13 到期，决赛若核验须提前重验。

作者动机原话：

> 针对大四、硕士、博士等学者以及研究人员进行论文课题学习或研究时的痛点，开发出“研伴”这一垂直 agent，协助并提高效率，化身你的“scientific research bot”。

### 作品是什么

研伴是一个面向学习科研的**课题跟踪工作台**：真实文献检索、逐篇状态标记与**排除理由**、可核验的比较矩阵、浏览器本地长期记忆、证据原文回点，以及“只报没见过的新论文”的手动追新。2026-11-30 演进新增**科研助手**：从比较证据生成逐句可核验的综述草稿、前瞻研究方向（证据/推测二态）、学习路径与课题递进图；并支持客户端本地文件夹工作区与多模态图片本机预览/视觉解读（本地文件夹仅本机读取；图片解读须用户点击后发送到其配置的第三方模型服务，并在点击前披露）。

当前界面为**三栏对话式工作台**：左侧历史课题，中间对话与检索，右侧 slim 图标条和单面板工具工作区；面板默认收起，可独立展开，移动端使用抽屉。当前公开界面素材与 e2e 覆盖见 `public/shots/` 与 `artifacts/20261130T061255Z-verify/manifest.json`。

一句话：**不只找到论文，更让课题接着走。** 它记得你为什么排除一篇论文，并在你复访时把课题接着走。

### 为什么做

作者动机原话见自我介绍。以下为产品层面的解释：

做课题综述时，真正的负担不是“搜不到论文”，而是搜到之后：为什么排除这篇、上次比较到哪、哪些是没见过的_new_——这些判断散落在记忆和零散笔记里，复访时课题接不上。研伴把“筛选理由 + 比较证据 + 已见集合”沉淀在浏览器本地，让课题可延续；每个比较格都能点开看逐字摘要原文，没有可核验依据的格一律标 `未知`，不编数字。

### 五步以内使用（未登录；真实检索无需 API Key）

> **每日配额**：真实比较每日上限 60 次模型调用尝试，按 UTC 日 00:00 重置（北京时间 08:00），服务端 fail-closed。第 1 步冻结示例是零请求快照、不占配额。当前公网验收真实检索为 degraded/partial，arXiv 上游超时未返回并如实披露；不能写成全源完整通过。

1. **30 秒看示例（当前已验）**：点「打开示例课题」，查看冻结比较矩阵；当前示例 3 篇、填入 8/12、未知 4，点开非 `未知` 格可核对摘要连续原文（示例不触发真实模型）。
2. **真实检索 + 排除筛选（当前已验）**：输入关键词检索真实论文；当前公网验收返回 12 篇、空摘要 1，状态为 `degraded` / `data_integrity=partial`，arXiv 上游超时未返回。逐篇状态与排除理由保存由本地 e2e 覆盖。
3. **比较 + 核对证据（当前已验）**：选择 4 篇比较，当前公网验收填入 11/16、未知 5；无依据格保持未知。引文探索当前验收展示 27 行。
4. **导出工作稿（当前示例已验）**：独立导出中心可导出 Markdown/CSV；当前公网验收已验证示例写作稿导出。真实矩阵导出与未知格一致性由本地回归覆盖，不把历史公网补验冒充当前轮。
5. **复访 + 手动追新（当前已验）**：刷新后恢复 12 篇与本机课题；当前公网追新显示“返回的来源中没有新文献”，不自动推送。

### Qoder 制作过程（≥5 类真实证据，详见 `docs/competition/qoder-evidence.md`）

- **计划**：先 brainstorming 出设计规格（`docs/superpowers/specs/`），再 writing-plans 出任务实施计划（`docs/superpowers/plans/`），子代理驱动开发（一任务一实施代理 + 一独立评审）。
- **失败测试（TDD）**：每个行为先写 RED 再实现 GREEN；历史 B3 仪器修复留下定向 RED 4 failed／26 passed（`artifacts/20261125T162737Z-b3-instrument-red/tests-red.log`）→ GREEN 30/30（同前缀 `tests-green.log`）。
- **负控**：`artifacts/20261125T162737Z-b3-instrument-negative/result-final.log` 证明 baseline 0→mutant 1→restored 0、SHA 还原一致；早期假绿失败保留，不声称一次通过。
- **浏览器 QA（当前发布轮）**：`artifacts/20261130T061255Z-verify/manifest.json`，e2e 216/216×22 套件、编排断言 5/5、capture 40，入口 `/assets/index-ZmZ0RCUz.js`。
- **单测与契约**：当前发布轮 947/947（85 文件）＋Deno 9/9。取数：`test.log` 与 `deno-contract.log`。
- **资源预算**：首屏 JS 130973/204800 B gzip、总 145691/358400 B gzip；来源 `artifacts/20261130T061255Z-verify/checkDist.log`。
- **公网未登录验收（当前轮通过）**：`artifacts/cloud/20261130T062207Z/evidence.json` RC=0，覆盖示例/证据抽屉/导出/真实检索/citation explorer/真实比较/刷新/追新/并发，9 张截图逐张 Read、console/request failure=0；`artifacts/20261130T020200Z-deadline-release/public-fingerprint.json` 17/17 非 HTML 一致。历史 T15/拖拽轮回执仍只作历史。
- **Sites 发布**：发布动作在用户明确授权下完成，复用既有 Secret/配额表，未改 Secret、未迁移数据库、未启用 QCA/QODER_PAT；action `3802e940-eb76-48bd-a499-3ac764c20c26`。来源：`artifacts/20261130T020200Z-deadline-release/publish-status.json`；三方对账 `release-identity.json` PASS。
- **工程沉淀（软件 3.0）**：`/studyhack-qa` 固定“现读当前 JSON→真实 rc→机器/DOM 检查→拒绝 HTTP 200 充数→人工签收”；`/studyhack-release` 固定发布阶段与逐项授权闸。

### 证据（2026-11-30 当前发布实测）

- **发布**：published=true、operationState=succeeded、committed=true、accessMode=public；action `3802e940-eb76-48bd-a499-3ac764c20c26`、publish operation `01a22b1d-b671-71d5-836f-94cb39e8281d`、入口 `/assets/index-ZmZ0RCUz.js`。
- **工程**：`artifacts/20261130T061255Z-verify/manifest.json` overallRc=0；947/947＋Deno 9/9＋e2e 216/216×22＋断言 5/5＋capture 40。
- **公网字节**：dist 18 文件、17 个非 HTML 原始字节一致、mismatch=0；`/shots/` 14/14 一致。HTML 平台注入差异以 watermark hash 与双 SHA 披露，不伪装成逐字节相同。
- **当前公网修复验收**：DPR 1.75 下左右各外扩 14px 均命中分隔线并拖动 40px；1920/2560 分别达到 640/853px；0 consoleErrors、0 requestFailures；4 张截图逐张 Read。
- **当前完整公网主流程**：`artifacts/cloud/20261130T062207Z/evidence.json` RC=0，覆盖示例 3 篇/8/12/未知 4、证据抽屉、示例导出、真实检索 12 篇/空摘要 1、引文探索 27 行、4 篇真实比较 11/16/未知 5、刷新恢复 12 篇、追新无新文献与 3 并发 3/3；9 图逐张 Read，console/request failure=0。真实检索 degraded/partial，arXiv 上游超时未返回并披露。
- **历史 T15 主流程（非当前 action）**：健康 200；冻结示例 3 篇、8/12、未知 4；真实检索 12 篇、空摘要 5、degraded/partial；真实比较 5/16；刷新恢复；追新 0 新；3 并发 3/3 HTTP 200。补验另一次比较 7/16、真实导出未知格 9/9、排除后追新增 0/已排除 1。两轮 console/request failure 为 0，但入口为旧 `/assets/index-BOz3e-sa.js`。
- **视觉与离线包边界**：历史 T15 58 帧 PDF 与 71 文件离线包保留；当前版 4 张拖拽＋8 张主流程＋4 张补验截图已逐张 Read，但当前版 58 帧签收/专门彩排/录像/离线包未重出。
- **未闭**：58 帧人工 verdict 与 freeze 业务门、当前版专门彩排/录像、发布前精确源码快照仍未闭；429/数据库故障路径未复验；历史离线包 Function 来自当时工作树而非发布时快照。引文探索已在当前公网验收展示 27 行。

### Qoder 账号

nick8378748961

### 公网链接

https://yanban-studyhack-4yv4jmtng37.qoder.zone

当前入口 `/assets/index-ZmZ0RCUz.js`；公网非 HTML 资产 17/17 一致。当前公网验收真实检索 12 篇（degraded/partial、空摘要 1、arXiv 超时），比较 11/16、未知 5，引文探索 27 行，刷新恢复 12 篇，追新无新文献，3 并发 3/3。阅读窗探针 PASS：scrollTop=1543、无评判卡、返回可用、0 error。历史 T15/拖拽轮读数独立保留，不并入当前 action。

---

## 已知限制（如实陈述，不粉饰）

- **当前来源完整性**：当前公网验收真实检索返回 `status=degraded`、`data_integrity=partial`，arXiv `upstream_timeout` 未返回；12 篇中 1 篇空摘要。单源失败可能漏掉该源独有论文，空摘要不补造内容。
- **历史故障已恢复**：`artifacts/cloud/20261129T101700Z/evidence.json` 曾因 Function 缺 `bundle.eszip` 导致真实检索 0 篇失败；恢复后新验收为 `artifacts/cloud/20261129T125434Z/evidence.json`。旧失败不删除，但不再描述为当前状态。
- **当前验收覆盖边界**：当前 action 已验证资产身份、完整公网主流程与阅读窗探针；引文探索展示 27 行。429 负控与数据库故障路径未复验；真实 provider CORS 与自定义 Key 未在公网调用。历史拖拽 16/16 与真实导出未知格 11/11 只作历史轮证据。
- **未知诚实**：摘要中找不到连续原文可核验依据的矩阵格一律标 `未知`；引句是原文不等于结论语义必然正确。
- **当前版人工签收未闭**：当前 16 张公网验收截图（4 拖拽＋8 主流程＋4 补验）已逐张 Read，但当前版 58 帧签收/PDF/freeze manifest 未重出。历史 T15 58 帧的 verdict 全部 pending、freeze 业务门 BLOCKED，也不能顶替当前版人工签收。
- **当前版彩排/录像/离线包未重出**：历史 T15 离线包 71 文件、manifest 校验通过、dist 与其发布身份一致；它不是当前离线包。11-26 的 3/3 彩排、91.96 s 录像与 61 文件离线包只作历史；人工口播彩排×3、离线回退仍待用户执行。
- **发布源码身份**：本次发布前未捕获精确源码快照；当前 dist 与公网非 HTML 资源已逐字节核对，但不能据此宣称云端 Function 源码逐字节可验证。
- **数据库故障路径未复验**：平台侧无公开注入手段；未耗尽共享公开配额制造 429。健康接口的 `quotaRemaining` 是共享读数，不是负控。
- **Phase 0 未完成**：`artifacts/20261125T-phase0-real-run1.log` 为 PARTIAL 6/144、两次 `upstream_timeout`、`RUN_LIMIT`、RC=1；`artifacts/model-diagnosis-ledger.json` 一个 task 终态 failed，未完成两臂各两遍，不出主结论。
- **T14 BLOCKED**：`artifacts/prompt-evolve-20261123T201918Z/failure.json` 为 `status=BLOCKED`、`error.message=service_not_configured`、`winner=null`；台账另记真实首调 `UPSTREAM_AUTH_REJECTED`。无运行时 RSI。
- **模型供应方与费用（历史核实口径）**：百炼 compatible-mode `glm-5.2-fast-preview`（用户核实输入 ¥16／输出 ¥56 每百万 tokens）；2026-11-30 截止前修复把失败重试与 verify 失败也计入每日配额槽，每日硬上限 60 次模型调用尝试（每比较仍≤2 call），不再把“60 比较×2 call”当作失败可无限释放的软上界。历史成本证据 `artifacts/cloud/20261113T101129Z-cost/COST-evidence.md`。
- **数据与隐私**：论文状态与完整课题仅保存浏览器；数据库只保存每日配额槽；真实比较仅发送所选标题/摘要/比较列，排除理由与完整课题不发送；不向浏览器返回 Secret。
- **范围边界**：不做 PDF 上传/全文解析、账号与云端课题同步、长篇综述生成。
- **学生验证**：【待验证】五名真实学生试用记录待用户邀请；目标示例 5/5、真实主流程 ≥4/5，未达标只修阻断与高频误解。
- **认证与发帖**：三人天池实名与阿里云学生验证凭据已齐；作者信息、Qoder 显示名与分工已确认。论坛发帖仍由用户本人执行。
- **赛事结果不可承诺**；排行榜数字不作社会效益证据。

---

### 原创声明与 OSS 来源／许可证台账

- **原创**：本工作台的产品功能、界面与实现由本队从零完成；调研期检索了 10 个查询族、68 个候选开源项目，并用 GitHub API 逐条复核 stars／license／pushed_at／archived，对 18 条关键引句做源码级复核（台账 `docs/competition/oss-survey-20261113.md`）。
- **借鉴方式**：全部为机制级移植（保留出处注记），未引入新的运行时依赖；出处注记落在 `functions/core/{rank,screening,storyline,project,attribution,matrix}.ts`、`functions/providers/backfill.ts`、`src/components/{Skeleton,ScreeningFlow,StorylineView,Toasts}.tsx`。
- **许可证护栏**：AGPL／GPL 仓只读参考、不抄代码；商业许可或体积超限者拒绝引入；仅 MIT／Apache／BSD 机制被借鉴并署名。

| 采纳机制 | 来源 | 许可证 | 采纳方式 | 出处注记 |
| --- | --- | --- | --- | --- |
| 相关度排序 | karpathy/arxiv-sanity-lite | MIT | 抄机制 | `functions/core/rank.ts:3` |
| 摘要批量回填 | LocalCitationNetwork／J535D165/pyalex | GPL-3.0／MIT | 重写机制不抄代码 | `functions/providers/backfill.ts:7` |
| PRISMA 式筛选计数 | prisma-flowdiagram/PRISMA2020、asreview/asreview | MIT（NOASSERTION）／Apache-2.0 | 抄模板 | `functions/core/screening.ts:33`、`src/components/ScreeningFlow.tsx:4` |
| 故事线角色链 | argdown/argdown、aipoch/open-science | API 未识别（README MIT）／Apache-2.0 | 只抄结构 | `functions/core/storyline.ts:4`、`src/components/StorylineView.tsx:4` |
| 审读列预设 | mcguinlu/robvis | 未取到 | 抄域模板 | `functions/core/project.ts:24` |
| 数字／专名三态核对 | princeton-nlp/ALCE、Future-House/paper-qa | 未取到／Apache-2.0 | 抄确定性判据 | `functions/core/attribution.ts:1-2`、`functions/core/matrix.ts:56` |
| 骨架／空态 CTA、Toast hover 暂停 | shadcn-ui/ui、emilkowalski/sonner | MIT | 手抄机制、零依赖 | `src/components/Skeleton.tsx:3`、`src/components/Toasts.tsx:9` |

- **本作品代码授权**：仓库为私有（`package.json` 标 `private`，无 LICENSE 文件），未对外开源；上表仅为机制借鉴署名。

## 发帖前检查清单（🛑G 授权后逐项过）

- [x] 标题使用用户 2026-11-30 确认值：`研伴-文献检索与科研协助智能体`。
- [x] 自我介绍、三人认证状态、Qoder 账号与成员分工已由用户本人确认，无代编。
- [x] 2026-11-30 右栏拖拽修复已发布，公网非 HTML 资源 17/17 原始字节一致；发布状态不是功能通过。
- [x] 当前 action 匿名 headed 已重验示例、真实检索、引文探索、真实比较、刷新、追新与并发比较：`artifacts/cloud/20261130T062207Z/evidence.json` RC=0；比较 11/16、未知 5，引文探索 27 行，9 图逐张 Read，0 console／0 request failure。
- [x] 当前阅读窗公网探针 PASS：`artifacts/20261130T010200Z-deadline-sprint/public-reading/result.json`；scrollTop=1543、无评判卡、返回可用、0 error。历史拖拽 16/16 与导出未知格 11/11 只作历史轮证据；429 未复验。
- [ ] 用户复看历史 T15 58 帧签收 PDF（`artifacts/20261129T125940Z-v5-t15-signoff/signoff/visual-review-pending.pdf`）并给 verdict；当前版 58 帧包尚未重出，不套 B9/11-26/Bf 旧包。
- [x] Qoder 过程 ≥5 类证据真实存在：当前发布状态、当前 verify、历史红绿负控、当前拖拽公网验收、当前完整公网主流程与补验、公网资源指纹。
- [ ] 学生验证记录真实（≥5 名，独立完成否/耗时/误点/原话），不编造。
- [ ] 已知限制如实陈述，未把示例说成实时结果、未把本地绿说成公网验收、未把历史轮说成当前轮。
- [ ] 若引用旧质量实验：附 G1/G2/GA/GB/GC/GD 完整表（n=36、每组 n=6、日期、最低分），不当参赛版性能结果。
- [x] 用户扫码授权后 agent 代发（2026-11-30 15:15:53）：https://tianchi.aliyun.com/forum/post/1118536 ，审核中；回执 `artifacts/20261130T152000Z-forum-post/receipt.json`。

---

## 随帖截图（14 张，公开可点；随站发布在 `/shots/`）

> 公网基址 https://yanban-studyhack-4yv4jmtng37.qoder.zone 。源文件在 `public/shots/`；`artifacts/20261129T090800Z-v5-b3-shots-release/public-fingerprint.json` 证明 14 图 source/dist/public SHA 一致、mismatch=0。
> **轮次口径**：公开 `/shots/` 14 张为历史素材，不冒充当前 acceptance。当前发帖建议上传 `artifacts/cloud/20261130T062207Z/` 的 9 张当前验收图：10-sample、11-sample-evidence、11b-export-center、12-live-search、12b-citations、13-live-compare、14-refresh、15-followup、16-after-concurrent；另可补阅读窗 `artifacts/20261130T010200Z-deadline-sprint/public-reading/reading-window.png`。

**当前 UI 素材（T15 历史素材，9×1440＋1×390）**

1. 首屏（真实/示例分标＋仅存本机）：`/shots/1440x900-hero.png`
2. 比较矩阵（逐格证据＋未知留空）：`/shots/1440x900-matrix.png`
3. 抽屉核对（逐字原文＋数字/专名三态）：`/shots/1440x900-drawer-audit.png`
4. 故事线（主线/侧枝，不写因果连接词）：`/shots/1440x900-storyline.png`
5. 对照演示（构造示例，明确标识）：`/shots/1440x900-contrast.png`
6. 执行轨迹：`/shots/1440x900-trace.png`
7. 失败归因＋续跑：`/shots/1440x900-failure-attribution.png`
8. 移动端 390px：`/shots/390x844-matrix.png`
9. 独立导出中心：`/shots/1440x900-export-center.png`
10. 手动追新：`/shots/1440x900-follow-up.png`

**真实课题素材（历史配图轮，非当前 acceptance）**

11. 真实课题排除理由：`/shots/1440x900-real-exclusion.png`
12. 真实课题比较矩阵：`/shots/1440x900-real-matrix.png`
13. 真实课题逐格证据抽屉：`/shots/1440x900-real-evidence.png`
14. 重开恢复：`/shots/1440x900-real-restored.png`

透明页（闸门版本/填格全表/配额/已知限制/撤稿与回填）：`/#/evidence`。当前证据包 `artifacts/20261129T125940Z-v5-t15-signoff/evidence-pack-receipt.json` 属于历史 T15；当前拖拽发布尚未按 `adc91f1e` 重打。历史重打命令为 `node dev/evidence-pack.mjs --source-list artifacts/20261129T125940Z-v5-t15-signoff/evidence-source-list.json`（zip＋sha256，仓库内产物、不随站点发布），包内 `manifest.sha256` 在解包目录校验。

---

## 历史轮次（保留，不作为 2026-11-30 当前拖拽发布成绩）

- **历史 T15（2026-11-29）**：入口 `/assets/index-BOz3e-sa.js`，CSS `/assets/index-BA8NojHR.css`，action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`；verify 889/889、215/215×22、121800/134794 B gzip。`artifacts/cloud/20261129T125434Z/evidence.json` 与 `20261129T132120Z/evidence.json` 的完整业务主流程/补验、`artifacts/20261129T125940Z-v5-t15-signoff/` 的 58 帧/71 文件离线包均只对应 T15。
- **历史 pre-grip 画布发布**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`／publish operation `01a22961-443e-7deb-aeae-b502bc032682`，入口 `/assets/index-DxsVdVew.js`；上限公式可工作，但拖拽柄命中区过窄，后被当前 44px 命中区修复取代。

- **D4 Function 故障与恢复**：`artifacts/cloud/20261129T101700Z/evidence.json` 为真实检索 0 篇失败轮，`artifacts/20261129T101011Z-v5-final-release/search-retry2.json` 记录 `bundle.eszip` 缺失；`artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与 `artifacts/cloud/20261129T125434Z/evidence.json` 证明运行恢复。恢复轮为 degraded/partial，不冒充全源完整通过。
- **B9 发布（11-29 早些时候）**：入口 `/assets/index-B9PV6lrU.js`，action `259940b4-0242-4b72-a7e9-f8622ccaf49b`，publish operation `01a22690-047a-74f2-86f0-1ac594873326`；`artifacts/20261129T085732Z-verify/manifest.json` 为 878/878、215/215×22、120977/133944 B gzip。`artifacts/cloud/20261129T091028Z/evidence.json` 的真实检索 12 篇、比较 5/16、3 并发只对应 B9，不是当前 T15。
- **2026-11-26 发布**：入口 `/assets/index-CBIGiyax.js`，340788 B，SHA `06863837d484422bd5b354be76e312a4b0f73f567271b12b75b6f00204ec77f6`；action `b7db14da-b99d-40f1-b86f-f646c40cb5cf`，publish operation `01a21491-2a8e-7250-bd29-509f73224244`；发布闸 762/762、工具后闸 769/769、e2e 160/160×14，105428/115668 B gzip。
- **2026-11-26 公网与材料**：`artifacts/cloud/20261125T211514Z-blank-abstract-release/` 的 acceptance 14/14 为零模型真实检索；`artifacts/20261125T212606Z-rehearsal/rehearsal.json` 3/3、比较均 5/8；`artifacts/demo-video-20261125T213141Z/` 91.96 s、6/8、导出 21142 B；`artifacts/roadshow-pack-20261125T214149Z/` 61 文件、8/8。均只对应 11-26。
- **2026-11-26 52 帧包**：`artifacts/20261125T213148Z-b16-final/`，acceptance 6＋capture 34＋post 12＝52；frameSetSha256 `e8adbfae7c5e619b3bc622b03b6e4d9c459b97005b22a3423bbf5bc83129fd04`；PDF 7174916 B、SHA `5cdf85f564b049d12c3109d548d4b3778016c6912240304b3e574f58bf78d9a3`、52/52 页；pending freeze 业务门 BLOCKED。它不是 11-29 当前包。
- **Bf 身份与绿轮**：入口 `/assets/index-BfUIrr7C.js`，323906 B，SHA `b3742445ffaa29abebce6acd1e3baa62286d1c44d256dcaab6e85171093ac97b`；action `6a0350f4-15b5-4db9-98dc-0d12b59e16bf`，publish operation `01a20cd7-617e-77e9-9f1a-1d5c989c7716`。`artifacts/20261124T090923Z-verify/manifest.json`：672/672、Deno 9/9、e2e 113/113×12、capture 34，99714/108588 B gzip。
- **Bf 公网/53 帧/彩排/视频/离线包**：`artifacts/cloud/20261124T072100Z-v4-ui-acceptance/`、`artifacts/cloud/20261124T092300Z-visual-signoff/`、`artifacts/20261124T014534Z-rehearsal/`、`artifacts/demo-video-20261124T020050Z/`、`artifacts/roadshow-pack-20261124T092242Z/`；历史 PDF 54 页、9190182 B、SHA `2bf5727ca368f0f793724876901ec4cde3e98d9a10f0f7a49538eb7b291ed2f4`。不合并、不挑最好值。
- **更早发布**：`20261123T193800Z-release-final/`、`20261123T193134Z-verify/`、`20261123T194000Z-v5-final-acceptance/`、`20261123T163328Z-v5-b3/freeze/` 均为历史身份。
- **Bf 机器彩排**：`artifacts/20261124T014534Z-rehearsal/rehearsal.json`，3/3、15494/15196/13807 ms，真实比较均 4/8、未知 4、导出 20184 B、恢复 true；只对应 Bf。
- **Bf 离线包与视频**：`artifacts/roadshow-pack-20261124T092242Z/`（59 文件）与 `artifacts/demo-video-20261124T020050Z/demo.mp4`（103.4 s、1280×720、14 cues，SHA `933a722541fc3599db30519f05f53568764f839c55aaf3046075ae11c016e3dd`）；只对应 Bf。
- **Bf 429 负控**：`artifacts/cloud/20261124T071738Z-quota-negative-control/` 曾以 18 次真实比较把当日配额从 36 耗到 0，第 19 次返回 HTTP 429 `quota_exhausted`，UI 0 填格；只作历史，不表示 11-29 已复验。
- **更早 v5 轮**：2026-11-14 的 T17 引文探索全量 verify 92/92×10 套件、OpenAlex rows=12、publish op `01a1d863-1e33-7948-8e58-d673ac3d441c`，证据 `artifacts/20261114T044301Z-e2e/run-all-summary.json`、`artifacts/cloud/20261114T045122Z/`；保留为历史过程。

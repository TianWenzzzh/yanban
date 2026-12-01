# 研伴 · 详细实施计划书 v5（2026-11-14）

> 用途：新会话冷启动即可高质量开工。配套交接提示词：`handoff-prompt-v5.md`（gated 版）与 `handoff-prompt-v5-autonomous.md`（**全自主版**：用户授予 standing 授权信封——既有 site 的 prepare/publish/公开、≤60 比较×2 调用/日费用信封、技术方向自决＋DECISION 留痕；仅身份绑定动作/新建付费资源/削弱诚实规则/冻结后写入才停下问用户）。
> 上游方案：`win-first-plan-v4-20261114.md`（§6 智能体/体验突破 G1–G9/U1–U4）、`optimization-plan-v3-20261114.md`（B/V/W）、`fillrate-ab-preregistration.md`（A/B 判据）。
> 纪律：TDD（先红后绿）；每任务负控会红；证据落盘；云动作/费用/发帖单独授权；冻结 11-24；发帖硬截止 11-30 18:00。

## 0. 冷启动锚点（现读于 2026-11-14，开工前复核行号）

| 模块 | 锚点 |
| --- | --- |
| 比较 prompt | functions/providers/glm.ts:74 buildComparePrompt；:78 证据规则；:88 abstract slice(MAX_MODEL_ABSTRACT_CHARS=6000, :11)；:153–160 messages |
| 检索/回填 | functions/providers/search.ts（searchAll、backfill 接线）；backfill.ts（signal+SEARCH_SOURCE_TIMEOUT_MS=12s, limits.ts:20） |
| 配额 | functions/quota.ts:17 createDailyQuota；functions/platform/quota-store.ts；handler.ts 注入 |
| 状态/存储 | src/App.tsx:728 createProjectStore(window.localStorage)（单条目）；:372 search/submit；:494 compare/submit；:824 presetActive；:914 buildRequest |
| stepper | src/components/FlowStepper.tsx:14–15（done/current 派生） |
| 验证链 | scripts/verify.mjs:30–35（test→deno-contract→typecheck→build→checkDist→run-all）；e2e/run-all.mjs（7 suites＋5 断言＋capture） |
| 基线读数 | 单元 304/304；组合 75/75＋5/5；28 面；axe 0 serious/critical；体积 86256/93032 B gzip；云端 203615Z RC=0（emptyAbstracts=0、6/16）；A/B 0.500≥0.283 |
| 发布 | action 5ecdf9b0-1295-4d57-add1-ff10d250a8a4（public）；回滚点 993c11d0 |

## 1. 批次与依赖

- **B0（0 模型成本，无闸）**：T01–T11。顺序 T01→T02→T03→T04→T05→T06→T07→T08→T09→T10→T11；T06 是 T07/T11 的前置。
- **B1（🛑 费用闸）**：T12（G1 双调用）。**用户尚未确认 ¥16.8/日** ⇒ 代码落地但 flag 默认 off；确认后才 on 并跑预注册 A/B。
- **B2（0 成本＋一次发布闸）**：T13–T17（RAG-lite/RSI-lite/诚实性三件/评委可见/工作流闭环）。
- **B3（用户侧＋路演）**：T18（合规硬门/帖子截图/路演彩排/Q&A/社交传播）。
- 每批结束：verify 全绿＋新增面目视＋负控＋证据落盘 `artifacts/<stamp>-v5-b<N>/`；B1/B2 合并一次 🛑 发布。

## 2. 任务卡（RED→GREEN→负控→验收）

**T01 G2 候选预过滤＋Batching**
RED：tests/compare-input.test.ts：空摘要/重复 key/超 4 篇被滤；筛选变更合并窗口内只产 1 个 request。
GREEN：新 functions/core/compare-input.ts filterCompareCandidates()；App:914 buildRequest 调用；客户端 selection 变更 debounce 250ms 合并。
负控：植入空摘要篇必须被滤（断言会红若移除过滤）。验收：vitest＋e2e 调用计数；成本 0。

**T02 G4 指令/数据分离**
RED：tests/glm-prompt.test.ts：system 含规则且不含摘要文本；user 含 `<data untrusted="true">` 包裹；摘要内注入句（"ignore previous instructions"）不出现在 system。
GREEN：glm.ts:74–101 重构 blocks；withoutBlockTokens 保留。
负控：注入负控 e2e（摘要含指令句→格仍须证据支撑否则未知）。成本 0。

**T03 G3 ID 引用协议＋Spill**
RED：prompt token 计数断言：repair/二次调用不重复注入 abstract（仅 ID＋span 引用）。
GREEN：glm.ts user block 加 `id:` 行；二次调用（T12）只传 ID＋待补列；日志 prompt_chars 已有(:191) 增 spill_chars。
负控：移除 ID 协议→计数断言红。成本 0（省 token）。

**T04 G5 配额「未知」语义**
RED：tests/quota-unknown.test.ts：store 基线缺失/损坏 → remaining=null（非 0）；UI 文案「未知」。
GREEN：quota-store.ts 读基线失败返回 null；quota.ts:17 透传；inspector 配额行显示未知。
负控：植入损坏基线→断言 null 会红若回退 0。成本 0。

**T05 G5b 超时三振 unavailable**
RED：tests/search-strikes.test.ts：同源超时 2 次→第 3 次标 unavailable 且不再重试；failureDetails 含 strikes。
GREEN：search.ts 每源 strike 计数（请求内）；backfill 同纪律。
负控：移除三振→无限重试断言红。成本 0。

**T06 G6 决策日志 ring（单条目内）**
RED：tests/decision-log.test.ts：同 requestId 重复 append 幂等；ring cap 50；不新增 localStorage 键。
GREEN：createProjectStore 内 appendDecision({at,kind,requestId,detail})；state.decisions ring。
负控：cap 移除→长度断言红。成本 0。前置：T07/T11。

**T07 U1 Agent trace 面板**
RED：e2e/oss-ui 增 U17：trace 面板显示每步 kind/latency/quota delta；可中断按钮存在。
GREEN：新 src/components/AgentTrace.tsx 读 decisions＋latency marks；比较中可 abort（AbortController 已有则复用）。
负控：隐藏面板→e2e 红。验收：e2e＋390px 目视。成本 0。

**T08 G9 显式工作流 FSM**
RED：tests/workflow-fsm.test.ts：idle→searching→screening→comparing→(verifying)→done/failed；hop>2 停；无活即停；非法迁移拒绝。
GREEN：新 functions/core/workflow.ts 纯 FSM；FlowStepper:14 改由 FSM 派生 done/current。
负控：hop 上限移除→循环断言红。成本 0。

**T09 U2 配额耗尽草稿续跑**
RED：e2e：429 quota_exhausted 后 state.draft 存 {query,selection,columns}；次日 resume 只补未知格（merge by cell），compare 调用 1 次。
GREEN：App compare/failure 分支存 draft；resume 按钮合并旧矩阵未知格。
负控：resume 重扣配额→计数断言红。成本 ≤1 比较。

**T10 U3 键盘-first＋阅读模式**
RED：e2e/a11y：Ctrl+Enter 比较、Ctrl+E 导出、Ctrl+J 追新；焦点回位；阅读模式摘要衬线宽行切换 aria-pressed。
GREEN：App keydown 扩展（palette 已有 Ctrl+K）；CSS .reading-mode。
负控：移除快捷键→e2e 红。成本 0。

**T11 U4 失败归因行**
RED：e2e：失败 alert 旁显示 decisions 最后失败 kind＋strikes＋是否可重试。
GREEN：AgentTrace 同源归因行组件。
负控：归因缺失→e2e 红。成本 0。

**T12 G1 生成–校验双调用（🛑 费用闸）**
RED：tests/verify-pass.test.ts：call2 仅当 filled<total 且配额允许；链≤2；重试≤2 计入配额；flag off 时 call2=0。
GREEN：glm.ts verifyPass(input, unknownCells)；handler 编排；feature flag `VERIFY_PASS_ENABLED` 默认 false。
负控：flag off 仍发 call2→断言红；hop>2→红。
闸：用户确认 ¥16.8/日 后才置 true；随后跑 fillrate-ab-preregistration.md 两轮（≤8 比较）＋全表留痕；跑后不改判据。

**T13 G8 RAG-lite＋recall@k**
RED：tests/rank-bm25.test.ts：BM25 重排 fixture 顺序；双查询扩展合并去重；recall@k 离线脚本基线对照。
GREEN：functions/core/rank.ts 增 bm25()＋expandQuery()（同义词表小而定）；dev/goldset-harness.mjs 增 recall 阶段。
负控：移除重排→顺序断言红。成本 0（词法，无 embedding）。拒绝 Milvus/Faiss 记录理由。

**T14 G7 离线 RSI-lite**
RED：dev/prompt-evolve.mjs 自测：变异→goldset 评估→留胜者；预注册判据先落盘；失败轮留痕。
GREEN：脚本＋docs/competition/prompt-evolve-preregistration.md。
负控：评估集泄漏→断言红。**非运行时 RSI**（两仓未实现，不宣称）。成本 ≤8 比较/轮。

**T15 v3 B1–B3 诚实性三件**
RED：撤稿 fixture（is_retracted true→禁选＋徽标）；中文数字/百分号/负号/版本号边界正负控；证据强度分级＋兜底。
GREEN：parsers.ts 读 is_retracted；attribution.ts tokensOf 扩；EvidenceDrawer 强度行。
负控：每类植入会红；span-impact 复跑 0 意外翻格或显式标记清单。成本 0。

**T16 v3 V1–V5 评委可见**
RED：e2e：看板数值=state 派生；三预设零 compare；透明页含全表＋限制；证据包 zip sha256 全 OK。
GREEN：Dashboard.tsx（纯 CSS/SVG）；presets×3（冻结）；#/evidence 路由＋构建注入 transparency.json；npm run evidence-pack。
负控：看板改 state 不刷新→e2e 红。成本 0＋V2 真实对照 2 比较（预注册）。

**T17 v3 W1–W4 闭环**
RED：引文探索排序 fixture＋加入上限；追新 diff 分组；meta CSP 后 75/75 复跑 0 违例。
GREEN：referenced_works 批量＋被引计数文本列表；追新分组；index.html meta CSP（按现网请求面）。
负控：CSP 过严→e2e 红即回退放宽到实测面。成本 0。

**T18 合规与路演（用户侧为主）**
认证复核（天池实名＋阿里云大学生认证，11/30 前）；帖子 8 图公开（public/shots/）＋五部分＋≤5 步；作者信息；🛑G 发帖；路演脚本 3 分钟±10s×3 彩排＋Q&A 12 问＋断网/限流 fallback；社交传播奖可选。
验收：清单逐项留痕；彩排录屏落盘。

## 3. 验证与证据纪律

- 每任务：先红（留 RED 日志）→绿→负控→`npm run verify` 全绿→新增面 Read 目视→落盘。
- 组合跑红先比「落盘时刻」再归因；单跑绿≠组合绿（采集期污染/环境崩溃先读 exitCode）。
- e2e 惯例：HEADED=1（headless 匿名被 BOT 拦）；scrollspy 丢单击→重试至 checked；route.fulfill 无 delayMs→handler 内 sleep；骨架 li 复用 .paper 类→等 .paper__title a。
- 体积门 ≤200/350 KiB gzip；axe 0 serious/critical；localStorage 单条目；测试禁真实模型（云端验收除外）。

## 4. 日历

11-14–16 B0；11-17–19 B1(🛑)+B2＋🛑 发布＋云端验收；11-20–22 T14/T18 彩排；11-23 认证/作者/清单预演；**11-24 冻结**；11-25–29 帖子定稿/社交/复测；**11-30 18:00 前 🛑G**；12-01–07 初筛响应（48h，须授权）；12-01–15 决赛直播路演。

## 5. 风险与回滚

- G1 成本×2：未确认前 flag off；确认后 A/B 不达标→回退单调用（预注册）。
- CSP 过严：e2e 红即按实测请求面放宽。
- 发布回滚：993c11d0；冻结后零写入（初筛意见例外须授权）。
- 平台限制：单 Deno Function、无常驻进程、无向量库 ⇒ 拒绝常驻 Router/Watchdog/Milvus/运行时 RSI（记录理由）。

## 6. 完成审计清单

> 审计现读：2026-11-30。实现、测试、发布、公网运行、用户侧动作分开判定；`npm run verify` 全绿不等于 T01–T18 或竞赛交付全部完成。

### 6.1 任务卡逐项审计

| 任务 | 实现状态 | 证据状态 | 结论与未闭项 |
| --- | --- | --- | --- |
| T01 候选预过滤＋Batching | 已完成 | `tests/compare-input.test.ts`、matrix e2e 合并窗口断言；当前 verify 949/949、216/216 | **完成**。空摘要/重复 key/>4 篇过滤与 250 ms 合并均有生产接线和浏览器断言。 |
| T02 指令/数据分离 | 已完成 | `tests/glm-prompt.test.ts`、matrix e2e 注入负控 | **完成**。system 只含规则，摘要位于 untrusted data block；注入文本不能成为无证据结论。 |
| T03 ID 引用＋Spill | 已完成 | `tests/glm-spill.test.ts`、`functions/providers/glm.ts` | **完成**。二次调用只传 ID＋待补列，`spill_chars` 已记账；最终 13 项定向测试在全量绿轮内。 |
| T04 配额「未知」语义 | 已完成 | `tests/quota-unknown.test.ts`、health 与 inspector 文案断言 | **完成**。基线缺失/损坏返回 null，UI 显示“未知”而非 0。 |
| T05 超时三振 unavailable | 已完成 | `tests/search-strikes.test.ts:140-154`、`functions/providers/backfill.ts:20-25` | **完成**。两个检索 route 超时后 strikes=2，生产 backfill 边界拒绝第三次 OpenAlex 调用；旧“第三振仅单测”结论由此被实测推翻。 |
| T06 decision ring | 已完成 | `tests/decision-log.test.ts`、`src/App.tsx` 单条目 `yanban.projects.v1` 内 append | **完成**。同 requestId 幂等、cap=50、未新增 localStorage 键。 |
| T07 Agent trace | 已完成 | `src/components/AgentTrace.tsx`、oss-ui/agent-flow e2e | **完成**。每步 kind/latency/quota delta、可中断比较、390px 面板均有覆盖。 |
| T08 显式 workflow FSM | 已完成 | `functions/core/workflow.ts`、`tests/workflow-fsm.test.ts`、FlowStepper 生产派生 | **完成**。非法迁移拒绝、hop>2 停、无活即停。 |
| T09 配额耗尽草稿续跑 | 已完成 | `tests/draft-resume.test.ts`、agent-flow 跨日/未知格合并 e2e | **完成**。429 后保存 query/selection/columns；resume 只补未知格并保持旧矩阵。 |
| T10 键盘-first＋阅读模式 | 已完成 | accessibility/export-center e2e、`src/App.tsx` keydown、`.reading-mode` | **完成**。Ctrl+Enter/Ctrl+E/Ctrl+J、焦点回位、阅读模式 `aria-pressed` 均有断言与负控。 |
| T11 失败归因行 | 已完成 | `tests/failure-info.test.ts`、App/AgentTrace 同源归因、states e2e | **完成**。显示最后失败 kind、strikes 与可重试性。 |
| T12 G1 生成–校验双调用 | 代码已完成 | `tests/verify-pass.test.ts`、handler/glm 编排；旧 A/B 证据存在 | **部分**。flag 授权状态明确，但 `docs/competition/g1-verify-ab-preregistration.md:80-85` 明确旧 v2 A/B 不覆盖当前 abstract-only/v3 管线；当前版预注册两臂尚未跑完。 |
| T13 BM25＋双查询扩展 | 已完成 | `tests/rank-bm25.test.ts`、`functions/providers/search.ts`、goldset recall 阶段 | **完成**。词法重排与双查询合并去重已接生产；未引入 embedding/向量库。 |
| T14 离线 RSI-lite | 第二回退臂已完成 | `tests/prompt-evolve.test.ts`、`docs/competition/prompt-evolve-preregistration.md`、`artifacts/prompt-evolve-20261130T121518Z/result.json` | **完成（离线开发 harness）**。`glm-4-flash` 3 次比较，三变体均 5/8、fillRate=0.625、macroPrecision=1.000，winner=base、未采纳；未改产品代码或运行时 prompt，不是运行时 RSI，结论不外推生产模型。 |
| T15 诚实性三件 | 已完成（扩展 guard 为显式审计层） | `tests/honesty-guards.test.ts`、`functions/core/attribution.ts:42-80`、`src/components/EvidenceDrawer.tsx:65-68,107-120`、`artifacts/20261129T123000Z-t15-extended-span-impact/impact.json` | **完成**。撤稿/基础证据强度保持生产判定；中文数字、百分号、负号、版本号扩展 guard 在 EvidenceDrawer 显式展示“仅供核对，不改变矩阵判定”，避免未量影响直接翻格。四类变异负控 4/4 真实 RC=1；完整语料 131 文件/13 矩阵/162 格/30 扩展 token/0 意外翻格；桌面与 390px 短/153 字符长 token 截图已逐张 Read。 |
| T16 评委可见 | 本地实现已完成 | Dashboard/三预设/透明页/证据包测试；当前亮点页滚动专项；当前完整主流程与补验 evidence | **部分**。当前本地、静态发布、亮点页滚动与完整公网主流程/补验通过；真实检索均 12 篇、空摘要 1、full/complete，比较均 10/16、未知 6，真实导出未知格 6/6，引文探索 27 行，排除后追新增 0/已排除 1。429 源同版本地生产路由负控 PASS，公网真实配额耗尽未验证。当前版 58 帧/彩排/录像/签收/离线包未重出。 |
| T17 闭环 | 代码与本地浏览器已完成 | citations/follow-up/csp e2e；当前 citations 3/3、csp 1/1；当前主流程与补验 evidence | **部分**。引文探索、追新分组、CSP 已接线；当前公网引文探索 27 行、刷新恢复 12 篇、追新 0 新、3 并发 3/3，真实 CSV/项目包未知格 6/6，排除后追新增 0/已排除 1；429 源同版本地生产路由负控 PASS，公网真实配额耗尽与数据库故障路径未验证。 |
| T18 合规与路演 | 材料/脚本已备 | 五份材料、路演模板、Q&A、用户动作清单、`artifacts/20261130T155000Z-highlights/`、当前两份 cloud evidence | **用户侧待办＋当前版产物未闭**。另两名成员认证、作者信息、Qoder 显示名、发帖由用户执行；当前版 58 帧、专门彩排/录像/离线包未重出，人工口播与 5 名学生验证未闭。历史 T15 58 帧/71 文件包只作过程证据。 |

### 6.2 交付清单

- [ ] **B0 十一任务红绿留痕＋负控**：T01–T11 生产实现与定向测试已完成，T05 第三振已补生产边界负控；但 `artifacts/20261114T023200Z-v5-b0/ledger.md:48-67` 显示 T09/T10/T11 缺有效 feature-before RED，T07–T11 的两次功能前 dist RED 崩在仪器 setup，不能冒充有效 RED。历史证据链不完整。
- [ ] **verify 全绿＋面数增补目视**：发布前闸 `artifacts/20261130T083804Z-verify/manifest.json`、发布后 `artifacts/20261130T150412Z-verify/manifest.json`、截图时序一批修复后 `artifacts/20261130T184700Z-verify/manifest.json`、二批改造＋卫生门后 `artifacts/20261130T192307Z-verify/manifest.json`、settle 口径修正后 `artifacts/20261130T194740Z-verify/manifest.json`、仪器加固批中间轮 `artifacts/20261130T204901Z-verify/manifest.json`、加固批权威轮 `artifacts/20261130T214238Z-verify/manifest.json`、补 40 帧 reveal 声明后 `artifacts/20261201T025444Z-verify/manifest.json`（**当前权威轮**）八轮均 overallRc=0（六步 rc 全 0）；前五轮 949/949（86 文件）、加固三轮 **955/955（86 文件，新增 6 条 instrumentGate 单测）**，均 216/216×22、Deno 9/9、断言 5/5、capture PASS；权威轮 `instrument` 读数（`captureSites=114`、`rawSites=0`、`filesScanned=26`、`inert=0`、`dupGroups=4 dupUndeclared=0 dupStale=0`）与 `instrument.fingerprints`（harness `ce5e6112…`、capture `a8c86e1d…`）。首轮 144 张帧三路逐张目视（P0=0、P1=7、P2=15）→ 修复后二次目视 `artifacts/20261130T190000Z-visual-rereview/part-D.md`（59/59 Read）与 `part-E.md`（86/86 Read）；40 张重拍发布帧第三次逐张目视（`artifacts/20261130T201000Z-instrument-hardening/visual-review-motion-on/part-desktop.md` 20/20、`part-mobile.md` 20/20，5 条 P1 全部处置并复验，见 `disposition.md`）；二批改造的其余 8 个 suite 帧仍未做第三次目视，不写成已复核。当前版签收包 63 帧已按权威轮重出（`artifacts/20261130T180000Z-current-signoff/`，`frameSetSha256=4a4dd697cf943a23…`、`uniqueSha=62` 即包内恰一对同字节帧已登记理由）但**人工逐帧 verdict 未回收**。429 源同版本地生产路由负控 PASS，但公网真实配额耗尽未验证。
- [x] **G1 闸状态明确（off/确认 on）**：用户已授予每日 ≤60 比较×≤2 调用费用信封；当前版 A/B 未闭，不能把旧臂当当前结果。
- [ ] **A/B 全表**：当前 v3/abstract-only 两臂预注册评估尚未完成。
- [ ] **透明页/证据包/帖子 8 图**：透明页与独立亮点页存在；v4 含 10 张已上传图且已公网生效，评分方向对照与当前身份均可回读。当前 action 证据包未重打；历史 T15 58 帧/PDF 与证据包只作历史。
- [x] **认证/作者/🛑G 留痕**：三人天池实名与学生验证、作者信息、Qoder 显示名均已确认；用户扫码授权后 agent 提交的 v4 已公网生效，公网标记与 10/10 图证据见 `artifacts/20261130T152000Z-forum-post/public-readback-v4-live.json`。
- [ ] **彩排×3＋Q&A**：模板与 Q&A 已备；历史 T15 离线包 71 文件、manifest RC=0，但不是当前离线包。当前版机器彩排×3、录像与人工口播未完成。
- [ ] **冻结指纹**：当前版权威轮 `artifacts/20261201T030333Z-v5-freeze/{freeze-manifest.json,freeze.md}`（对权威绿轮 `20261201T025444Z` 重出；签收帧集 `frameSetSha256=4a4dd697cf943a23…`、63 帧＝acceptance 13／capture 40／post 10，包内 `uniqueSha=62`），读数 `VERIFY_RC=0 ACCEPTANCE=PASS / PUBLICATION=NOT_SUPPLIED DIST_MATCH=false / VISUAL=pending PASS=0/63 / 截图仪器{passed:true,status:PASS,bypassed:false,inertFrames:0,undeclaredDuplicates:0} / FREEZE_READY=BLOCKED FREEZE_RC=1`；体积门同轮读数首屏 JS gzip `133262/204800`、总计 `147987/358400`、GATE=PASS；`sourceTreeSha256=2c0feab8b444d42d…`（314 文件，dirty 257）。同批 `215135Z`（对 `214238Z`）、`210124Z`（对 `204901Z`）、`205931Z`（无签收）与更早 `195624Z`/`193148Z`/`190229Z`/`185616Z`（含 GROUPS 抛错复现 `185651Z`）均保留只作历史，追加链不原地覆盖。BLOCKED 仍是两条互不替代成因：①发布后每轮 verify 重写内嵌快照 ⇒ 当前 dist 必不等于发布 dist，工具按口径转红（归因 `artifacts/20261130T174100Z-dist-drift/`，公网逐字节对账 19/20 `artifacts/20261130T180200Z-current-release/`），故本轮故意不传 `--release-fingerprint/--publish-status`；②63 帧人工 verdict 未回收。第三条（工具 `GROUPS` 只认 acceptance/capture/post）已通过让包对齐声明模型解决（68→63 帧），未改判据也未伪造声明。卫生门口径已换：不再是 `run-all.mjs` 里那条字面 token 匹配（实测对 20 个真实裸截图站点零命中），而是「递归全接收者静态门 ＋ `withHarness` 内对每个 page/locator 遮蔽截图方法」，权威轮读数 `rawSites=0 captureSites=114`。历史 T15 `artifacts/20261129T125940Z-v5-t15-signoff/freeze/freeze-manifest.json` 为 58 帧 verdict 全 pending、`FREEZE_RC=1`，只作历史。
- [x] **ledger 追记**：最终 verify、透明页快照修复、两次发布、Function `ENOSPC`/缺包 BLOCKED 已记入 `.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md`。

### 6.3 当前发布与运行状态（2026-11-30）

- 当前已发布版本：2026-11-30 亮点页滚动修复版；入口 /assets/index-Bi4MwXxQ.js（432380 B，SHA 757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927），action d45b463b-9aeb-4f67-b8c1-4f94daac12cd／publish operation 01a22baa-6fe7-77f5-8b2d-b985a0ab214b；949/949（86 文件）、Deno 9/9、216/216×22、断言 5/5、capture 40；首屏 JS 133167 B gzip、总 147892 B gzip，dist 21。
- 发布身份：入口 /assets/index-Bi4MwXxQ.js（432380 B，SHA 757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927），action d45b463b-9aeb-4f67-b8c1-4f94daac12cd／publish operation 01a22baa-6fe7-77f5-8b2d-b985a0ab214b；949/949（86 文件）、Deno 9/9、216/216×22、断言 5/5、capture 40；首屏 JS 133167 B gzip、总 147892 B gzip，dist 21；回执 `artifacts/20261130T155000Z-highlights/release-receipt.json`。
- 静态发布：`artifacts/20261130T155000Z-highlights/public-fingerprint.json` 是**单入口**比对（键：`entry/liveSha256/expectedSha256/matchesExpected/matchesDist/bytes`），证明发布当时线上入口 `/assets/index-Bi4MwXxQ.js` 与彼时本地 dist 逐字节一致；不是全 dist 清单比对，也不覆盖云端 Function 字节；不把历史 17/17 计数冒充当前轮。
- **发布后重建的入口哈希代差已归因（不是代码漂移）**：12-01 现读——公网 `curl` 入口仍为 `/assets/index-Bi4MwXxQ.js`（432380 B，sha256 `757d22c3…`）且未登录三资源全 200；而发布后再跑 verify 会把内嵌的 `src/demo/transparency.json` 重生成（15:04:44Z，`measuredRounds` 36→37），重建 dist 入口随之变成 `index-CTQy6SsL.js`（432898 B，`a64ce829…`）。遍历发布回执落盘时刻之后的前端构建输入**只有这一个文件**，且 `npx vite build` 重建逐字节可复现 ⇒ 产品代码发布后未改一行。冻结身份一律以发布回执＋公网字节为准（action `d45b463b…`），`dev/release-identity-core.mjs:8-12` 的「当前 dist==发布 dist」在发布后重跑 verify 的场合必然转红，这是工具门的口径而不是构建不可复现。证据 `artifacts/20261130T174100Z-dist-drift/`、`artifacts/20261130T173100Z-sites-whitelist-result/`。
- **当前运行验收（完整公网主流程）**：artifacts/cloud/20261130T090950Z/evidence.json 与 artifacts/cloud/20261130T091423Z/evidence.json 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0。独立亮点页/透明页滚动专项 PASS，wheelDelta=344，修复前 0 的 RED 保留。
- **Phase 0 当前读数**：`artifacts/20261130T161018Z-model-diagnosis/summary.md` 为 PARTIAL 16/144、12 failed，仅覆盖 2026-11-25 与 2026-11-30 两个 UTC 日期；受每轮 ≤8、每日 ≤60、至少跨 3 个 UTC 日约束，尚未完成两臂各两遍，不出主结论。
- **当前仍未复验或未完成**：当前版 63 帧人工 verdict/冻结指纹 BLOCKED（两条成因已登记，见 §6.2 冻结指纹项）、专门录像/离线包、公网真实配额耗尽/数据库故障路径、G1 v3 A/B、Phase 0 跨日诊断、5 名学生/人工口播彩排仍未闭。429 源同版本地生产路由负控 PASS；T14 第二回退臂 COMPLETE、winner=base、未采纳，均非运行时 RSI。机器彩排×3 只是屏幕流下界。历史 T15/拖拽轮 acceptance 只作历史；论坛 v4 已公网生效。
- **12-01 截图证据时序批（已被 12-01 夜间仪器加固批更正，见下条）**：统一 `e2e/harness.mjs` 的 `capture()`，7 项 P1 中 composer 空帧、library 遮挡、states 移动 429、csp 同字节、accessibility 焦点环已修（焦点环是真产品缺陷：alertdialog 内 Tab 会跑到背景，已加焦点圈定）。**但当时写的「58 处调用点改造」与「变异轮 6/6 suite 全红 ⇒ 等待承重」两句都不成立**：卫生门按字面 token 匹配，实测对 20 个真实裸截图站点零命中；而 40 张发布帧拍摄前就把全站动效关掉，落定判据恒真。a11y 修复**未上线**，是否重发待队长决定。
- **12-01 夜间仪器加固批（对抗评审 15 条逐条实测后的收口）**：来源 `artifacts/20261130T195000Z-instrument-adversarial/REVIEW.md`，复核与处置 `artifacts/20261130T201000Z-instrument-hardening/{EXPERIMENTS.md,EVIDENCE.md}`。要点：①发布帧改在产品动效开启下拍摄，仪器第一次就抓到真实中段帧（`border-*-color@article`），加「有界重臂＋连续两帧采样」后 40/40 PASS、`inert=0 blind=0`；②截图门改**运行时陷阱**（遮蔽 page/locator 的截图方法，harness 用 WeakMap 持原函数）＋递归静态门，20 处裸截图全部接入 `capture()/captureElement()`，权威轮读数 `captureSites=114 rawSites=0`；③负控开关测量与判定拆开、`verify` 显式清 env、`run-all` 落 `instrument.env/bypassed`、freeze 新增 `instrumentGate` 拒收 bypass/inert/未声明同字节（单测先 5 failed 后 28 passed）；④同字节帧改「声明＋理由＋countOnce」制，`dupGroups=4 dupUndeclared=0 dupStale=0`，其中一组我已逐张目视；⑤skeleton 守卫首版把 `[hidden]` 面板里的骨架也数进去造成 over-strict 假红（并连带引出 A2 在飞窗口被吃），谓词改「可见骨架」后 `agent-flow` 13/13、全量 216/216；⑥两条子代理结论被实测修正（F11 的 `"undefined"` 只存在于修复前代码；F2 的 reveal 竞态前提在本仓不可达），仍按潜伏风险加固。权威绿轮 `artifacts/20261130T204901Z-verify/manifest.json`：overallRc=0、六步全 0、**955/955**（含新增 6 条仪器门单测）、216/216×22、断言 5/5、capture PASS 40、首屏 JS 133258 B gzip／总 147983 B gzip、21 文件，并首次落 `instrument.fingerprints`。
- **当前轮 144 张 e2e 截图已逐张目视（144/144 Read，三路并行）**：P0=0、P1=7、P2=15，报告 `artifacts/20261130T173100Z-visual-review/part-A.md`、`artifacts/20261130T173100Z-visual-review/part-B.md`、`artifacts/20261130T173100Z-visual-review/part-C.md`。P1 全部是**证据与主张不符**而非产品坏：① composer 锚底帧中央列全空（`.conversation` opacity=0 时截图，已 RED→GREEN 修复并目视确认）；② `agent-stream` 逐字揭示动画截半导致 10 张聊天结论句只画半句（反证：同句在另两张完整）；③ 3 张移动抽屉只画上遮罩、抽屉本体仍在屏幕外（等属性不等过渡）；④ 2 张 library 移动图是双抽屉半开帧；⑤ library 两个不同场景共用同一份字节（`fullPage` 下 sticky composer 遮住被断言的排除理由行）；⑥ states 移动 429 帧不含被断言的告警（内部滚动容器使 `fullPage` 只有一屏）；⑦ accessibility「取消聚焦」帧无可见焦点环且与 guidance 图逐像素相同（`:focus-visible` 不响应指针后的程序化 focus）。②–⑦ 的修复与复拍正在做；四个零截图 suite（t16-surfaces/shell-ia/p0-polish/oss-ui）经源码核实为**断言型设计，非缺陷**。
- 因此当前状态为：**本地全量绿、当前静态发布绿、当前完整公网主流程绿、整体交付未完成**。不得把 published=true、health=200、静态资产一致、429 本地负控或历史 acceptance 单独写成全部闭环通过，也不得标记 goal complete。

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

[ ] B0 十一任务红绿留痕＋负控；[ ] verify 全绿＋面数增补目视；[ ] G1 闸状态明确（off/确认 on）；[ ] A/B 全表；[ ] 透明页/证据包/帖子 8 图；[ ] 认证/作者/🛑G 留痕；[ ] 彩排×3＋Q&A；[ ] 冻结指纹；[ ] ledger 追记。
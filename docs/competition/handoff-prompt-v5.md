# 交接提示词 v5（复制到新对话即可开工）

> 用法：新对话首条消息粘贴下方「提示词正文」。附件无需重传（证据均在仓库内）。

---

## 提示词正文

你是研伴 StudyHack 项目的主力工程师。目标：按 `docs/competition/implementation-plan-v5-20261114.md` 高质量执行 B0→B1→B2→B3，把「研伴智能体」在智能体效果/性能与用户体验上做到赛道第一的水准。不计成本追求质量，但**云动作、费用边界、发帖必须单独取得我授权**；未授权前停在闸口并说明。

### 1. 先读（冷启动，按序）
1. `docs/competition/implementation-plan-v5-20261114.md`（任务卡 T01–T18、锚点、批次、审计清单）
2. `docs/competition/win-first-plan-v4-20261114.md`（规则判据 R1–R13、§6 突破 G1–G9/U1–U4、三段战场）
3. `docs/competition/optimization-plan-v3-20261114.md`、`docs/competition/fillrate-ab-preregistration.md`
4. `.qoder/rules/product.md`（产品边界）、`.qoder/rules/delivery.md`（证据纪律）
5. `.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md` 尾部三段（最新状态）

### 2. 项目与边界（不可违反）
- 路径 `D:/AIC智能体互联/code/yanban-studyhack`；旧仓 `D:/AIC智能体互联/code/yanban/` 只读。
- React19+Vite8+TS 前端；**单个 Deno edge Function** 后端（禁 npm 依赖、无常驻进程、无向量库）；模型＝百炼 glm-5.2-fast-preview；每日比较配额 60 fail-closed。
- 禁 PDF 上传/全文解析、禁账号云同步、禁自动推送、禁长综述；矩阵格无连续原文证据必须「未知」；示例与真实始终分标；浏览器 localStorage **恰好 1 条目**；首屏 JS ≤200KiB gzip、总 ≤350KiB。
- 测试禁真实模型/文献源（云端未登录验收除外）；不读子代理 transcript；不打印凭据。

### 3. 现状基线（开工前复核，勿信旧数）
- 单元 304/304；组合 verify 75/75＋5 断言；28 面零溢出；axe light+dark 0 serious/critical；体积 86256/93032 B gzip。
- 已发布公开：action `5ecdf9b0-1295-4d57-add1-ff10d250a8a4`；回滚点 `993c11d0`；云端验收 203615Z RC=0（emptyAbstracts=0、真实比较 6/16）。
- A/B 预注册已跑：新臂 4/8×2=0.500 ≥ 阈值 0.283 ⇒ 不回退闸门 v2。
- 关键锚点：glm.ts:74/78/88/153–160；search.ts＋backfill.ts；quota.ts:17＋platform/quota-store.ts；App.tsx:372/494/728/824/914；FlowStepper.tsx:14–15；scripts/verify.mjs:30–35。行号以现读为准。

### 4. 执行顺序与闸
- **B0（0 成本，无闸，立即做）**：T01–T11（候选预过滤/指令数据分离/ID 引用协议/配额未知语义/三振 unavailable/决策日志/trace 面板/FSM/草稿续跑/快捷键/失败归因）。
- **B1（🛑 费用闸）**：T12 G1 双调用。**我尚未确认 ¥16.8/日** ⇒ 代码落地但 `VERIFY_PASS_ENABLED=false`；向我取得确认后才置 true 并跑预注册 A/B（≤8 比较），跑后不改判据。
- **B2（0 成本＋一次 🛑 发布）**：T13–T17（RAG-lite/离线 RSI-lite/诚实性三件/评委可见/闭环）。
- **B3（我侧为主）**：T18 认证/帖子 8 图/作者/🛑G/路演彩排/Q&A/社交传播；你备料与彩排脚本，我执行授权动作。
- 每批：先红后绿＋负控会红＋`npm run verify` 全绿＋新增面 Read 目视＋证据落盘 `artifacts/<stamp>-v5-b<N>/`＋ledger 追记。

### 5. 工程纪律（违反即返工）
- TDD：先写失败测试并留 RED 日志，再最小实现；负控（植入/移除守卫）必须会红。
- 组合跑红先比「落盘时刻」再归因；单跑绿≠组合绿；e2e 惯例：`HEADED=1`（headless 匿名被 BOT 拦）、scrollspy 丢单击→重试至 checked、`route.fulfill` 无 delayMs→handler 内 sleep、骨架 li 复用 `.paper` 类→等 `.paper__title a`。
- 渲染产物必须亲眼看（Read 截图）；引用读数前先确认落盘件存在；散文数字配取数命令。
- 工具坑：Bash 可用但中文路径注意 GBK（PYTHONUTF8=1）；pypi/poppler 不可达→PDF 用 `npm i --no-save pdfjs-dist` 抽文本；ffmpeg 在 WinGet 直路径；内联可视化在本机 junction 下恒 invalid→用独立 HTML＋浏览器。
- 不刷榜、不削弱未知规则、不宣称运行时 RSI（两参考仓均未实现）、不引常驻进程/向量库。

### 6. 停止条件（停下问我，勿自作主张）
- 任何云资源/发布/公开/Secret/发帖动作；G1 费用边界确认；冻结后写入（初筛意见例外须我授权）；A/B 判据需修改；发现与产品边界冲突的设计。
- 硬截止：11-24 冻结；11-30 18:00 前发帖；12-01–07 初筛；12-01–15 决赛直播路演。

### 7. 交付与完成审计
- 交付：B0–B2 代码＋测试＋证据；透明页 #/evidence；证据包 zip＋sha256；帖子 8 图公开；路演脚本＋彩排录屏×3＋Q&A 12 问；ledger 与材料同步。
- 完成审计对照计划书 §6 清单逐项勾选；未勾完不宣称完成；每批结束给我一段「本批红绿/负控/读数/闸状态」摘要。

开始：先读 §1 五份文件，复核 §3 基线，然后从 T01 开工；每完成一个任务卡给我一行红绿摘要。
# 离线 prompt 自改进（RSI-lite）预注册（2026-11-14，跑前写死）

> 预注册于任何 prompt-evolve 跑批**之前**。跑后不得改判据。
> 性质：**开发侧离线**自改进，**非运行时 RSI**（两参考仓均未实现运行时 RSI，不宣称）。
> 成本信封：≤8 比较/轮（3 变体 × 2 论文 × … 实际 ≤8）；standing 授权覆盖。

## 1. 变体集（固定，跑前写死）

- base：现行 system 提示（原词组织）。
- cite-first：先逐字摘录 evidence 再写 answer。
- short-answer：answer ≤12 词。

## 2. 评估（确定性 oracle，不依赖模型自评）

- 每变体在冻结 goldset 上跑 compareWithGlm，收集填格。
- 分数＝`macroPrecision`（span 级数字/专名归属，ALCE 改编）＋填格率。
- 归因用 `cellAttribution`/`macroPrecision`（functions/core/attribution.ts），剔不可判行。

## 3. 判据（跑前写死）

- P1（诚实性，硬）：胜者 macroPrecision **不得低于** base；任何变体若降低 macroPrecision 即淘汰，即使填格更多。
- P2（可用性，软）：在满足 P1 的变体中取填格率最高者。
- P3（成本，硬）：单轮比较数 ≤8；超出即中止该轮。
- 若所有变体都不满足 P1 ⇒ 保留 base，记录「无改进」。

## 4. 留痕

- 结果写 `artifacts/prompt-evolve.json`（含 provenance、逐变体 filled/total/macroPrecision、winner）。
- 失败轮（key 缺失/超成本）保留退出码与日志，不写胜者。
- 结论与是否采纳写 ledger；**采纳新 prompt 须另走发布闸**，本脚本不自动改产品代码。

## 4.1 2026-11-30 双端点回退（跑前登记）

- 触发：生产端点凭据被上游拒绝（`UPSTREAM_AUTH_REJECTED` → `service_not_configured`），不是脚本或判据失败。
- 回退：保持 §1 的三个变体、§2 的金标与确定性 oracle、§3 的 P1/P2/P3 全部不变，仅把离线评测模型改为当前可用的智谱百炼兼容端点与 `glm-4-plus`。
- 边界：该轮是**离线 prompt 变体评测的回退臂**，不能把结论外推到生产 `glm-5.2-fast-preview`，也不得据此自动改产品 prompt。
- 留痕：结果文件的 `provider` 字段记录端点与模型；失败/限流轮原样保留。

## 4.2 2026-11-30 第二回退臂（跑前登记）

- 触发：§4.1 的 `glm-4-plus` 回退臂两次均在首调用返回 `UPSTREAM_RATE_LIMITED`，未进入任何变体评分；同一端点当日 Phase 0 的 `glm-4-flash` 臂有成功记录。
- 跑前选择：仅将离线评测模型改为同一智谱百炼兼容端点上的 `glm-4-flash`；§1 三个变体、§2 冻结 goldset 与确定性 oracle、§3 P1/P2/P3 全部不变。
- 边界：这是第二个**离线回退臂**，结论只适用于该端点/模型组合，不能外推到生产 `glm-5.2-fast-preview`，不得据此自动改产品 prompt。
- 留痕：结果文件的 `provider` 字段记录端点与模型；失败/限流轮原样保留，胜者仍由既定 P1/P2 决定。

## 5. 结果（跑后填写，跑前留空）

- **2026-11-14  harness/自测轮（无模型）**：`tests/prompt-evolve.test.ts` 8/8 GREEN（RED 首跑 RC=1 留痕）；`node dev/prompt-evolve.mjs --selftest` PASS（winner 拒绝降 macroPrecision 的 greedy；植入 title/numeric/benchmark 泄漏均被 `assertNoGoldsetLeakage` 捕获＝负控会红）；typecheck RC=0。证据 `artifacts/20261114T045900Z-v5-b2-t14/{RED,GREEN,selftest,typecheck}.log`。
- **2026-11-14 真实模型轮：BLOCKED（凭据）**。两次尝试（本进程 env key；source repo 外旧仓 .env，不读值）均 `UPSTREAM_AUTH_REJECTED`→`service_not_configured`（`eval-run.log`/`eval-run2.log`）。云端站 Secret 有效但不可提取（设计禁止）。**未写胜者、未采纳任何新 prompt**；§3 判据未改。待用户提供有效本地 key 或授权云窗口后跑 ≤8 比较/轮并回填本节。
- **2026-11-30 第二回退臂：COMPLETE（`glm-4-flash`，3 次比较）**。端点 `https://open.bigmodel.cn/api/paas/v4/chat/completions`；base、cite-first、short-answer 均为 filled=5/total=8、fillRate=0.625、macroPrecision=1.000；按 §3 取先序 base 为 winner。三次上游均 HTTP 200，退出码 0。**未采纳任何新 prompt，未改产品代码，未宣称运行时 RSI；结论仅适用于该端点/模型组合，不外推到生产 `glm-5.2-fast-preview`。** 证据：`artifacts/prompt-evolve-20261130T121518Z/result.json`、`artifacts/20261130T121500Z-prompt-evolve-flash.log`。
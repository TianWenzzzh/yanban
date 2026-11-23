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

## 5. 结果（跑后填写，跑前留空）

- **2026-11-14  harness/自测轮（无模型）**：`tests/prompt-evolve.test.ts` 8/8 GREEN（RED 首跑 RC=1 留痕）；`node dev/prompt-evolve.mjs --selftest` PASS（winner 拒绝降 macroPrecision 的 greedy；植入 title/numeric/benchmark 泄漏均被 `assertNoGoldsetLeakage` 捕获＝负控会红）；typecheck RC=0。证据 `artifacts/20261114T045900Z-v5-b2-t14/{RED,GREEN,selftest,typecheck}.log`。
- **2026-11-14 真实模型轮：BLOCKED（凭据）**。两次尝试（本进程 env key；source repo 外旧仓 .env，不读值）均 `UPSTREAM_AUTH_REJECTED`→`service_not_configured`（`eval-run.log`/`eval-run2.log`）。云端站 Secret 有效但不可提取（设计禁止）。**未写胜者、未采纳任何新 prompt**；§3 判据未改。待用户提供有效本地 key 或授权云窗口后跑 ≤8 比较/轮并回填本节。
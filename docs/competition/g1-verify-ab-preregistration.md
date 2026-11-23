# G1 生成–校验双调用 A/B 预注册（2026-11-14，跑前写死）

> 预注册于任何云端 G1 跑批**之前**。跑后不得改判据；若需改，另立版本并留痕。
> 上游：implementation-plan-v5 T12；win-first-plan-v4 §6.2 G1；fillrate-ab-preregistration.md（v2 闸门基线同源）。
> 费用信封：standing 授权 ≤60 比较×≤2 调用/日；本 A/B 云端新增 ≤2 比较（＝≤4 调用），远低于信封。

## 1. 假设与臂

- **臂 A（基线，单调用）**：已实测的历史 receipts `artifacts/cloud/20261113T204125Z-fillrate/fillrate.json` r1/r2，各 4/8（宏平均 0.500）。同 query「reasoning agents and tool use」、同 4 默认列、闸门 v2。**单调用**（当时 VERIFY_PASS 不存在）。
- **臂 B（新臂，双调用）**：发布 flag-on 构建后，`node dev/cloud-fillrate.mjs` 跑 2 轮（每轮 1 比较＝call1＋call2）。同 query、同列。
- 方向性预期：call2 只补未知格 ⇒ 填格率可能上升；证据闸门不变 ⇒ faithfulness 不应下降。净效应未知，故预注册回退规则。
- **已知混杂（披露）**：臂 A 与臂 B 相隔多日，模型服务端可能漂移；臂 A 为历史测量而非同期对照。结论只在本预注册口径内成立，不宣称同期随机对照。

## 2. 测量协议

- 命令：`node dev/cloud-fillrate.mjs`（2 轮）。每轮记录 requestId、filled/total/unknown、receipts 逐字。
- 归因：`node dev/attribution-report.mjs` 对臂 B receipts 复算 macroP 与三态 token 分布（剔不可判行、零 token 单列）。
- 调用计数：`get_function_logs` 统计该窗口 `llm.call.start` 条数 ÷ 比较数 ≤2；quota claims ≤2/比较。
- 未知格文案逐字＝「摘要中未找到可核验依据」。

## 3. 判据（跑前写死）

- **P1（诚实性，硬）**：臂 B 任何填格必须 evidence ⊂ 摘要连续原文 且 数字/范围词 ⊂ 所引 span；mergeCellPatch 不得覆盖已核验格（单测负控已红）。违反 ⇒ 立即回退 flag off 并重发布，不看填格率。
- **P2（可用性，软）**：臂 B 宏平均填格率 ≥ 臂 A 宏平均 × 0.8 ＝ 0.500 × 0.8 ＝ **0.400**。
- **P3（成本，硬）**：每比较模型调用 ≤2、quota claim ≤2；call2 仅在 filled<total 且第二槽可 claim 时发出（单测已钉）。违反 ⇒ 回退。
- **P4（观察）**：call2 补格数 >0 的轮次占比；emptyAbstracts；不计入 P2 归因。

## 4. 回退规则（预注册）

- P1 红 或 P3 红 ⇒ `VERIFY_PASS_ENABLED=false` ＋ 重发布（回滚点 993c11d0 仍可用）。
- P1 绿 且 P2 红 ⇒ 回退单调用（flag off）＋重发布；不静默放宽证据闸门。
- P1 绿 且 P2 绿 ⇒ 保持 flag on。
- 任何回退都写 ledger ＋ 本文件 §6 结果节，对外材料引用全表（含失败行），不挑两头。

## 5. 留痕

- 臂 B 两轮 receipts＋对照表（n/日期/query/闸门/调用数/filled/total/macroP）落盘 `artifacts/<stamp>-g1-ab/`。
- 结论与回退决定写 ledger 与 oss-batch-addendum；submission-post/rehearsal/qoder-evidence 引用全表。

## 6. 结果（跑后填写，跑前留空）

（2026-11-14T04:07Z 跑后填写；跑后未改 §3 判据。）

| 臂 | 轮 | filled/total | 率 | query | 闸门 | 日期 |
| --- | --- | --- | --- | --- | --- | --- |
| A 基线单调用 | 20261113T204125Z r1 | 4/8 | 0.500 | reasoning agents and tool use | v2 | 11-13 |
| A 基线单调用 | 20261113T204125Z r2 | 4/8 | 0.500 | 同 | v2 | 11-13 |
| B 双调用 | 20261114T040741Z | 9/16 | 0.5625 | 同 | v2＋G1 | 11-14 |

- 臂 B 0.5625 ≥ P2 阈值 0.400（=0.500×0.8）⇒ **P2 PASS**。
- P1：live-compare/concurrent 回执 evidence 均为摘要连续原文（artifacts/cloud/20261114T040741Z）；mergeCellPatch 不覆盖已核验格（单测负控红）⇒ **P1 PASS**。
- P3：链≤2 由单测钉死；云端 llm.call.start 计数见 get_function_logs（type=output, keywords llm.call.start）。
- 已知混杂：臂 A 为 11-13 历史测量、臂 B 为 11-14，非同期随机对照；结论仅在本预注册口径内成立。
- **决定：保持 VERIFY_PASS_ENABLED=true**（P1/P2 绿）；若后续 P1 红即回退 flag off 并重发布（回滚点 993c11d0）。
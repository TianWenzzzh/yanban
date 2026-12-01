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

## 5.1 2026-11-24 补轮仪器 addendum（真实补跑前写入，§3 判据不变）

- §1/§2 要求臂 B 两轮、同 query 与同列，**未要求同两篇论文**。§6 已有 B 首轮 `20261114T040741Z`（4 篇×4 列＝9/16），因此本次只需补 **1 次独立真实比较**作为 B 第二轮。
- 同页同选择重复比较会被产品缓存闸主动禁用（`cmp.request.cacheKey === requestKey`），这是防重复付费设计，不是失败重试点。本次补轮用 `ROUNDS=1 HEADED=1 node dev/cloud-fillrate.mjs` 在全新浏览器 context 中执行一次，避免人为绕过缓存或改产品判据。
- 两次失败尝试 `artifacts/g1-arm-b-r2-20261123T201100Z/` 与 `...201927Z/` 原样保留：均在计划第二轮点击后 90s 未收到 compare 请求；第二份已证明“延迟确认框”不是唯一根因，当前页面同选择按钮受缓存闸禁用。它们不计入 B 第二轮。
- 判据 P1/P2/P3、回退规则、调用上限均不改；补轮若失败仍记 BLOCKED，不拿部分轮次或失败尝试拼成 PASS。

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

## 6.1 2026-11-24 两轮补全结果（§3 判据未改）

按 §5.1 addendum，在全新浏览器 context 用 `ROUNDS=1 HEADED=1 node dev/cloud-fillrate.mjs` 补齐臂 B 第二轮。正式补轮 RC=0，requestId `1e47ddd9-237d-4e12-b1f5-d56349a2fada`，3/8、未知 5；证据 `artifacts/g1-arm-b-r2-20261123T202236Z/`。此前两次尝试均保留且不计入正式轮次。

| 臂 | 轮 | filled/total | 率 | query | 闸门 | 日期 |
| --- | --- | --- | --- | --- | --- | --- |
| A 基线单调用 | 20261113T204125Z r1 | 4/8 | 0.500 | reasoning agents and tool use | v2 | 11-13 |
| A 基线单调用 | 20261113T204125Z r2 | 4/8 | 0.500 | 同 | v2 | 11-13 |
| B 双调用 | 20261114T040741Z r1 | 9/16 | 0.5625 | 同 | v2＋G1 | 11-14 |
| B 双调用 | 20261123T202236Z r2 | 3/8 | 0.375 | 同 | v2＋G1 | 11-23 |

- **P1 PASS**：B r2 的 3 个填格均能在对应论文 title/abstract 找到连续 evidence，所有数字/专名 token 均在所引 span 内；产品 `cellAttribution` 复算 macroPSpan=1.0。逐格结果见 `attribution-audit.json`。B r1 结论沿用 §6。
- **P2 PASS**：B 两轮宏平均 `(0.5625 + 0.375) / 2 = 0.46875 ≥ 0.400`；A 两轮宏平均 0.500。全表与机器复算见 `analysis.json`。
- **P3 PASS**：正式补轮同一 requestId 时间窗 `llm.call.start` 恰好 2 条，`function-logs.json` 未截断。主比较与 maybeVerifyPass 各至多 claim 一次，第二次 claim 成功后才发 call2；quota claim 没有独立云端输出事件，因此该项由调用日志＋生产路径和单测共同证明，不伪称读到了独立 claim 日志。
- **P4 未知**：本轮 emptyAbstracts=4；未捕获首调用矩阵，不能隔离 call2 补格数，不宣称双调用带来本轮增益。
- **决定：保持 `VERIFY_PASS_ENABLED=true`**。已知混杂不变：A 为 11-13 历史测量，B 为 11-14/11-23，非同期随机对照；结论只在预注册口径内成立。

## 7. 2026-11-24 v3/abstract-only 契约边界（追加，不改 §3 判据）

- §6/§6.1 的 A/B 全表是 **v2/title+abstract** 历史测量，保留原结论，不改写为新版结果。
- 当前生产校验器为 v3：标题仅识别论文，evidence 必须来自 abstract 连续原文；旧 A/B **不覆盖** v3 prompt 的失败路径、填格率或 P3 重试语义。
- 在新版真实 A/B 完成前，对外只能写“v2 历史 A/B 已按原预注册通过；v3 当前版尚未完成真实对照”，不得继承 P1/P2/P3 为新版 PASS。
- 摘要-only 修复的 RED→GREEN 与真实字节负控见 `artifacts/20261123T235503Z-v5-b6/negative-control.json`；该证据证明校验会红，不证明模型效果。

## 8. 2026-11-29 v3/abstract-only 当前版固定输入 A/B 预注册（任何新跑批前写入）

本节是当前版新预注册，不追溯改写 §3 或 §6/§6.1 的 v2 历史判据与结果。

### 8.1 假设与臂

- **H0**：在相同 v3/abstract-only 输入下，G1 第二次调用相对单调用没有至少一格的宏平均净增益。
- **臂 A（单调用）**：同一 Site、同一前端与 Function 源码，仅 `VERIFY_PASS_ENABLED=false`；固定输入跑 2 轮。
- **臂 B（双调用）**：同一 Site、同一前端与 Function 源码，仅 `VERIFY_PASS_ENABLED=true`；固定输入跑 2 轮。
- 两臂使用同一份真实检索快照：同 query、同 4 篇论文、同 4 个默认列（方法/数据/指标/局限）、同顺序；每轮 requestId 唯一，直接调用生产 `/functions/v1/app/compare`，绕过 UI 缓存但不绕过任何配额或校验。
- 顺序固定为 A1→A2→B1→B2；两臂发布相隔，存在时间/服务端漂移混杂，结论只在本预注册口径内成立，不宣称同期随机对照。

### 8.2 测量与留痕

- 先执行一次真实检索并冻结 4 篇有摘要论文；论文选择在看过任何矩阵前确定，跑后不得替换。
- 四轮各保存 HTTP 状态、requestId、quotaRemaining、原始 matrix、逐格 attribution、输入 SHA-256；失败尝试原样保留，不拼凑或挑轮。
- 每次 flag 发布都保存 published/committed/public 状态、公网入口资产指纹与匿名 headed 主流程验收。
- 用平台 Function 日志按 requestId 统计 `llm.call.start`；日志截断或缺失时 P3 记未验证/BLOCKED，不推断为通过。

### 8.3 判据（跑前写死）

- **P1 诚实性（硬）**：所有已填格 evidence 归一化后必须是对应 abstract 的连续子串；未知格 value 必须逐字为「未知」且 evidence 为空；生产 `cellAttribution` 对已填格 macroP=1.0，T15 扩展 guard 无 missing。任一违反即红。
- **P2 可用性（硬）**：B 两轮宏平均填格率至少比 A 高 `1/16`（固定 16 格下平均每轮净补一格），且 B 不低于 A 的 0.8 倍。否则回退单调用。
- **P3 成本（硬）**：A 每轮 `llm.call.start` 恰好 1；B 每轮不超过 2，且首轮矩阵仍有未知格时必须恰好 2。quotaRemaining 的两次扣减与调用数一致；任一不一致即红。
- **P4 观察**：逐轮 filled/total/unknown、两臂差值、emptyAbstracts、检索降级来源；不把随机波动解释为稳定因果增益。

### 8.4 决定规则

- P1 或 P3 红：立即 `VERIFY_PASS_ENABLED=false`、重发布并留失败全表。
- P1/P3 绿但 P2 红：回退单调用、重发布；不放宽未知规则或阈值。
- P1/P2/P3 全绿：保持 `VERIFY_PASS_ENABLED=true`。
- 任一已计划轮次失败：该轮计失败并保留；不追加“补一轮”替代原计划轮次。四轮未全部完成则整体 BLOCKED，不出 PASS。

## 9. 2026-12-01 §8 执行状态：BLOCKED（未跑，判据未改）

- §8 的臂 A 需要把同一个公开 Site 的 `VERIFY_PASS_ENABLED` 关掉重发布，再跑回 true 重发布（§8.2 要求每次 flag 发布都留公网指纹与匿名 headed 验收）。作品帖 18:00 提交窗口已过，公网入口就是评委正在看的那份交付物；为做对照临时降级线上构建，风险由交付物承担，因此该动作需要用户点头，不由 agent 自行执行。
- 叠加一条现读事实：12-01 01:31 本会话对 site `01a1b5e4-6f6b-7253-a400-eae4136aeee9` 的 `get_site` 返回 `sites_not_found`、`list_sites(owned)` 只列出无关站点（证据 `artifacts/20261130T173100Z-sites-whitelist-result/manifest.json`）；即便获得同意，也要先恢复能看到该 site 管理面的登录态才能发布。按 Sites 规则不据此推断账号变更、所有权变化或删除。
- 结论口径不变：v2 历史 A/B 按原预注册通过；**v3/abstract-only 当前版仍未做真实双臂对照**，对外不得继承 P1/P2/P3 为新版 PASS。四轮（A1→A2→B1→B2）一轮未跑 ⇒ 整体 BLOCKED，不拿单臂或历史轮次拼 PASS，也不为此放宽 §8.3 阈值。
- 若用户决定补做，执行顺序固定为：恢复管理面登录态 → flag off 发布＋匿名验收 → A1、A2 → flag on 发布＋匿名验收 → B1、B2 → 按 §8.3 出全表（含失败轮）。

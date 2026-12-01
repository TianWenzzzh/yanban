# 研伴 Phase 0 · 质量上限诊断设计（2026-11-23）

> 性质：**离线诊断**，不换运行时模型、不改 prompt、不发布、不碰云端。
> 上游：`docs/competition/optimization-plan-20261113.md`、`fillrate-ab-preregistration.md`、`g1-verify-ab-preregistration.md`。
> 判据在跑前写死，跑后不得改；如需改，另立版本并留痕。

## 1. 背景：三个已经量到的事实（本轮起点，非假设）

### 1.1 现役运行时的硬约束（2026-11-23 现读）

| 项 | 值 | 位置 |
|---|---|---|
| 模型 | `glm-5.2-fast-preview` | `functions/config.ts:5` |
| 端点 | `https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions` | `functions/providers/glm.ts:8` |
| 参数 | `temperature 0`、`max_tokens 1800`、`enable_thinking false` | `functions/providers/glm.ts:229-232` |
| 预算 | 单次调用 45s；每日 60 次比较；每次比较 ≤2 次模型调用 | `functions/shared/config/limits.ts:11,14,17`；`functions/handler.ts:186-209` |
| 成本 | 输入 ¥16 / 输出 ¥56 每百万 token（百炼阿里直供） | 百炼《模型调用价格》页，2026-11-23 核对 |

### 1.2 「填格率低 = 模型天花板」这个结论不成立（三条依据）

1. **n=1 且跨日**。`progress.md:713` 登记的「百炼 3/8 vs 智谱 6/8」相隔多日、且同时变了**供应商与模型**两个变量，模型服务端可能漂移（同一份预注册文档 `g1-verify-ab-preregistration.md:12` 已披露该混杂）。
2. **两类失败被混成一个数**。填格失败分「模型主动弃答（正确行为）」与「模型没抄对/形状不对（可修）」，现状代码把两者都塌缩成 `未知`：`functions/core/matrix.ts:64-74` 的 `validateCell` 对所有拒绝一律返回 `{ value: '未知', evidence: '' }`，**不记录原因**；`functions/providers/glm.ts:252-261` 只落 `prompt_chars`/`latency_ms`/`spill_chars`，**pre-validation 的原始模型输出不落盘**。
3. **列语义与输入侧封顶**。默认比较列为 `方法/数据/指标/局限`（`functions/core/project.ts:19-22`），其中「数据」「局限」在多数论文摘要中本就不写；canonical 经典论文对（ReAct/ReAcTable）填 2/8 属**诚实弃答**而非模型缺陷（`artifacts/cloud/20261123T100500Z-real-topic-react/findings.md:32`）。

### 1.3 冻结金标的离线读数（零模型调用，2026-11-23 复算）

数据源：`E:/智能体生产化知识库/10_第一梯队_现在就能学/11_评估与忠实度/samples/raw/records.jsonl`，36 条真实比较（2026-11-10/11 用智谱 `glm-4-flash` 打的），3 列 `design/finding/limitation` × 4 篇 = 432 格。

| 口径 | 读数 | 说明 |
|---|---|---|
| 全分母 | 82 / 432 = 19.0% | **失真**：分母含 288 个「论文无摘要、本就不该存在」的格 |
| 剔除无摘要论文（产品路径口径） | **56 / 144 = 38.9%** | 与云端读数同量级，是**可比口径** |
| 其中未知格 | 88 / 144 = 61.1% | **本轮要拆解的对象** |
| 填格但论文无摘要 | 26 格 | `abstract` 为空 ⇒ evidence 必落在 **title** 上（见 §1.4） |

**「每篇有摘要论文平均填格数」**（列数无关的锚，云端口径同法计算）：

| 读数 | 模型 | 论文数 | 填格数 | 格/篇 |
|---|---|---|---|---|
| 云端臂 A（`20261113T204125Z-fillrate`） | 百炼 `glm-5.2-fast-preview` | 2 | 4 | **2.00** |
| 云端 ReAct 轮（`20261123T100500Z`） | 百炼 `glm-5.2-fast-preview` | 2 | 2 | **1.00** |
| 离线金标 | 智谱 `glm-4-flash` | 48 | 56 | **1.17** |

⇒ 现役模型**并未被证明**比旧模型差；先前「换供应商掉质量」的归因不成立。

### 1.4 一处诚实性缺口（本轮诊断须能独立看到它）

2026-11-24 已修复：`validateMatrixPayload` 与导出层只把 `paper.abstract` 传给 `validateCell`，GLM prompt 明确标题不能作为证据，校验器版本升为 v3。标题仍作为不可信输入发送，但不再是证据来源；历史 v2/title+abstract 读数不能冒充当前契约。

> Phase 0 以修复后的 v3/abstract-only 为基线，**不得再改判定口径**。原始输出若只在 title 找到 evidence，必须归入摘要证据不连续，不能当作合法填格；该形状可单独统计。

## 2. 目标与非目标

### 2.1 目标

产出**一个可审计的构成表**：在产品路径口径下，未知格按失败原因分成 5 组——**格式损失 / 逐字保真损失 / 模型主动弃答 / 长度踩限 / 其余**，并给出每组占比。

以 §1.3 的冻结金标为参照，本次运行**预期**未知格量级为 88 格（产品路径口径 144 格中的 88 格）；**实际数量以本次运行为准**。若实际量级与 88 相差超过 20%，视为输入分布已变化的信号，须在结论中显式标注（不因此中止，但不得直接拿旧基线对比）。

由此**唯一地**决定 Phase 1 走哪条路（决策表见 §7）。

### 2.2 非目标（明确不做）

- 不改运行时模型（`GLM_MODEL` 保持不变）。
- 不改 compare prompt 的任何一个字。
- 不改任何判定规则、闸门、阈值、长度上限。
- 不发布、不改云端配置、不消耗公网配额。
- 不把诊断结论写进任何对外材料（`submission-post.md` / `rehearsal.md` / `qoder-evidence.md`）——除非另行决定。
- 不动旧仓 `code/yanban/`。

## 3. 自主决策（用户授权「你自主决策，保证质量就行」，2026-11-23）

| # | 决策点 | 决定 | 理由 |
|---|---|---|---|
| D-a | 可比性锚用什么 | 用**「每篇有摘要论文平均填格数」**（列数无关），不用宏平均填格率 | 宏平均受列数影响：离线 3 列 vs 云端 4 列不可直接比；格/篇两口径同法可算。回退线：flash 臂 **< 0.50 格/篇** ⇒ 判定输入分布不可比，**不出结论** |
| D-b | 产品同款过滤是否进口径 | **进**，但**过滤前/过滤后两个分母都落盘** | 过滤后才是线上真实分母（`functions/core/compare-input.ts:15-42`）；过滤前保留用于与 2026-11-11 的 0.19 对账，防止再次出现「分母失真被当成模型差距」 |
| D-c | 两臂各跑多少 | **两臂 × 36 条 × 2 遍 = 144 次比较**（plus 臂 ≈¥1.0，flash 免费） | ①**臂内重复**量出同输入的读数波动——这正是「3-4/8 被当成模型上限」的根因；②**臂间配对**（同一条记录内比较）比跨样本比较灵敏得多；③成本 ≈¥1，相对 ¥8.4/日 的日常信封可忽略 |

### 3.1 补充决策（实现细节层）

| # | 决定 | 理由 |
|---|---|---|
| D-d | 判定逻辑**只有一份**：新增 `functions/core/diagnose.ts` 为唯一来源，`validateCell` 改为委托 | 避免 dev 层复刻判定逻辑造成两处漂移（这是本仓已有纪律：单一来源） |
| D-e | `GlmDeps` 增加可选 `endpoint?` / `model?`，默认值 = 生产现值 | 沿用该文件既有依赖注入风格（`fetch?`/`readKey?`/`log?`），非新机制；默认路径**行为零变化** |
| D-f | 产物**只落** `paperId` / `columnKey` / `reason` / 长度 / raw 形状统计 | 不落论文正文、不落引句全文，符合「日志不落论文与密钥」纪律 |
| D-g | 不加 schema 臂 | 智谱实测**不支持** `json_schema`：加了与不加输出逐字相同（`glm-4-plus`/`glm-4-flash` 各一次探针，`completion_tokens` 完全一致）。但「格式损失占比」照样能判断该路值不值得做，故不需此臂 |
| D-h | 不跑浏览器 e2e | 本轮不触 UI；但仍全量跑一次 `npm run verify`，确认脏树上的既有绿未被破坏 |

## 4. 架构

### 4.1 文件清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `functions/core/diagnose.ts` | **新增** | `diagnoseCell` / `diagnoseMatrixPayload` / `CellRejectionReason`；判定逻辑唯一来源 |
| `functions/core/matrix.ts` | **改 1 处** | `validateCell` 改为 `return diagnoseCell(input, source).cell`；判定顺序与结果逐字不变 |
| `functions/providers/glm.ts` | **改 1 处** | `GlmDeps` 增可选 `endpoint?` / `model?`；默认 = 生产现值 |
| `dev/model-diagnosis.mjs` | **新增** | 离线诊断仪器 |
| `tests/diagnose.test.ts` | **新增** | 行为等价钉 + 原因码分类 + 负控 |

### 4.2 `GlmDeps` 扩展

```ts
export type GlmDeps = {
  fetch?: typeof fetch
  readKey?: () => string | undefined
  log?: (event: GlmEvent, requestId: string, details?: LogFields) => void
  /** Diagnostics only. Defaults to the production endpoint. */
  endpoint?: string
  /** Diagnostics only. Defaults to the production model. */
  model?: string
}
```

默认值取自 `GLM_ENDPOINT` / `GLM_MODEL`，**生产调用路径不传这两个字段 ⇒ 行为完全不变**。

### 4.3 `CellRejectionReason`（12 个）

判定顺序与 `matrix.ts:64-74` 现有一致，**只把原来被丢弃的信息补回来**：

| 层级 | reason | 触发条件（对应现判定位置） |
|---|---|---|
| 行级 | `paper_id_not_found` | `byId.get(paper.id)` 为 undefined（`matrix.ts:91`）——模型没输出该论文或 id 拼错 ⇒ 该篇全部列未知 |
| 列级 | `column_key_absent` | `item?.[column.key]` 为 undefined（`matrix.ts:94`）——模型没输出该列 key |
| 格级 | `bad_shape` | 该列 key 存在，但 `answer`/`evidence` 缺失或非字符串（`matrix.ts:66-67`） |
| 格级 | `abstained` | answer 为空或 `=== '未知'`（`matrix.ts:70`） |
| 格级 | `no_content_phrase` | answer 含 `未提供/没有提供/未提及/未说明/未给出/原文未/not provided/未报告`（`matrix.ts:52,70`） |
| 格级 | `answer_too_long` | `answer.length > 160`（`matrix.ts:71`） |
| 格级 | `evidence_too_long` | `evidence.length > 220`（`matrix.ts:71`） |
| 格级 | `evidence_empty` | `evidence` 为空（`matrix.ts:71`） |
| 格级 | `evidence_not_substring` | `!norm(source).includes(norm(evidence))`（`matrix.ts:72`） |
| 格级 | `number_not_in_span` | answer 的数字 token 不在所引 span（`matrix.ts:59`） |
| 格级 | `quantifier_not_in_span` | answer 含 `所有/全部/均/全面/首次/最/都` 而 span 无（`matrix.ts:60`） |
| 格级 | `latin_not_in_source` | answer 的拉丁 token 不在所诊断的 abstract source（`matrix.ts:61`） |

### 4.4 五组归类（诊断产出的主表）

| 组 | 成员 | 对应 Phase 1 路径 |
|---|---|---|
| **A 格式损失** | `paper_id_not_found`、`column_key_absent`、`bad_shape` | JSON Schema（id 锁 enum + required）——**不需要更强的模型** |
| **B 逐字保真损失** | `evidence_not_substring`、`number_not_in_span`、`quantifier_not_in_span`、`latin_not_in_source` | 换模型（逐字保真度） |
| **C 模型主动弃答** | `abstained`、`no_content_phrase` | **模型在正确行为**——不动模型，去改列设计与输入侧 |
| **D 长度踩限** | `answer_too_long`、`evidence_too_long` | 上调 `MAX_OUTPUT_TOKENS` + 长度约束 |
| **E 其余** | `evidence_empty` 等 | 逐例看 raw 形状 |

### 4.5 数据流

```
冻结金标 raw/records.jsonl（36 条，2026-11-10/11 用智谱 glm-4-flash 打的）
  │
  ├─ 合成 Paper（金标 papers 字段不全，按下表补齐；**不得凭空造内容**）
  │     key            = paperKey({doi, title})            ← 复用 functions/core/paper.ts:48
  │     authors        = []                                ← 金标未采集
  │     url            = doi ? `https://doi.org/${doi}`
  │                    : 记录级 source_url（若为 http(s)）
  │                    : `https://example.invalid/p/${id}`  ← 保留域，保证不可解析且非假链接
  │     status         = 'unread'、exclusionReason = ''
  │     retracted      = undefined                           ← 源未报告 =「未验证」，不等于「干净」(paper.ts:38)
  ├─ filterCompareCandidates()                    ← 产品同款过滤（compare-input.ts:15-42）
  │     └─ 记录：过滤前分母、过滤后分母、dropped 明细
  ├─ buildComparePrompt()                          ← 生产同款 prompt，一个字不改
  ├─ callModel(endpoint=智谱, model=臂)             ← 仅 endpoint/model 变
  │     └─ 记录 finish_reason / usage / prompt_chars（截断体检）
  ├─ diagnoseMatrixPayload()
  │     └─ 每格 { paperId, columnKey, reason, answerLen, evidenceLen }
  │        + 额外统计：title-only evidence 被 v3 拒绝的格数（诊断信号，不是合法填格）
  └─ artifacts/<stamp>-model-diagnosis/
        ├─ manifest.json        口径、分母、两臂配置、成本读数
        ├─ cells/<arm>-<pass>.jsonl   逐格记录（脱敏）
        └─ summary.md           五组占比表 + 臂间配对差 + 臂内重复一致性
```

## 5. 两臂配置

| 臂 | 模型 | 端点 | 计费 | 理由 |
|---|---|---|---|---|
| **基线臂** | `glm-4-flash` | `https://open.bigmodel.cn/api/paas/v4/chat/completions` | 免费 | 与 2026-11-11 那次 6/8 同源，是历史可比基线 |
| **强臂** | `glm-4-plus` | 同上 | ¥5 / M tokens（输入输出合并计费） | 智谱内更强的一档；¥5/M ≈ 百炼 `qwen3.8-max` ¥12/¥36 的同量级 |

两臂**只变模型这一个变量**：同一批论文、同一列集、同一 prompt、同一 `max_tokens`（1800，与生产同）、同一 `temperature 0`。

> 已实测（2026-11-23）：`glm-4-flash` 与 `glm-4-plus` 均 200、`finish_reason=stop`、无 reasoning token；两者**均不支持** `json_schema`（参数被忽略，输出逐字相同）。

### 5.1 臂内一致性判定（两遍读数的可比性）

同一臂、同一批 36 条跑两遍。定义：

- **一致**：逐记录的 `filled` 差 ≤ 1 格，且五组 reason 占比的逐组差 ≤ 3 个百分点。
- **波动**：任一条记录 `filled` 差 ≥ 2 格，或任一组占比差 > 3 个百分点。

臂内波动是**读数噪声的直接度量**：若某臂被判为「波动」，则该臂的绝对占比只能当区间读（结论中按两遍的并集/交集给出范围），**不得取单遍值当结论**。这正是「3-4/8 被当成模型上限」的根因所在，本轮必须把噪声量出来。

若 flash 臂判为「波动」而 plus 臂「一致」：结论中必须写明「基线臂读数不稳定，臂间比较的可信度下降」；若两臂都「波动」：J4 不成立，**不出主结论**，只出噪声读数与逐格明细。

## 6. 判据（跑前写死，跑后不得改）

| # | 判据 | 类型 | 判定 |
|---|---|---|---|
| **J1** | 同一输入下 `validateCell(x, s)` 与 `diagnoseCell(x, s).cell` **逐字相等**；`npm run verify` 全绿 | 硬 | 不等 ⇒ 停，先修等价性 |
| **J2** | flash 臂（产品路径口径）的**每篇平均填格数 ≥ 0.50** | 硬 | < 0.50 ⇒ 判定输入分布不可比（云端同产品路径实测 2.00 格/篇，差 4 倍即不可比）⇒ **不出结论**，先修 harness |
| **J3** | 单臂 ≤36 条 × 2 遍；plus 臂总 token ≤400K、费用 ≤¥2 | 硬 | 超即中止该臂（flash 臂可独立完成结论） |
| **J4** | 产出 §4.4 五组占比 + 臂间配对差 + 臂内两遍一致性 | 硬 | 缺任一项 ⇒ 不出结论 |
| **J5** | 每格填格必须满足 `evidence ⊂ abstract` 的 v3 硬门 | 硬（继承） | 任何放松 ⇒ 立即中止 |
| **J6** | 负控：`diagnoseCell` 某分支被改坏 ⇒ J1 的等价断言必须红 | 硬（负控） | 不红 ⇒ J1 是装饰，等价性未证 |

## 7. 诊断结果 → Phase 1 决策表（跑后按此表执行，不临场发挥）

| 若 §4.4 显示 | Phase 1 做什么 | 预计改动落点 |
|---|---|---|
| **A 格式损失 ≥ 30%** 的未知格 | **先上严格 JSON Schema**（百炼 `qwen4-max` 支持 JSON Schema strict；`glm-5.2/5.3` 官方支持清单里没有） | `functions/providers/glm.ts` 加 `response_format` + 动态 schema 生成 |
| **B 逐字保真损失 ≥ 30%** | **换模型**（百炼 `qwen4-max` ¥10/¥30，同端点同 key，比现役 ¥16/¥56 更便宜） | `functions/config.ts:5` 一行 |
| **C 弃答 ≥ 30%** | **不动模型**（模型在正确弃答）→ 改比较列设计 + 检索输入侧 | 列默认值 / 检索排序 |
| **D 长度踩限 ≥ 15%** | 上调 `MAX_OUTPUT_TOKENS`（1800 → 4000）+ 提示词长度约束 | `functions/shared/config/limits.ts:11` |
| **E 其余 ≥ 30%** | 查 raw 形状（围栏 / 截断 / 多余文本）⇒ 改解析层 | `functions/providers/glm.ts:168-189` |
| **A、B 均 < 15%** | **不动模型**——主要瓶颈在输入侧与列语义 | 检索排序 / 列设计 |

> 无论结果如何，**Phase 1 单独走发布授权闸**（改动 `functions/` ⇒ 重跑 verify ⇒ 重新发布 ⇒ 重做未登录云端验收）。本轮不预授权。

## 8. 产物格式（脱敏）

`cells/<arm>-<pass>.jsonl` 每行：

```json
{"paperId":"<doi或url>","columnKey":"design","reason":"evidence_not_substring",
 "answerLen":42,"evidenceLen":118,"evidenceInAbstract":false,"evidenceInTitle":true}
```

**不含**：论文标题、摘要正文、evidence 全文、answer 全文、任何 key/凭据。

`summary.md` 含：口径声明、过滤前后分母、五组占比表、臂间配对差（同记录内 filled 差）、臂内两遍一致性（filled 差 / reason 分布差）、成本读数、以及**明确区分「实测」与「推断」**的段落。

## 9. 测试策略

| 层 | 内容 | 门 |
|---|---|---|
| 单元 | 12 个 reason 码各一条（含边界：恰好 160/220 字符、span 含数字、`未提供` 命中） | vitest |
| **等价性** | 对 `tests/matrix.test.ts` 的全部夹具，断言 `validateCell(x,s) === diagnoseCell(x,s).cell` | vitest |
| **负控** | 人为破坏 `diagnoseCell` 一个分支 ⇒ 等价性断言必须红 | vitest（变异臂，字节级还原） |
| 仪器自测 | `--selftest`：固定夹具、零模型调用、跑通整条归因链，输出可复算 | `node dev/model-diagnosis.mjs --selftest` |
| 全量 | `npm run verify`（test → typecheck → build → checkDist → 浏览器 e2e） | rc=0 |

## 10. 风险与降级

| 风险 | 处置 |
|---|---|
| **工作区 69 文件未提交**（P19→P23 之后的成果未 commit） | 本设计以新增文件为主，唯一改动是 `matrix.ts` 委托 + `glm.ts` 加可选字段。verify 若红，**必须区分「本轮改动导致」与「既有脏树导致」**，分别记录，不混为一谈；**不得借机放宽既有门** |
| 智谱限流 / plus 臂不可用 | 降到只跑 flash 臂（§7 决策表仍可用，缺「臂间配对」一项，须在结论中显式标注该缺口） |
| 本地 key 失效（实测：智谱 200，百炼 401） | 诊断仍可跑（只用智谱）；百炼侧对比本轮**不在范围内** |
| 脏树里已有他人未完成工作 | 只新增文件 + 只改两处已列明位置；不重构、不顺手清理、不动无关文件 |

## 11. 已知限制（写明，不粉饰）

1. 离线臂用的是**智谱**模型，不能回答「百炼 qwen4-max 换过去能提多少」——那需要 Phase 1 的云端 A/B。本轮只回答「现役模型的能力损失构成」。
2. 金标论文来自 2026-11-10/11 的检索，与今天的检索结果不同分布；J2 就是为拦住这种不可比而设。
3. 离线臂用 3 列（`design/finding/limitation`），云端用 4 列（`方法/数据/指标/局限`）。这是选择「格/篇」而非「宏填格率」作为锚的原因。
4. `glm-4-flash` / `glm-4-plus` 均不支持 `json_schema` ⇒ 「上 Schema 后 A 组损失能消掉多少」无法离线直接测量，只能由 A 组占比**间接推断**。
5. 诊断结论**不构成**任何对外材料中的数字；引用前须先决定是否公开其口径。

## 9. 2026-11-24 执行 addendum（真实跑批前写入）

### 9.1 基线改为 v3/abstract-only

- 用户已授权在冻结窗口修复并重发；§1.4 的 title-only 缺口已在 Phase 0 前修复。当前基线是 `MATRIX_VALIDATOR_VERSION=3`，生产矩阵、导出、prompt 与归因都以 abstract 为证据来源。
- §1.3 的 82/432、56/144、88/144 保留为 **v2 历史金标读数**。旧 `records.jsonl` 只保存 validate 后矩阵，原始 payload、缺失 id/column、bad_shape 等拒绝形状已丢失，不能从旧矩阵反推 12 类 reason。
- 历史金标只能用新审计重算 v3 口径；真实 reason 必须重跑并捕获最小 raw shape。不得把历史 unknown 数当作当前 v3 的预期验收值。
- Phase 0 不再改运行时模型、prompt 或判定规则；`GlmDeps` 的诊断注入不传时必须与生产逐字等价。

### 9.2 预算与轮次

- 144 次比较同时受 **每日 ≤60 次比较** 与 **每轮 ≤8 次比较** 约束，因此至少跨 3 个 UTC 日；每轮在 8 次或当日剩余额度耗尽时先停，不能用臂/pass 重置日预算。
- 每次比较仍受生产路径 **≤2 次模型调用** 约束；若实现首调 transient retry，attempt 必须逐次 claim/release，不得产生隐藏第三调用。
- 真实跑批须落跨轮预算账本（UTC 日期、已用/剩余、requestId、模型），中断后续跑先读账本；失败调用是否计入预算按实际 claim/调用留痕，不凭尝试次数猜。
- 当前真实模型评估已有 `UPSTREAM_AUTH_REJECTED` 阻塞记录；在有效凭据恢复前只做零模型 selftest/离线审计，真实轮标 BLOCKED。

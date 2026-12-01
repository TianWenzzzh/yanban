# 交接提示词 · 研伴 Phase 0 质量上限诊断（2026-11-24 冷启动版）

用法：把下面「====== 提示词正文 ======」整段粘进新对话。不要粘本说明行。

====== 提示词正文 ======

你在 `D:/AIC智能体互联/code/yanban-studyhack`（分支 `fix/studyhack-progress-continuity`）继续「研伴 StudyHack」的质量上限优化。上一轮已完成调研与设计，**不要重新调研模型选型**。

## 0. 先读这五份（顺序即优先级）

1. `docs/superpowers/specs/2026-11-23-model-diagnosis-design.md` — 本轮规格，**判据 J1–J6 与 Phase 1 决策表已跑前写死**
2. `AGENTS.md` 与 `.qoder/rules/product.md`、`.qoder/rules/delivery.md` — 项目硬约束
3. `docs/competition/handoff-prompt-v5-autonomous.md` §3 — 停止条件（含「冻结后写入须问我」）
4. `docs/competition/fillrate-ab-preregistration.md` + `g1-verify-ab-preregistration.md` — 既有预注册判据的写法与纪律
5. `.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md` 尾部 — 最近进度

**口径规则：所有数字一律从上述文件或下面的命令现读，不要在对话里凭记忆复述。** 上一轮已经因为凭记忆引用产生过一次分母失真（19.0% vs 38.9%）。

## 1. 决策 0：冻结冲突，必须先问我再动手

今天是 **2026-11-24 = 你文档里定的冻结日**。我已核实冻结**尚未执行**：

- `functions/config.ts:1` 仍是 `APP_VERSION = '0.1.0'`（D6 要求冻结时 bump `v0.2.0-roadshow`）
- `git tag -l` 为空
- 无冻结指纹产物（最新产物是 `artifacts/cloud/20261123T142757Z-republish/`）

而 Phase 0 要**新增文件 + 修改 `functions/core/matrix.ts`**，这与 `.qoder/rules` 及 autonomous 提示词 §3 的「冻结后零写入」直接冲突。

**所以你的第一个动作是向我提出这个二选一，并等我的答复，不要自己选：**

- **选项 A｜先做 Phase 0，今天晚些再冻结**：本轮改动全部落地并跑绿后，再执行 D6（bump 版本 + 打 dist 指纹 + 冻结）。代价：冻结推迟，且冻结版会包含未经云端验收的新代码路径（诊断埋点默认关闭，运行时行为不变，但仍是新代码）。
- **选项 B｜先冻结，Phase 0 排到赛后**：现在执行 D6 冻结，Phase 0 的仪器与诊断挪到 12 月（初筛响应期或赛后）。代价：路演材料里「填格率随课题波动」这个已知弱点保持原样，且你在 `rehearsal.md:105` 准备的答辩话术继续是唯一解释。

我倾向 **B**：Phase 0 的收益是给 Phase 1（换模型/上 Schema）提供决策依据，而 Phase 1 需要发布——在冻结日发布新运行时配置的风险高于收益。但这是你的项目，你定。

## 2. 上一轮已经实测完的事实（不要重复劳动）

**现场状态（我已验证，2026-11-24）**

- 规格已提交：`7ff27d1`，仅 1 个新文件，**工作区 197 项未提交改动未被扫入提交**
- 实施计划文件**不存在**（上一轮 Write 因工具 JSON 解析失败中断）——需要你自己按规格重写，或直接按下面 §4 的任务序列开工
- `functions/core/diagnose.ts`、`dev/model-diagnosis.mjs`、`tests/diagnose.test.ts` **均不存在**
- 零实现代码已写、零模型诊断跑批已跑

**凭证与端点（实测）**

- 本机 shell 里有 `GLM_API_KEY`，它是**智谱**的 key：对 `dashscope.aliyuncs.com` 返回 **401 Incorrect API key**；对 `open.bigmodel.cn/api/paas/v4/chat/completions` 返回 **200**
- ⇒ **百炼候选模型（`qwen4-max` 等）本机跑不了**，百炼侧对比必须走已发布站点的云端 Secret
- 智谱 `glm-4-flash` / `glm-4-plus` / `glm-4-air` 均 200、`finish_reason=stop`、无 reasoning token
- 智谱 `glm-4.6` / `glm-5` 在 `max_tokens=64` 下实测 **`finish_reason=length`、`reasoning_tokens=62`、正文只剩 2 字符**（思考吃光预算）
- 智谱**不支持** `response_format.json_schema`：加与不加，输出逐字节相同
- 智谱官方价：GLM-4-Plus ¥5/M tokens（输入输出合并计费）、GLM-4-Air ¥0.5/M、GLM-4-Flash 免费

**关键读数（已在规格 §1.3 落盘，此处只给取数方式）**

冻结金标 36 条真实比较在 `E:/智能体生产化知识库/10_第一梯队_现在就能学/11_评估与忠实度/samples/raw/records.jsonl`，每条 4 篇 × 3 列（`design`/`finding`/`limitation`）。用零模型调用的离线复算可得三个口径，**必须分清**：

- 全分母 82/432 = 19.0% ——**失真**，分母含 288 个「论文无摘要、本就不该存在」的格
- 产品路径口径（剔除无摘要论文）56/144 = **38.9%** ——与云端可比
- 每篇有摘要论文平均填格数 **1.17** ——列数无关的锚（云端同法实测 2.00 与 1.00）

**由此推翻的旧结论（别再用）**：`progress.md:713` 登记的「百炼 3/8 vs 智谱 6/8 ⇒ 换供应商掉质量」**不成立**——它同时变了供应商与模型两个变量、跨日、且未做输入分布对齐。现役 `glm-5.2-fast-preview` 并未被证明比旧模型差。

## 3. 硬约束（违反即停）

- **不改运行时模型**：`functions/config.ts:5` 保持 `glm-5.2-fast-preview`
- **不改 compare prompt 任何一个字**：`functions/providers/glm.ts` 的 `compareSystemRules()` / `buildComparePrompt()` / `buildVerifyPrompt()` 一字不动
- **不改任何判定规则、阈值、长度上限**：`answer ≤160`、`evidence ≤220`、`NO_CONTENT`、`QUANTIFIERS`、`MAX_OUTPUT_TOKENS=1800`、`DAILY_COMPARE_LIMIT=60`、`GLM_TIMEOUT_MS=45000` 全部保持现值
- **生产行为零变化**：`GlmDeps` 新字段不传时必须等价于今天
- **不发布、不碰云端、不动配额、不改任何对外材料**
- **产物脱敏**：只落 `paperId`/`columnKey`/`reason`/长度/布尔；不落标题、摘要正文、evidence 全文、answer 全文、任何 key 或凭据
- **判定逻辑只允许一份实现**：判定住在 `functions/core/diagnose.ts`，`matrix.ts` 委托它；**禁止**在 dev 层复刻一份校验逻辑
- **197 项未提交改动是别人的在建工作**：只新增文件、只改规格 §4.1 列明的两处；不重构、不顺手清理、不动无关文件
- **verify 若红，必须区分「本轮改动导致」与「既有脏树导致」**，分别记录；**不得借机放宽任何既有门**（这是既有纪律）
- **判据 J1–J6 跑前写死，跑后不得改**；要改就另立版本并留痕

## 4. 任务序列（每个任务都要先红后绿 + 负控 + 提交）

**Task 1 — `functions/core/diagnose.ts`（判定单一来源 + 12 个原因码）**

导出：`UNKNOWN`（从 `matrix.ts` 搬来）、`DiagnosedCell`、`CellRejectionReason`（10 个格级）、`MatrixRejectionReason`（加 `paper_id_not_found`、`column_key_absent`）、`diagnoseCell`、`diagnoseMatrixPayload`。

`diagnoseCell(input, source)` 必须**逐条保持** `matrix.ts:64-74` 的判定顺序与短路次序，只把被丢弃的信息补回来：`!input||非对象` → `bad_shape`；`answer/evidence` 非字符串 → `bad_shape`；`!answer||answer===UNKNOWN` → `abstained`；命中 `NO_CONTENT` → `no_content_phrase`；`answer.length>160` → `answer_too_long`；`evidence.length>220` → `evidence_too_long`；`!evidence` → `evidence_empty`；`!norm(source).includes(norm(evidence))` → `evidence_not_substring`；数字/量词/拉丁词三查分别 → `number_not_in_span` / `quantifier_not_in_span` / `latin_not_in_source`。

量词那条**必须沿用原实现的 `evidence.includes(q)`（未 norm 的 trim 值）**，不要顺手改成 `norm(evidence)`——那是行为变更。

**依赖方向：`diagnose.ts` 不得 import `matrix.ts`**（否则成环）。`diagnose.ts` 只用结构化最小类型（`Array<{id,title,abstract}>`、`Array<{key,label}>`），`matrix.ts` 的 `Paper[]`/`ComparisonColumn[]` 天然可赋值给它。

**Task 2 — `matrix.ts` 委托 + 等价性测试 + 负控**

`validateCell` 改为 `return diagnoseCell(input, source).cell`；`validateMatrixPayload` 改为 `return diagnoseMatrixPayload(raw, papers, columns).matrix`；`export { UNKNOWN } from './diagnose.ts'` 保持所有既有引用者不动（`glm.ts`、`draft-resume.ts`、测试等）。删掉 `matrix.ts` 里已被搬走的 `unsupported()` 与 `NO_CONTENT`/`norm`，以及随之变成未使用的 `attribution.ts` 导入——**只删自己产生的孤儿，不删别人的**。

`tests/diagnose.test.ts` 必须包含：12 个原因码各一条断言；**等价性测试**——对 `tests/matrix.test.ts` 里出现过的全部夹具（含 `it.each` 那 6 条与「单字符改动」那条）断言 `validateCell(x,s)` 与 `diagnoseCell(x,s).cell` 逐字相等；**负控臂**——人为把 `diagnoseCell` 某分支改坏（如把 `!evidence` 挪到 `answer.length` 之前、或把 `norm(evidence)` 改成 `evidence`），证明等价性或原因码断言会变红，然后**字节级还原并复核 sha256**。

**Task 3 — `glm.ts` 端点/模型可注入 + 暴露原始输出**

`GlmDeps` 增可选 `endpoint?`、`model?`；`callModel` 内 `fetchImpl(deps.endpoint ?? GLM_ENDPOINT)` 与 `model: deps.model ?? GLM_MODEL`；结构化日志里的 `model` 字段改成**实际生效值**（不要继续打常量，否则注入臂的日志会撒谎）。`callModel` 内部返回值扩展为携带 `finish_reason` 与 `usage`（`compareWithGlm`/`verifyWithGlm` 的对外签名与返回不变），并新增一个诊断专用出口返回 pre-validation 的原始 items。

测试钉三件事：不传新字段时请求体与今天逐字相同；传 `endpoint`/`model` 时确实生效；`finish_reason='length'` 时能被诊断出口看到（这是防「思考吃预算伪装成空输出」的那颗钉子）。

**Task 4 — `dev/model-diagnosis.mjs` 仪器**

读金标 → 合成 Paper（`key` 复用 `functions/core/paper.ts:48` 的 `paperKey({doi,title})`；`authors=[]`；`url` 依次取 `https://doi.org/{doi}` → 记录级 http(s) `source_url` → `https://example.invalid/p/{id}`；`status='unread'`、`exclusionReason=''`、`retracted=undefined` 表示「源未报告 = 未验证，不等于干净」）→ 走**产品同款** `filterCompareCandidates()`（`compare-input.ts:15-42`）→ `buildComparePrompt()` → `callModel(endpoint=智谱, model=臂)` → `diagnoseMatrixPayload()` → 落 `artifacts/<stamp>-model-diagnosis/`（`manifest.json` + `cells/<arm>-<pass>.jsonl` + `summary.md`）。

两臂 `glm-4-flash` / `glm-4-plus`，各跑 **36 条 × 2 遍**，`temperature 0`、`max_tokens 1800`（与生产同）。同时落**过滤前/过滤后两个分母**。成本按官方单价现算并写进 `manifest.json`（plus ¥5/M、flash 免费）。限流按退避重试，超 J3 预算即中止该臂。

**必须带 `--selftest`**：固定夹具 + 注入 `deps.fetch` 返回罐头响应，**零模型调用**，把整条归因链跑通并输出可复算的分组计数。负控：夹具里塞一条「引句改述」和一条「id 拼错」，仪器必须分别报出 `evidence_not_substring` 与 `paper_id_not_found`——**首跑就红才对**，不红说明仪器是装饰。

**Task 5 — 真实跑批 + 结论**

跑 `node dev/model-diagnosis.mjs run`，按规格 §6 的 J1–J6 逐条给判定，按 §4.4 给五组占比表，按 §5.1 给臂内一致性判定，按 §7 决策表给出 Phase 1 建议。**臂间比较必须用同记录配对差，不要用跨样本均值相减。**

## 5. 程序化闸门（完成判据，不是努力方向）

逐条跑并贴出真实输出；**任何一条不达预期就不说「完成」**：

- `npm run test` → 期望 exit 0，且 vitest 用例数**只增不减**（我不给你数字——请现读实际条数并写进报告，与开工前先跑一次记录的条数对比）
- `npm run typecheck` → 期望 exit 0
- `npm run verify` → 期望 exit 0（含 build、checkDist、真实 dist 上的浏览器 e2e）
- `node dev/model-diagnosis.mjs --selftest` → 期望 exit 0，且**两条植入负控各自被正确归因**（打印在 stdout）
- `git show --stat HEAD` → 期望本次提交只含计划内文件，**不含那 197 项中的任何一项**
- `node dev/attribution-report.mjs` → 既有仪器，跑一次确认没被本轮改坏；期望末行 `REPORT_RC=0`
- 全仓搜索确认没有第二份校验实现：`functions/core/diagnose.ts` 之外不应再出现 `evidence_not_substring` 之类的判定分支

## 6. Phase 1 的口径（别越界）

Phase 0 的结论只是**决策输入**。换模型（`qwen4-max` ¥10/¥30，比现役 ¥16/¥56 便宜）或上 JSON Schema 都属 Phase 1，**要单独走发布授权**，并且要重新做未登录云端验收。

百炼侧的能力事实**出处在这里，需要时重新打开核对，不要凭我这段话展开**：《结构化输出》页 <https://help.aliyun.com/zh/model-studio/qwen-structured-output> 的「JSON Schema」小节列出的支持范围是 Qwen 系（`qwen4-max`、Qwen3.8/3.7-Max、Qwen3.7-Plus、Qwen3.8/3.7-Flash）与 DeepSeek（`deepseek-v4-pro`、`deepseek-v4.1-flash`、`deepseek-v4.1-flash-1017`）；同页 GLM 小节只列了 `glm-5.1` 与非思考模式下的 `glm-5`——`glm-5.2`/`glm-5.2-fast-preview`/`glm-5.3` 均**不在清单内**。价格与思考模式列在《模型调用价格》页 <https://help.aliyun.com/zh/model-studio/model-pricing> 的华北2（北京）分节。**未列入清单不等于 API 必然拒绝**，属官方未承诺，须在 Phase 1 用一次冒烟调用确认。

## 7. 停止条件（只有这些停下问我）

1. §1 的冻结二选一
2. 任何发布 / 云资源 / Secret / 公开访问 / 配额消耗动作
3. 需要修改 J1–J6 任一条判据
4. 发现与产品边界冲突的设计（`.qoder/rules/product.md`）
5. 需要动那 197 项未提交改动里的任何文件（除规格列明的 `matrix.ts`、`glm.ts` 两处）
6. `npm run verify` 红且归因为本轮改动、且修法需要放宽既有门

## 8. 报告要求

每批完成给我**一行摘要**。最终报告必须：区分实测/推断/未验证；贴出每条闸门的命令与退出码；写明「本轮没有发布、没有消耗公网配额、没有改动那 197 项」；并明确列出诊断没回答的问题（至少包含：百炼侧真实收益未测、金标检索分布与今天不同、Schema 收益只能由 A 组占比间接推断）。

现在开始：用户已选择“开窗修并重发”，按本文末尾 2026-11-24 addendum 执行；§1 二选一保留为历史背景，不再重复询问。

## 9. 2026-11-24 当前执行 addendum

- 用户已选择“开窗修并重发（推荐）”：允许透明页与必要的同批代码修复、重发及公网验收；Phase 0 只做离线诊断，不改运行时模型、prompt 或判定规则。
- abstract-only 诚实性修复已先于 Phase 0 落地。当前 `matrix.ts` 只把 `paper.abstract` 传给 validator，`MATRIX_VALIDATOR_VERSION=3`；旧 title+abstract 金标与 G1 A/B 都是历史口径。
- 旧 `records.jsonl` 不含 raw payload，不能反推 12 类 reason；新诊断必须保存脱敏最小 raw shape。
- 144 次比较受每日 ≤60 与每轮 ≤8 双重约束，至少跨 3 个 UTC 日；先实现跨轮预算账本，再跑真实模型。当前凭据阻塞未解除时只跑 selftest，真实结果标 BLOCKED。
- 摘要-only 负控证据：`artifacts/20261123T235503Z-v5-b6/negative-control.json`。

# ACS 文案对齐补丁 · 2026 AIC「智能体互联」算法主题赛

> 目标：让评委在**梧桐平台注册后台 / 叮当**里看到的文字（ACS 的 `name` / `description` / `skills[].name` / `skills[].description` / `tags` / `examples`），与**自建工作台文案、技术报告、PPT、视频**四处口径一致，且全部可被实现佐证。
> 官方依据：《附件1》二（一）原创性与真实性、二（四）完整性与规范性。
> 生成日期：2026-09-18｜生成方：交付总监（工程师因平台频率限制未完成本件，由主理人补齐）

---

## 〇、一个必须先修的真问题：ACS 承诺 > 实现

**这是本次对齐中唯一的 P0 级问题。**

`code/yanban-registry/acs-yanban-literature.json`（已提交平台审核的那份）的 skill `yanban.literature.search` 描述为：

> "根据研究主题、关键词、**时间范围、学科领域与语种检索学术文献（含中文与英文数据库）**，输出结构化文献清单……**支持限定综述类/方法类文献、高被引优先等过滤条件**"

但 `code/yanban/literature_partner.py` 的实际实现只有两条能力路径：

| ACS 承诺 | 实际实现（literature_partner.py） | 结论 |
|---|---|---|
| 中英文学术文献检索 | 仅 `https://export.arxiv.org/api/query`（**英文预印本**） | ❌ 过度承诺 |
| 时间范围过滤 | 无该参数 | ❌ 过度承诺 |
| 学科领域/文献类型/高被引优先 | 无该参数 | ❌ 过度承诺 |
| 数量上限（默认 20 篇） | `_arxiv_search(topic, limit)` 有 limit | ✅ 一致 |
| 综述框架生成 | `_glm_review()` 走 GLM | ✅ 一致 |
| 缺主题返回 awaiting-input | `needs_input()` | ✅ 一致 |

**风险**：评委或平台试用者只要实测一句"帮我检索中文核心期刊文献"，智能体就会返回 arXiv 英文结果或诚实拒答——这与 ACS 承诺直接冲突，触及官方"成果相关数据、案例等内容真实可靠"条款，且比 UI 好不好看严重得多。

**修复方向（二选一，推荐 A）**：
- **方案 A（推荐，立即可做）**：把 ACS 描述收窄到与实现一致，明确写出"检索源为 arXiv 英文预印本库"。
- 方案 B：补实现（接中文学术源）。工作量大、有外部依赖，27 天内不现实。

方案 A 的补丁见下文 §三.5。

---

## 一、统一术语表（四处材料必须一致）

> 改名会同时影响：报名系统、技术方案封面、PPT 封面、视频片头、网盘目录名、ACS `name`/`provider.organization`。**改一次要改六处**，请尽早锁定作品名。

| 维度 | 统一写法 | 禁用/注意 |
|---|---|---|
| **作品名** | `研伴`（待用户定稿，候选见 01 清单 §三） | 现有材料混用「研伴」「研伴 Mesh」——**必须统一为一个**。推荐只留「研伴」，"Mesh" 仅作内部代号不对外 |
| 系统全称 | `研伴科研协作多智能体系统` | 勿写「研伴平台」（与梧桐平台混淆，QA C-08） |
| 自研网关 | `万桥`（中文）/ `WanBridge`（英文）/ 代码目录 `mcp-aip-gateway` | 三者可并存，但**首次出现须写全**：「自研 MCP↔AIP 适配网关万桥（WanBridge）」 |
| 国标协议 | `AIP`（首次写全：`智能体互联协议 AIP（GB/Z 185）`） | 勿写「AIP 国标平台」（平台是梧桐，协议是 AIP） |
| 平台 | `梧桐智能体互联平台`（`wt.ioa.pub`） | 自建工作台一律写 `研伴工作台（自研，本地）` |
| 验证平台角色 | `必要验证场景` | 勿写「唯一验证场」（QA C-08，绝对化） |
| 上游开源仓 | `AIP-PUB/ACPs-community v2.2.0` | 必须显式标注「基于其二次开发」 |
| 5 个 Partner | `文献检索` / `实验设计` / `数据分析` / `论文写作` / `模拟审稿` | ACS 里服务名可带「服务」后缀，但**指代时统一用五字/四字短名** |
| 协议面 | `AIP 面（/rpc）` / `A2A 面（/）` | 勿写「双平台」 |
| Leader | `研伴 Leader`（端口 8041） | 勿写「主控平台」 |

---

## 二、修改的落地路径（重要：不要手改 JSON）

`code/yanban/gen_acs.py` 是 4 份 ACS 的**唯一事实源**（`AGENTS` 列表 → `build_acs()` → 写文件 → 官方 schema 校验）。**手改 JSON 会在下次运行 `gen_acs.py` 时被覆盖。**

正确顺序：
1. 改 `gen_acs.py` 中 `AGENTS` 的 `desc` / `skills[].description` / `tags` / `examples`；
2. 改 `yanban-registry/acs-yanban-literature.json`（该文件不在 `gen_acs.py` 管辖内，可直接改）；
3. 运行 `python gen_acs.py` 重新生成并过 schema 校验；
4. `acps-cli agent sync` 提交更新（需令牌有效）。

---

## 三、逐文件补丁

> 约定：`aic` 字段**一律不动**（等平台分配后由 `platform_link.sh` 读回并统一替换，见 §四）。
> 所有新增文案已做红线自查：无校名/LOGO/导师名、无「已接入梧桐」、无绝对化表述。

### 1. `code/yanban/acs/acs-analysis.json`（同步改 `gen_acs.py` AGENTS[1]）

| 字段 | 现值 | 建议值 | 理由 |
|---|---|---|---|
| `description` | "研伴科研协作团队的**数据分析 Partner**：对用户提供的 CSV 数据用 Python 标准库执行真实统计计算…" | **保留原文** | 已与 `partner_analysis.py` 实现**逐项吻合**（`_pearson`/`mean`/`stdev`/`median`/`needs_input` 全部核实一致），无需改 |
| `skills[0].description` | 同上 | **保留原文** | 同上 |
| `provider.organization` | `研伴科研协作团队` | `研伴科研协作团队` | 保留；**不得填真实学校/实验室名** |
| `provider.license` | `""` | `MIT`（与源码包 LICENSE 一致后填） | 空值显得不完整；待源码包确定许可证后统一填 |
| `provider.url` | `""` | 开源仓库地址（M4 发布后填） | 同上 |

### 2. `code/yanban/acs/acs-experiment.json`（同步改 `gen_acs.py` AGENTS[0]）

| 字段 | 现值 | 建议值 | 理由 |
|---|---|---|---|
| `description` / `skills[0].description` | 生成结构化实验方案（H1/H0、变量设计表、对照组…） | **保留原文** | 能力描述属规划性产出（LLM 生成），无"中英文/多数据库"类过度承诺 |
| `provider.license` / `provider.url` | 空 | 同 §三.1 | 同上 |

### 3. `code/yanban/acs/acs-review.json`（同步改 `gen_acs.py` AGENTS[3]）

| 字段 | 现值 | 建议值 | 理由 |
|---|---|---|---|
| `skills[0].description` | "输出 R1 方法/R2 写作/R3 贡献三份意见（主要问题 2 条+次要 1 条+评分 x/10）与 Meta 结论" | **保留原文** | 与 `partner_review.py`（三审稿人+Meta）一致 |
| `name`（skill） | `模拟评审服务` | **保留** | 与「模拟审稿」短名不冲突 |
| `provider.license` / `provider.url` | 空 | 同 §三.1 | 同上 |

### 4. `code/yanban/acs/acs-writing.json`（同步改 `gen_acs.py` AGENTS[2]）

| 字段 | 现值 | 建议值 | 理由 |
|---|---|---|---|
| `skills[0].description` | "输入写作要点（≥15 字），输出学术语体段落（≤500 字）+建议章节位置+引用占位" | **保留原文** | 与 `partner_writing.py` 一致 |
| `provider.license` / `provider.url` | 空 | 同 §三.1 | 同上 |

### 5. `yanban-registry/acs-yanban-literature.json`（**P0，直接改此文件**）

这是唯一已提交平台审核的 ACS，也是唯一存在过度承诺的。

| 字段 | 现值 | 建议值 |
|---|---|---|
| `skills[0].name` | `学术文献检索服务` | **保留** |
| `skills[0].description` | "根据研究主题、关键词、时间范围、学科领域与语种检索学术文献（**含中文与英文数据库**）…**支持限定综述类/方法类文献、高被引优先等过滤条件**" | 见下方替换文本 |
| `skills[0].tags` | `["文献检索","学术搜索","科研","综述辅助"]` | `["文献检索","arXiv","学术搜索","科研","综述辅助"]`（把检索源显式化） |
| `skills[1]`（综述框架） | 无过度承诺 | **保留原文** |
| `description`（顶层） | "…根据研究主题、关键词、时间范围与学术数据库范围检索**中英文学术文献**…" | 见下方替换文本 |
| `provider.license` / `provider.url` | 空 | 同 §三.1 |

**`skills[0].description` 替换文本（方案 A，与实现对齐）：**

```
根据研究主题与关键词检索 arXiv 学术预印本库（英文文献为主），输出结构化文献清单：题名、作者、年份、来源、摘要、链接，按相关度排序，可通过数量上限控制返回条数（默认 20 篇）。
【输入要求】
必填：研究主题或关键词。
可选：返回数量上限（默认 20）。
当缺少必填项时返回 Task.state="awaiting-input"，提示补充研究主题。
说明：当前检索源为 arXiv 公开 API，暂不覆盖中文数据库与高被引过滤。
```

**顶层 `description` 替换文本：**

```
研伴科研协作智能体团队的文献检索 Partner：面向研究生和科研人员，根据研究主题与关键词检索 arXiv 学术预印本库，输出结构化文献清单（题名/作者/年份/来源/摘要/链接）并按相关度组织；支持生成研究主题的文献综述框架与研究方向脉络梳理。本智能体是「研伴」多智能体科研协作系统的成员之一，通过 AIP 协议与主控 Leader 及其他科研 Partner（实验设计、数据分析、论文写作、模拟审稿）协同完成科研任务。
```

> 若走方案 B（补中文检索实现），则 ACS 可保留现描述，但必须在 10/15 前完成实现并留存实测证据——27 天内不建议。

### 6. 五份共通的待办（等外部条件）

| 项 | 触发条件 | 动作 |
|---|---|---|
| `aic` 替换 | 平台分配正式 AIC（`platform_link.sh` 第 2 步） | 五份 ACS + `literature_partner.py::PARTNER_AIC` 统一替换 |
| `lastModifiedTime` | 每次 `agent sync` 前 | 更新为当前 UTC 时间（schema 要求） |
| `provider.url` | M4 开源发布后 | 填仓库地址 |
| `provider.license` | 源码包 LICENSE 确定后 | 统一填写 |

---

## 四、`endPoints` 一致性核查（重要发现）

五份 ACS 的端点**全部**是：

```json
{"url": "amqps://wt.ioa.pub:5671/acps?inbox=inbox_{AIC}", "transport": "AMQP"}
```

而我方 2026-09-18 实查平台在册智能体的端点形态（节选）：`https://…/rpc`（JSONRPC）。两者不冲突（平台支持 MQ Inbox 模式，本地也已验证 v2.1.0 Group 全链），但需注意：

1. `{AIC}` 是**模板占位符**，须确认平台在分配正式 AIC 后会自动渲染该模板——建议在 `agent check` 读回正式 AIC 后，登录后台核对端点是否已按 AIC 展开；
2. MQ Inbox 模式**不需要**公网 HTTPS 端点（与架构师"端点须公网可达"的判断并行成立：若走 AMQP 则公网要求不同）。**这一点必须在门禁 4 落实前与平台方确认清楚**，直接影响是否需要购买公网服务器；
3. 五份 ACS 端点完全相同（仅 `{AIC}` 不同），若平台按端点去重可能产生冲突——建议提交前先问平台方。

---

## 五、对齐校验清单（改完后逐条打勾）

- [ ] `gen_acs.py` 已更新并重新运行，4 份 ACS 过官方 schema 校验（输出全 PASS）
- [ ] `yanban-registry/acs-yanban-literature.json` 已按 §三.5 收窄描述
- [ ] 五份 ACS `aic` 均为占位格式（`.0000` 结尾），无假正式号
- [ ] 五份 ACS `description` / `skills[].description` 中**零命中**："已接入"、"梧桐平台"（作为已完成的陈述）、"首个"、"领先"、"100%"
- [ ] 五份 ACS 零命中：学校名、学院名、导师名、`edu.cn` 邮箱
- [ ] ACS 文案与工作台（`webui/`）、`DEMO.md`、`REPORT.md` 四处对同一 Partner 的称呼一致
- [ ] `provider.organization` 均为 `研伴科研协作团队`
- [ ] 技术报告/PPT 中引用的 ACS 能力描述与本文档替换后文本一致

---

## 六、遗留问题（需用户/平台方回答）

1. **作品名定稿**（影响 ACS `name` 前缀「研伴·」是否保留）——见 01 清单 §三。
2. **AMQP 端点模板 `{AIC}` 是否由平台自动渲染**，以及平台对同端点多智能体的去重策略——直接决定门禁 4 是否需要公网服务器。
3. **文献检索是否要补中文数据库**——若要，ACS 描述维持现状并补实现；若不要，按 §三.5 收窄。

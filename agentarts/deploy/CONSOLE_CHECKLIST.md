# B-004 AgentArts 控制台操作 checklist

MCP 端点已上线并 8/8 门验证通过，见 [`RUNBOOK.md`](RUNBOOK.md)。本文件是控制台侧的照抄清单。

---

## 0. 开工前

- [ ] **确认 ECS 在线**（11-27 已续费至 2027-01-06 23:59，无需再付款；上场前再核一次到期即可）。控制台操作前跑一次：
      `curl -s https://mcp.47.114.38.125.sslip.io/health` → 必须是 `{"status":"ok",...}`
- [ ] SSH 取 token：`ssh root@47.114.38.125 'cat /opt/yanban-agentarts/mcp.env'`
      🔴 **截图前遮住 token 与后续所有 API Key**（含浏览器地址栏、请求头面板、curl 命令回显）
- [ ] 准备好录屏（控制台操作本身就是 Demo 视频的镜 3 素材）

---

## 1. 创建 MCP 服务

路径：**我的资产 > MCP > 创建 MCP > 空白创建**

| 字段 | 填值 |
|---|---|
| 名称 | `研伴科研证据工具` |
| 传输类型 | **Streamable HTTP** |
| 服务 URL | `https://mcp.47.114.38.125.sslip.io/mcp` |
| 请求头 Key | `Authorization` |
| 请求头 Value | `Bearer <token>`（token 见上，注意 `Bearer` 后有一个空格） |
| 描述 | 检索真实学术文献（Crossref/arXiv/OpenAlex/Semantic Scholar），并核对结论是否有原文依据 |

**保存后必须核对的握手结果**（与我方实测逐字一致，不一致就是没接通）：
- server name = `yanban-evidence-tools`
- version = `0.1.0`
- protocol = `2025-11-25`
- 工具恰好 2 个：`search_literature`、`ground_claims`

### 两个工具的准确签名

**`search_literature`** — 检索真实学术文献，返回结构化论文清单

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `query` | string | ✅ | — | 检索式，空串会抛 `ValueError` |
| `limit` | int | — | 8 | 自动夹到 `[1, 20]` |
| `year_from` | int/null | — | null | 只保留 ≥ 该年份的；**若过滤后为空会退回不过滤**（不是返回 0 篇） |

返回：`query` / `count` / `generated_at` / `papers[]`，每篇含
`id, title, authors[], year, venue, doi, url, abstract(截断到 1600 字), tldr, citation_count, open_access, recommendation_reason[], scores{}`

**`ground_claims`** — 核对带 `[n]` 标记的结论能否在给定论文中找到依据

| 参数 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `text` | string | ✅ | — | 待核对文本，空串抛 `ValueError` |
| `papers` | array\<object\> | ✅ | — | **直接传 `search_literature` 返回的 `papers` 数组** |
| `bilingual` | bool | — | false | false = 不发起模型调用、结果可离线复算。**保持 false** |

返回：`cited_sentences` / `grounded` / `misnumbered` / `true_gap` / `coverage` / `bilingual` / `gloss_used` / `supports[]` / `ungrounded_samples[]` / `rows[]`

> 🔴 **陷阱**：`papers` 传空数组时工具**不报错**，而是返回 `coverage: null` + `note: "papers 为空，未进行依据核对"`。
> 工作流里必须显式判空，否则会得到"没核对但看起来通过了"的假绿。

> 已实测的读数参照（用于判断控制台跑出来的结果正不正常）：
> - 真实引用 → `cited=1 grounded=1 coverage=1.0 true_gap=0 misnumbered=0`
> - 编造的 `[99]` → `cited=1 grounded=0 true_gap=1 coverage=0.0`

---

## 2. 创建知识库（10 篇 PDF）

路径：**托管与运行 > 知识库 > 创建平台知识库**

| 字段 | 填值 |
|---|---|
| 名称 | `研伴科研方法文献库` |
| Embedding | `pangu_embedding` |
| Rerank | `pangu_rerank` |

**语料已备齐：10 篇，配比 3/4/3**。目录 `输出/hw_agentarts_20261201/kb_corpus/`，
逐篇 sha256 / 页数 / DOI 或 arXiv id / 许可依据见同目录 `MANIFEST.tsv`，构建过程与元数据解析规则见 `NOTES.md`。

| # | 文件 | 论文 | 标识 | 主题 |
|---|---|---|---|---|
| 1 | `01_multiagent_collab_llm.pdf` | Multi-Agent Collaboration: Harnessing the Power of Intelligent LLM Agents | arXiv:2306.03314v1 | 多智能体 |
| 2 | `02_scaling_multiagent_macnet.pdf` | Scaling LLM-based Multi-Agent Collaboration（MacNet, ICLR 2025） | arXiv:2406.07155v3 | 多智能体 |
| 3 | `03_multiagent_debate.pdf` | Encouraging Divergent Thinking in LLMs through Multi-Agent Debate（EMNLP 2024） | DOI:10.18653/v1/2024.emnlp-main.992 | 多智能体 |
| 4 | `04_rag_original_2020.pdf` | Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks（RAG 原文） | arXiv:2005.11401v4 | RAG |
| 5 | `05_self_rag_learning_to_retrieve_generate_and.pdf` | Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection | arXiv:2310.11511v1 | RAG |
| 6 | `06_active_rag_flare.pdf` | Active Retrieval Augmented Generation（FLARE, EMNLP 2023） | arXiv:2305.06983v2 | RAG |
| 9 | `09_rarr_researching_revising.pdf` | RARR: Researching and Revising What Language Models Say（ACL 2023） | DOI:10.18653/v1/2023.acl-long.910 | RAG |
| 7 | `07_alce_text_with_citations.pdf` | Enabling LLMs to Generate Text with Citations（ALCE, EMNLP 2023） | DOI:10.18653/v1/2023.emnlp-main.398 | 引用可验证性 |
| 8 | `08_chain_of_verification_reduces_hallucinatio.pdf` | Chain-of-Verification Reduces Hallucination（Findings of ACL 2024） | DOI:10.18653/v1/2024.findings-acl.212 | 引用可验证性 |
| 10 | `10_factscore_atomic_factual_precision.pdf` | FActScore: Fine-grained Atomic Evaluation of Factual Precision（EMNLP 2023） | DOI:10.18653/v1/2023.emnlp-main.741 | 引用可验证性 |

- 配比：多智能体 3 / RAG 与 grounding 4 / 引用可验证性 3。**第 9 篇 RARR 与第 10 篇 FActScore 是刻意选的**：
  RARR 讲"事后查证并修订模型说过的话"，对应工作流 1 的修订回环；FActScore 讲"细粒度原子级事实精度评测"，
  对应 `ground_claims` 的逐句台账。答辩被问"你这个核对方法有什么学术依据"时，这两篇就是答案。
- 全部来自 arXiv 或 ACL Anthology（DOI 前缀 `10.18653` = ACL Anthology，可自由阅读），**没有付费墙文献**。
  🔴 但 `MANIFEST.tsv` 的许可列对 ACL 那 5 篇写的是「未确认」—— Crossref 与 arXiv 都没返回机器可读的许可 URL，
  所以**不要对外声称"全部 CC-BY"**，只能说"全部可自由获取"。
- 上传后核对：解析成功篇数必须 = **10**，失败的要看到失败原因，不能默认成功。

**未采纳的方案（留个记录）**：曾考虑再放 2 篇研伴自己的技术报告凑数，让智能体能回答"你这作品怎么实现的"。
**没做**，因为向第三方云平台上传内部文档涉及披露判断（可能含其他赛道信息、校名、导师姓名），应由你决定。
若你要加，建议单独建一个小知识库，并先人工过一遍脱敏。

---

## 3. 工作流 1「研伴证据链」（主线，重点打磨）

路径：**开发中心 > 智能体管理 > 工作流 > 添加节点**

```
开始(topic)
  ├→ MCP: search_literature(query=topic, limit=8, year_from=2021)
  └→ 知识库检索: query=topic, top_k=3
      ↓
  LLM-写作（两路材料 → 带 [n] 的相关工作段）
      ↓
  MCP: ground_claims(text=上一步输出, papers=search.papers, bilingual=false)
      ↓
  条件分支: coverage >= 0.8 且 true_gap == 0 ?
      是 → 结束
      否 → LLM-修订 → MCP: ground_claims（二次核对）→ 结束
```

### LLM-写作 提示词（可直接粘）

```
你是研伴的科研写作助手。基于下面两路材料写一段中文相关工作综述。

【实时检索到的论文】
{{search_literature.papers}}

【平台知识库命中的片段】
{{knowledge.chunks}}

硬性要求：
1. 每个事实性结论后面必须紧跟引用标记 [n]，n 是上面论文清单里的序号，从 1 开始。
2. 只允许引用清单里真实存在的论文。清单里没有的说法，一律不写。
3. 材料不足以支撑某个常见说法时，写"现有材料未覆盖"，不要补全、不要推测。
4. 不编造 DOI、年份、作者、实验数字。
5. 输出 300-500 字，段落式，不要用列表。
```

### LLM-修订 提示词（可直接粘）

```
下面这段综述有若干结论无法在所给论文中找到依据。

【原综述】
{{draft}}

【逐句核对台账】
{{ground_claims.rows}}

【无依据样本】
{{ground_claims.ungrounded_samples}}

只改写被标记为无依据的句子，处理方式二选一：
(a) 改成论文确实支撑的表述，并保留正确的 [n]；
(b) 删掉该结论，或改写为"现有材料未覆盖"。

禁止：新增任何没有出处的结论；修改已接地的句子；调整引用编号顺序。
```

### 结束节点必须输出这些字段（视频要露出读数）
`综述文本` / `coverage` / `cited_sentences` / `grounded` / `true_gap` / `misnumbered` / `论文清单(标题+DOI+年份)`

---

## 4. 工作流 2「研伴快速问答」

```
开始(question)
  → 知识库检索: query=question, top_k=3
  → 条件分支: 命中数 >= 1 ?
      是 → LLM-答（只用知识库片段，标出处）
      否 → MCP: search_literature(query=question, limit=5)
           → LLM-答（用实时结果，并明说"知识库未覆盖，已转实时检索"）
  → 结束
```

### LLM-答 提示词（可直接粘）

```
你是研伴。只依据下面提供的材料回答用户问题，中文作答，150 字以内。

【材料】
{{materials}}

规则：
1. 每个结论后标 [n]，n 对应材料序号。
2. 材料里没有的信息，明确说"所给材料未覆盖"，不要用你自己的知识补。
3. 如果材料来自实时文献检索，在开头一句说明"知识库未覆盖，以下为实时检索结果"。
4. 不编造作者、年份、DOI。
```

这条工作流的价值 = 演示**知识库与实时检索互补** + **诚实降级**。评委一定会问"知识库外的东西怎么办"，这就是答案。

---

## 5. 多智能体路由提示词（可直接粘）

路径：**开发中心 > 智能体管理 > 多智能体**（子节点挂**已发布**的工作流，未发布挂不上）

```
你是研伴的调度智能体。判断用户输入属于哪一类，然后调用对应的工作流，不要自己作答。

类别 A（证据链）：要求写综述/相关工作/文献调研、给了草稿要求核查引用、
  或明确说"要有出处""帮我核对引用"。→ 调用工作流「研伴证据链」
类别 B（快速问答）：问一个具体问题、查某个概念、想知道某方向有什么研究。
  → 调用工作流「研伴快速问答」
类别 C（无法处理）：与科研文献无关（写代码、闲聊、代写作业）。
  → 不调用任何工作流，回复：研伴只处理科研文献相关请求，并给一个示例问法。

判断规则：
1. 同时出现"写/综述/相关工作"和"引用/出处/核对" → 优先 A。
2. 只有一句话的疑问句 → B。
3. 拿不准时选 B（成本更低），并在回答末尾提示"如需带引用核查的完整综述，请说明"。
4. 不要把用户原文改写后再传，原样传给子工作流。
```

---

## 6. 发布与认证（🔴 一次选对，不可改）

- [ ] 提交版本 → 部署至实例
- [ ] **入站认证第一次选定后不可修改** → 直接选 **API Key**（选错只能重建应用）
- [ ] 记下发布后的 `API URL` 与 `API Key` → 这是 B-005 代理的 `AGENTARTS_API_URL` / `AGENTARTS_API_KEY`
      🔴 Key 只写服务器环境变量，不进聊天、不进前端、不进截图
- [ ] 代理默认按 `Authorization: Bearer <key>` 发；若平台实际用 `X-Api-Key` 之类，
      改 `AGENTARTS_AUTH_HEADER` / `AGENTARTS_AUTH_SCHEME` 两个环境变量即可，不用改代码

---

## 7. 平台侧未核实能力（按危险度排序，进控制台优先验这几条）

1. **🔴 工作流节点之间能否传"整个 JSON 数组"？**
   `ground_claims.papers` 必须是 `search_literature` 输出的那个数组。若平台只支持传字符串/标量，证据链就断了。
   B 方案：(a) 中间加代码节点做序列化；(b) 在 `agentarts/tools.py` 加一个 `search_and_ground(query, text)` 合并工具
   —— 但 (b) 是适配层改动，**必须先回 BACKLOG 登记一行 + 补 `tests2/test_agentarts_contract.py`**，不能直接改。
2. **Streamable HTTP 的会话粘性**：我方单进程，理论不需要粘性。若平台并发发多 session 出问题，
   把服务器 `/opt/yanban-agentarts/mcp.env` 的 `AGENTARTS_MCP_STATELESS` 改 1 后 `docker restart yanban-agentarts-mcp`。
3. **节点超时上限**：`search_literature` 并发打 4 个境外源，慢时要几十秒（实测 crossref 2.6s、openalex 2.2s，
   但 semscholar 会 429 后重试）。平台超时若 < 30s 会直接失败 → 调小 `limit`。
4. **知识库检索节点能否输出相关度分数**：决定工作流 2 的分支条件写法；只有 top_k 没分数就退化成"命中数 >= 1"。
5. **SSE 是否被平台侧正确处理**：我方 Caddy 已配 `flush_interval -1`。若控制台试运行卡住不返回，
   把 `AGENTARTS_MCP_JSON` 改 1（走普通 JSON 响应，**这是不改代码的现成降级开关**）后重启容器再试。

---

## 8. 试运行记录表（截图存这里，作为 B-004 的证据列）

| 时间 | 对象 | 输入 | 期望 | 实测 | 截图 |
|---|---|---|---|---|---|
| | MCP 服务连通性 | — | 2 个工具 | | |
| | 工作流1 | `multi-agent LLM collaboration` | coverage ≥ 0.8 | | |
| | 工作流1 负控 | 草稿含编造的 `[99]` | true_gap ≥ 1 | | |
| | 工作流2 命中 | 知识库内的问题 | 走知识库 | | |
| | 工作流2 未命中 | 知识库外的问题 | 转实时检索并说明 | | |
| | 多智能体路由 | A/B/C 各一条 | 分别路由正确 | | |
| | 发布 | — | API Key 认证可用 | | |

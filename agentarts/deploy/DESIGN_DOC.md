# 研伴 · 基于华为云 AgentArts 的可核查科研智能体 —— 设计文档

**赛题**：华为 ICT 大赛 赛题2「基于华为云 AgentArts 智能体开发平台的 Agent 设计和应用」
**作品名称**：研伴（Yanban）
**提交截止**：2026-12-15 18:00
**文档版本**：v1.0（2026-12-02）

> 本文所有数字均为实测读数，出处见第 9 节。凡未实测的一律标注「待补」，不写推测值。

---

## 1. 一句话价值主张

**让每一个科研结论都能回连到真实文献原文。**

研伴不是"又一个会写综述的大模型"，而是一个**会自己核对引用、并且敢于报告"这句没有依据"的科研智能体**。

---

## 2. 问题与痛点

大模型进入科研场景的最大障碍不是文笔，而是**可信度**：

| 现象 | 后果 |
|---|---|
| 引用是编的（作者/年份/DOI 拼凑） | 学生照着查不到文献，浪费时间甚至误入歧途 |
| 结论超出材料范围（过度概括） | 综述看起来完整，实则无据 |
| 引用编号错位（`[3]` 指向第 5 篇） | 无法复核 |
| 模型"自信地补全"知识库外的内容 | 用户无法区分"检索到的"与"编的" |

现有 RAG 方案解决了"喂什么材料"，但**没有解决"生成的每句话是否真的被材料支撑"**。研伴把这一步做成了显式的、可复算的、有读数的核对环节。

---

## 3. 方案总览

```
┌─────────────────────── 华为云 AgentArts 平台 ───────────────────────┐
│                                                                      │
│   多智能体（路由）                                                    │
│      ├── 工作流 1「研伴证据链」                                       │
│      │      开始 → MCP:search_literature ┐                            │
│      │            → 知识库检索           ├→ LLM 写作                  │
│      │                                   ┘     ↓                      │
│      │            MCP:ground_claims ←──────────┘                      │
│      │                   ↓                                            │
│      │            coverage≥0.8 且 true_gap==0 ? ──否→ LLM 修订 → 复核 │
│      │                   ↓是                                          │
│      │                 结束（输出正文 + 逐句台账 + 文献清单）          │
│      │                                                               │
│      └── 工作流 2「研伴快速问答」                                     │
│             开始 → 知识库检索 → 命中? ──否→ MCP:search_literature     │
│                                       ↓                              │
│                                    LLM 答（标出处 / 明说未覆盖）      │
│                                                                      │
│   知识库（pangu_embedding + pangu_rerank，10 篇 OA 论文）             │
│   MCP 服务接入（Streamable HTTP + Bearer）                            │
│   应用发布（API Key 入站认证）                                        │
└──────────────────────────────┬───────────────────────────────────────┘
                               │ HTTPS / Streamable HTTP
                               │ https://mcp.47.114.38.125.sslip.io/mcp
                               ▼
┌──────────────── 自建 MCP 工具服务（本作品的工程侧） ──────────────────┐
│  agentarts/mcp_server.py  ── Bearer 鉴权中间件 + /health 免鉴权探活   │
│  agentarts/tools.py       ── search_literature / ground_claims        │
│         │                                                            │
│         └── 复用研伴核心公共 API（companion.literature.*）            │
│              ├── 检索：Crossref / arXiv / OpenAlex / Semantic Scholar │
│              ├── 归一化 + 去重 + 主题相关性过滤 + 年份过滤             │
│              └── 证据核对：evidence.grounding_report（逐句回连）       │
└──────────────────────────────────────────────────────────────────────┘
```

**混合架构是本作品的设计要点**：平台侧负责编排、知识库、发布与认证；自建 MCP 负责"平台没有、但科研场景必需"的两个能力 —— 实时多源学术检索、以及**逐句引用核对**。两者通过标准 MCP 协议解耦。

---

## 4. AgentArts 平台能力运用（对应赛题要求逐项）

| 平台能力 | 本作品如何使用 | 状态 |
|---|---|---|
| **MCP 服务接入** | 空白创建 Streamable HTTP MCP，指向自建端点，`Authorization: Bearer` 请求头；握手得到 `yanban-evidence-tools` v0.1.0 与 2 个工具 | 端点已上线并 8/8 门验证；控制台接入待操作 |
| **知识库** | 创建平台知识库，`pangu_embedding` + `pangu_rerank`，语料 **10 篇**可自由获取的论文（多智能体 3 / RAG 与 grounding 4 / 引用可验证性 3），逐篇含 sha256、页数、DOI 或 arXiv id | **语料已备齐**（`输出/hw_agentarts_20261201/kb_corpus/`，含 `MANIFEST.tsv` 与 `NOTES.md`）；上传待操作 |
| **工作流编排** | 两条工作流：证据链（含条件分支 + 修订回环）、快速问答（含知识库未命中的降级分支） | 节点链与提示词已成稿（`CONSOLE_CHECKLIST.md` §3–4）；搭建待操作 |
| **多智能体协同** | 路由智能体按意图分派到两条工作流，第三类（非科研请求）明确拒答并给示例 | 路由提示词已成稿（§5）；搭建待操作 |
| **应用发布与认证** | 提交版本 → 部署至实例，入站认证选 **API Key**（平台规定首次选定不可改） | 待操作 |

---

## 5. 核心工具设计

### 5.1 `search_literature(query, limit=8, year_from=None)`

**做什么**：并发查询 4 个真实学术源，归一化 → 去重 → 主题相关性过滤 → 年份过滤 → 按引用数/年份排序 → 截断。

**关键设计取舍**：

1. **并发 + 容错**：4 个 provider 用 `asyncio.gather(..., return_exceptions=True)` 并发，单源失败不影响整体。
   - 代价：失败是**静默**的。Semantic Scholar 公共 API 在实测中长期返回 429，此时结果由其余三源提供，`count` 不会报错。
   - 对策：验收时**逐源记命中数**，不看总数就下结论（见第 9 节）。
2. **年份过滤是"软"的**：`year_from` 过滤后若为空，会退回不过滤的结果，而不是返回 0 篇 —— 避免"设了年份就什么都查不到"的坏体验。
3. **`limit` 自动夹紧到 `[1, 20]`**：防止平台侧传入异常值打爆下游。
4. **`abstract` 截断到 1600 字**：控制回传给平台的 token 量。

**返回**：`query` / `count` / `generated_at` / `papers[]`，每篇含 `id, title, authors[], year, venue, doi, url, abstract, tldr, citation_count, open_access, recommendation_reason[], scores{}`。

### 5.2 `ground_claims(text, papers, bilingual=False)`

**做什么**：把带 `[n]` 标记的文本逐句拆开，核对每句能否在其引用编号所指向的论文原文/摘要中找到依据，产出逐句台账。

**返回的 5 个核心读数**：

| 字段 | 含义 |
|---|---|
| `cited_sentences` | 带引用标记的句子数 |
| `grounded` | 找到依据的句子数 |
| `misnumbered` | 引用编号错位（指向了不存在的编号） |
| `true_gap` | 编号合法但内容找不到依据（**真正的"编造"**） |
| `coverage` | `grounded / cited_sentences` |

外加 `rows[]`（逐句明细）、`ungrounded_samples[]`（无依据样本）、`supports[]`（支撑片段）。

**关键设计取舍**：

1. **`bilingual` 默认 `false`**：此时**不发起任何模型调用**，核对结果是确定性、可离线复算的。
   - 理由：一个"用来判断可信度"的环节，本身必须可信。把裁判交给另一个大模型，就把不确定性叠加进了验证环节。
   - 代价：语义蕴含的判断能力弱于 LLM。这是**有意识的取舍**，不是能力缺失。
2. **`papers` 为空不报错**，而是返回 `coverage: null` + `note`。
   - 🔴 这是一个**必须在工作流里显式判空**的陷阱：不判空会得到"没核对但看起来通过了"的假绿。已在 `CONSOLE_CHECKLIST.md` 标红。
3. **区分 `misnumbered` 与 `true_gap`**：编号错位是格式问题，编号合法但无依据才是实质造假。两者的修订策略不同，所以分开计数。

---

## 6. 关键工程决策

| 决策 | 理由 | 备选方案为何被否 |
|---|---|---|
| MCP 服务做成**独立容器**，复用生产机上已有的 `yanban-leader:latest` 镜像 | 该机 **dockerhub 与 pypi.org 均不可达**（实测），无法 build / pull / pip install；而既有镜像内已含 Python 3.14.10 + **mcp 2.3.0** + fastapi/uvicorn/httpx，零安装即可用 | 宿主机 systemd + `uv sync`：违反该生产机"不执行 apt-get/systemctl/build"的既有运维纪律，且 PyPI 不可达根本装不上 |
| 容器内代码用**只读挂载当前核心树**覆盖 `/app` | 镜像内的核心代码是 11-26 的快照，**缺 `engine.normalize_hit`**（挂载前核对抓到），直接用会在运行时崩 | 重建镜像：需要 dockerhub/PyPI，都不可达 |
| 端口只绑 `127.0.0.1:8043`，公网唯一入口是 Caddy 443 | 攻击面最小化：即使 token 泄露，也没有裸露的明文端口 | 直接放行 8043：多一个公网暴露面，且无 TLS |
| Caddy **只追加新站点块**，不改任何既有块 | 同一份 Caddyfile 里承载着他赛道的生产入口（AIP mTLS 端点）与另一个站点，改既有块风险不可控 | 在既有站点块里加路径路由：需要把裸 `reverse_proxy` 改成 `handle`，会动到他赛道生产配置 |
| 适配层只调用核心公共 API，核心主流程不 import 适配层 | 由 `tests2/test_agentarts_contract.py` 合同测试钉死（13 条全绿），保证"加法层"不会反向污染核心 | 直接改核心：违反项目 `CORE_BOUNDARY.md` 硬规则 4 |

---

## 7. 可信性验证：8 门验收 + 负控

验收探针 `agentarts/deploy/verify_mcp_probe.py` 对**公网 HTTPS 端点**跑 8 道门，全绿：

| 门 | 判定 | 实测 |
|---|---|---|
| 1 | `/health` 免鉴权可用 | 200 `{"status":"ok","service":"yanban-agentarts-mcp"}` |
| 2 | 无 token 访问 MCP → 拒绝 | **401** |
| 3 | 错误 token → 拒绝 | **401** |
| 4 | MCP 握手身份正确 | `name=yanban-evidence-tools version=0.1.0 protocol=2025-11-25` |
| 5 | 工具清单不多不少 | `['ground_claims','search_literature']` |
| 6 | 检索返回**真实**论文 | `count=5`，含 `10.18653/v1/2025.findings-emnlp.335`、`10.48550/arxiv.2411.00053`、`10.48550/arxiv.2604.17148` 等真 DOI，全部 `open_access=True` |
| 7 | 真实引用被正确接地 | `cited=1 grounded=1 coverage=1.0 true_gap=0 misnumbered=0` |
| 8 | **负控**：编造的引用必须被判出 | `cited=1 grounded=0 true_gap=1 coverage=0.0` |

### 为什么第 8 门最重要

前 7 门全绿只能证明"通了"，不能证明"核对是有效的"。一个把所有输入都判成 `coverage=1.0` 的工具，同样能通过前 7 门。

**第 8 门故意喂一句编造的话 + 一个不存在的引用编号 `[99]`，要求工具必须判出问题。** 它红了说明工具有分辨力；它若"通过"，则整套验收作废。这把尺子先在本地自证过会开火，才拿去验生产。

### 其他验证

- **离线合同测试**：`tests2/test_agentarts_tools.py` + `test_agentarts_contract.py` = **13 passed**
- **仓库验收门**：`ops/verify_all.py` → `RESULT | PASS | legs=2`
- **公网 TLS**：从外部直连 `ssl_verify_result=0`（**未使用 `-k`**），证书为 Let's Encrypt 签发，`CN=mcp.47.114.38.125.sslip.io`，有效期至 **2027-03-01**
- **对既有生产零影响**：改动前后逐条比对，7 个既有服务健康检查全 200，两个既有站点状态码一字未变（该比对已做成部署脚本里的硬门，一旦变化自动还原备份并 reload）

---

## 8. 安全设计

| 面 | 措施 |
|---|---|
| 密钥存储 | MCP token 在服务器上用 `openssl rand -hex 32` 生成后直接写入 `/opt/yanban-agentarts/mcp.env`（权限 **600**），**从未经聊天、日志、截图或代码库** |
| 传输 | 全站 HTTPS（Let's Encrypt 证书）；MCP 走 Streamable HTTP |
| 鉴权 | 应用层 Bearer 校验，用 `secrets.compare_digest` 做定长比较（防时序侧信道）；`/health` 单独豁免以便探活 |
| 暴露面 | 工具端口只绑宿主 loopback，公网唯一入口是 Caddy 443 |
| 资源隔离 | 独立容器 + `--memory 320m --memory-swap 384m --cpus 0.5`，与同机上他赛道生产 workload 隔离 |
| 供应链 | 打包上传前**排除所有点文件**（仓库根目录存在含真实密钥的 `.env`），并对压缩包做条目级自查 + 本地/远端 sha256 逐字比对 |
| 平台侧 | 入站认证选 API Key；平台密钥只写服务器环境变量，不进前端、不进版本库 |

---

## 9. 实测数据与证据出处

| 项 | 值 | 证据 |
|---|---|---|
| 公网端点 | `https://mcp.47.114.38.125.sslip.io/mcp` | `输出/_logs/verify_mcp_public_20261201.log` |
| 8 门验收 | 8/8 PASS（含负控） | 同上 |
| Caddy 变更与既有站点比对 | 备份 `Caddyfile.bak-20261201T153557Z`；ros1 200→200、AIP 404→404 | `输出/_logs/caddy_route_20261201.log` |
| 宿主机勘察 | Ubuntu 22.04.5 / Docker 29.8.1 / 内存 available 959MiB / 磁盘余 10G / load 0.05 | `输出/_logs/recon_hz_ecs_20261201.log` |
| 出网可达性 | crossref 200(2.6s)、arxiv 301(0.7s)、openalex 200(2.2s)、**semscholar 429**；**pypi.org 不可达**、dockerhub 不可达、阿里云内网 PyPI 镜像 200(0.034s) | `输出/_logs/probe_hz_deps_20261201.log` |
| 镜像兼容性核对 | 抓到镜像内核心快照缺 `engine.normalize_hit` | `输出/_logs/probe_image_compat_20261201.log` |
| 上传包完整性 | 116 条目 / 2,300,356 B / sha256 `fcf015ce…8f5a79`（本地与远端一致） | `RUNBOOK.md` §1 |
| 离线测试 | 13 passed；`verify_all.py` PASS legs=2 | 本文档 §7 |
| 知识库语料 | **10 篇**（多智能体 3 / RAG 与 grounding 4 / 引用可验证性 3），合计 12,868,611 字节；逐篇含 sha256、页数、DOI 或 arXiv id、年份佐证状态 | `输出/hw_agentarts_20261201/kb_corpus/MANIFEST.tsv` 与 `NOTES.md` |
| 运维与回滚 | 逐步回滚命令 + 8 条实测踩坑 | `agentarts/deploy/RUNBOOK.md` |

---

## 10. 已知限制（如实披露）

1. **Semantic Scholar 公共 API 恒定 429**（限流，无 API Key）。检索实际由 Crossref + arXiv + OpenAlex 三源支撑。代码确实并发查 4 源，但演示时若展示逐源命中，须说明 S2 当前被限流。
2. **`ground_claims(bilingual=false)` 是规则型核对，不是 LLM 语义蕴含判断**。优点是确定性、可离线复算、不叠加不确定性；代价是对"换了一种说法但意思对"的句子可能判为无依据。这是有意识的取舍。
3. **知识库语料的许可状态以 `MANIFEST.tsv` 为准**。10 篇中 5 篇为 arXiv 预印本（明确开放获取），
   5 篇为 ACL Anthology 收录（DOI 前缀 `10.18653`，可自由阅读，但 Crossref 与 arXiv 均未返回机器可读的许可 URL，
   故清单中如实标注「未确认」）。因此对外表述只能是"**全部可自由获取**"，不能说"全部 CC-BY"。
   构建过程中还实测抓到并修掉了一次元数据假阳性（模糊标题匹配把 2020 年 RAG 原文错配到 2026 年 Wiley 书章），
   现规则为「严格标题匹配 + PDF 自证年份三值佐证」，过程记录在 `NOTES.md`。
4. **宿主机为包年包月实例，已于 2026-11-27 续费至 2027-01-06 23:59**，覆盖评审期。该机器同时承载另一赛道的生产入口，本服务的所有改动均为加法且可逐步回滚。
5. 控制台侧（MCP 接入、知识库上传、两条工作流、多智能体、发布）**尚未操作**，因此本文档第 4 节标注为"待操作"。平台侧有一项能力尚未核实：**工作流节点之间能否直接传递整个 JSON 数组**（`ground_claims.papers` 需要）。若不支持，备选方案是增加一个合并工具 `search_and_ground(query, text)`，该改动属适配层，需先登记任务表并补合同测试。

---

## 11. 后续计划

| 时间 | 事项 |
|---|---|
| 立即 | 宿主机续费（用户付款动作）；华为云控制台完成 MCP 接入 + 知识库上传 + 两条工作流 + 多智能体 + 发布 |
| 控制台跑通后 | 按 `CONSOLE_CHECKLIST.md` §8 的试运行记录表逐条留证（截图脱敏） |
| 录制前 | 重跑 8 门验收 + 确认容器 Up + 确认 ECS 未到期 |
| 录制 | 按 `VIDEO_STORYBOARD.md` 的 8 镜分镜，正片 4:40 |
| 提交前 | 作品信息收集表 + 设计文档（本文）+ PPT + Demo 视频，人工核对一遍 |
| 初赛之后 | B-005：`/agentarts/chat` typed 包装 + Demo 页面（初赛不要求 Demo 链接，故排在初赛后） |

---

## 12. 作者信息

**待用户填写**（姓名 / 学校 / 指导老师 / 联系方式）。
按竞赛合规要求，演示视频与截图内不出现校名、LOGO 与导师姓名。

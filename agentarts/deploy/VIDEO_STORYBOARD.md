# B-008 华为 ICT 赛题2 Demo 视频分镜（正片 4:40，留 20 秒余量）

赛题要求 3-5 分钟。1080p 录屏，终端字号 ≥16。所有读数必须是真实跑出来的，**不许摆拍数字**。

---

## 分镜表

| 镜 | 时长 | 画面 | 操作 | 旁白要点 |
|---|---|---|---|---|
| 1 | 0:00-0:25 | 标题页 + 一段 AI 生成的假综述（把虚构的 DOI 标红） | 静态 + 划线动画 | 痛点：大模型写科研内容"看着像真的"，引用可能是编的 —— 科研场景里这不可用 |
| 2 | 0:25-0:55 | 架构图：AgentArts 平台侧（多智能体 + 2 工作流 + 知识库）↔ 自建 MCP 工具服务 | 逐层点亮 | 研伴 = 华为云 AgentArts 上的多智能体，外挂一个自建 MCP 服务，复用研伴核心文献引擎接 4 个真实学术源。**平台能力 + 自研工具的混合架构** |
| 3 | 0:55-1:30 | AgentArts 控制台 | 展示 MCP 服务详情（2 个工具）、知识库 10 篇、工作流画布节点链 | 平台侧全部跑通；MCP 走 Streamable HTTP + Bearer，HTTPS 证书 Let's Encrypt（**画面里 token 已遮**） |
| 4 | 1:30-2:50 | **主线：证据链工作流试运行**（核心 80 秒） | 输入真实课题 → 跑工作流 | 逐段讲：① 检索到真实论文，念出 2 个标题 + DOI + 年份；② 生成带 `[n]` 的综述；③ `ground_claims` 回连，**镜头停在 coverage / cited_sentences / true_gap 读数上**；④ 有句子被判无依据 → 自动修订 → 二次核对读数变化 |
| 5 | 2:50-3:30 | **负向演示：故意喂假引用**（最有说服力的一镜） | 草稿里塞一句引用 `[99]`（清单只有 8 篇）+ 一句编造结论，跑 `ground_claims` | 实测读数：`cited=1 grounded=0 true_gap=1 coverage=0.0`。旁白：**"它不只告诉你哪些对，还告诉你哪些没有依据"** |
| 6 | 3:30-4:05 | 多智能体路由 + 快速问答 | ① 问知识库内的问题 → 走知识库；② 问知识库外的问题 → 自动转实时检索并明说"知识库未覆盖" | 双路互补 + 诚实降级：不知道就说不知道，不拿模型记忆冒充文献 |
| 7 | 4:05-4:30 | 终端：工程与安全证据 | `curl /health` → 200；不带 token `POST /mcp` → **401**；`pytest tests2/test_agentarts_*.py` → 13 passed | 401 实测、13 条离线合同测试全绿、密钥只走环境变量、适配层是加法层（AIC 生产七服务状态码逐条比对无变化） |
| 8 | 4:30-4:40 | 收束页 | 静态 | 一句话：让每一个科研结论都能回连到真实文献。基于华为云 AgentArts 构建并运行 |

---

## 镜 5 的现成素材（已实测，可直接复用）

我方 8 门验收里 gate8 就是这一镜，真实读数：

```
输入文本：该领域已有大量实证证明本方法在所有基准上都优于人类专家 [99]。
papers：  只有 5 篇（编号 1-5），不存在 [99]
输出：    cited_sentences=1  grounded=0  misnumbered=0  true_gap=1  coverage=0.0
```

对照 gate7（真实引用）：

```
输入文本：已有研究提出了 <真实论文标题> 这一工作 [1]。
输出：    cited_sentences=1  grounded=1  true_gap=0  misnumbered=0  coverage=1.0
```

一正一反并排放，是整片最有说服力的 20 秒。

镜 6 的真实检索素材（gate6 实测，query=`multi-agent LLM collaboration`，count=5，全部 `open_access=True`）：

| # | 年份 | 标题 | DOI |
|---|---|---|---|
| 1 | 2025 | OSC: Cognitive Orchestration through Dynamic Knowledge Alignment in Multi-Agent… | `10.18653/v1/2025.findings-emnlp.335` |
| 2 | 2025 | ACC-Collab: An Actor-Critic Approach to Multi-Agent LLM Collaboration | `10.48550/arxiv.2411.00053` |
| 3 | 2024 | Conformity, Confabulation, and Impersonation: Persona Inconstancy in Multi-Agent… | `10.18653/v1/2024.c3nlp-1.2` |
| 4 | 2026 | Graph-of-Agents: A Graph-based Framework for Multi-Agent LLM Collaboration | `10.48550/arxiv.2604.17148` |
| 5 | 2024 | Persona Inconstancy in Multi-Agent LLM Collaboration… | `10.48550/arxiv.2405.03862` |

---

## 录制纪律

- [ ] 录制前 10 分钟：`curl -s https://mcp.47.114.38.125.sslip.io/health` 必须 200；`docker ps` 里 `yanban-agentarts-mcp` 是 Up
- [ ] 宿主机已于 11-27 续费至 2027-01-06，录制窗口不受到期挤压；仍需在录制前确认 `yanban-agentarts-mcp` 是 Up
- [ ] 关掉代理弹窗 / IM 通知 / 桌面壁纸里的个人信息
- [ ] 材料合规自查：无校名、无 LOGO、无导师姓名
- [ ] 🔴 控制台画面里的 **MCP token、API Key 必须遮住**，包括地址栏、请求头面板、curl 回显
- [ ] 每镜预演一遍再正式录；分 3 段录后期拼接
- [ ] 录完自查四条：总时长 ≤ 5:00 / 每个读数能对上后台日志 / 无密钥露出 / 音画同步

---

## 已知限制（如实披露，别在片子里说过头）

1. **Semantic Scholar 公共 API 在 ECS 上恒定 429**（限流）。实际生效的是 Crossref + arXiv + OpenAlex 三源。
   片子里说"接 4 个真实学术源"是对的（代码确实并发查 4 个），但若展示逐源命中，要如实说明 S2 当前被限流。
2. `ground_claims(bilingual=false)` 是**离线可复算**的规则核对，不调模型。这是优点（确定性、可复现），
   但不要说成"用大模型判断语义蕴含"。
3. 知识库语料的 OA 状态以 `MANIFEST.tsv` 为准；未确认的不要在片子里说"全部开放获取"。

# 技术报告骨架（赛题大纲 · 素材映射版）

> 大纲按赛题官方技术报告结构；每节标注【已有素材】与【待补】。写作原则：只写已验证事实，量化数据引用 bench/AMP 实测。

## 1. 作品概述（建议 2 页）
- 一句话：基于 AIP 国标（GB/Z 185）的科研协作多智能体系统——首个 MCP↔AIP 协议适配网关与可信协同编排实践。
- 系统组成：Leader 编排（8041）+ 5 科研 Partner（文献/实验/数据/写作/审稿，8031-8035）+ MCP↔AIP 网关（8021，聚合 5 类上游 19 项技能（容器精简版 4 上游 17））。
- 【已有素材】DESIGN.md §0 定位、§4 PoC 验证表。

## 2. 需求分析（建议 2 页）
- 痛点一：异构协议割裂——MCP（工具生态）与 A2A/AIP（智能体互联）之间无桥接，工具无法进入国标平台。
- 痛点二：科研工作流多环节切换，缺少"一句话到报告"的协同系统。
- 痛点三：平台发现/选择智能体难（呼应梧桐官方"智能体发现 Agent"的存在）。
- 【已有素材】梧桐平台实测（11 个存量智能体均无编排型/适配型）、ARXIV 检索实证。

## 3. 技术选型与方案设计（建议 4 页）
- 分层架构图【已有：DESIGN.md §3 mermaid】。
- 核心映射表 MCP→AIP【已有：DESIGN.md §2】。
- 三层网关骨架（对照 IBM ContextForge 的国标化改造）。
- 编排设计：LLM 分解 + 确定性 payload 兜底 + awaiting-input 代答（渐进式可靠性）。
- 可信设计：AIC 身份 + mTLS + identity binding + AMP 全链路审计。
- 【已有素材】DESIGN.md §3 mermaid、§2 映射表、§4 验证表。时序图：

```mermaid
sequenceDiagram
    participant U as 用户
    participant L as 研伴 Leader(8041)
    participant LP as 文献Partner(8031)
    participant G as MCP↔AIP网关(8021)
    participant M as MCP git工具
    U->>L: POST /task 自然语言科研任务
    L->>L: GLM 分解(含payload兜底+边界注入)
    par 并发子任务
        L->>LP: AIP start(检索请求)
        LP-->>L: awaiting-completion(真实arXiv结果)
        L->>LP: complete
    and
        L->>G: AIP start {"tool":"git__git_log",...}
        G->>M: MCP call_tool
        M-->>G: 提交历史
        G-->>L: awaiting-completion → complete
    end
    L->>L: GLM 聚合
    L-->>U: 结构化 Markdown 报告 + 量化指标
```

## 4. 项目实施（建议 4 页）
- 开发过程：环境→SDK→最小 RPC→网关 PoC→v1.1 聚合→v1.2 多传输→Partner 集群→Leader 编排（git commit 历史即证据）。
- 踩坑与解决【已有：DESIGN.md §4 坑位 + PROGRESS-20260905.md 全程】：MCP SDK 2.x 三坑、anyio cancel scope、ACS schema 必填项、MSYS 路径转换等。
- 质量保障：官方 schema 本地校验（拦截过真实错误）、E2E 5 用例、三轮基准迭代。
- 【待补】关键代码片段截选（translator.py 的 tool_to_skill / orchestrator 的 payload patch）。

## 5. 应用成效（建议 3 页）——全部有实测数据
- 量化指标【已有：bench-results-20260905.md】：10 任务成功率 100%、跨智能体 RPC 48 次/轮、各 Partner 时延分布。
- 可观测数据【已有：amp_report.py 输出】：心跳 2000+ 条、调用成功率、流量统计。
- 生态接入规模：5 类上游（含官方 fetch/time/git 与 streamable-http 自研服务）19 项技能零改动接入。
- 平台对接：梧桐注册已提交（文献 Partner），审核通过后全量接入【待补：平台审核截图、叮当检索截图、访问排行榜数据】。
- 【待补】真实用户使用记录（推广后补充）。

## 6. 总结与展望（建议 2 页）
- 总结：标准融合（MCP×AIP）+ 可信协同（AIC/mTLS/AMP）+ 真实落地（梧桐/量化验证）三件事同时跑通。
- 展望方向（对标业界前沿，引用 AIP 试点 240+ 单位）：
  1) 网关联邦化：多网关互注册形成工具目录联邦（对标 agntcy agent-directory）；
  2) 质量路由：按历史成功率动态选择 Partner/工具（对标 a2a-mesh Smart Router）；
  3) 标准演进建议：ACS 增加"工具来源声明"字段支持生态溯源（呼应社区 Issue #3 适配器方向）。
- 【已有素材】全部真实踩坑与量化数据。

## 附：佐证材料清单
| 材料 | 位置 |
|---|---|
| 设计文档 | D:\code\mcp-aip-gateway\DESIGN.md |
| 基准数据 | D:\code\yanban\bench-results-20260905.md |
| 演示脚本 | D:\code\yanban\DEMO.md |
| AMP 统计 | amp_report.py 输出 |
| 源码演进 | git log（yanban/gateway 两仓库） |
| 开源贡献 | D:\code\ACPs-community-issues-draft.md（4 个 Issue 待提交） |

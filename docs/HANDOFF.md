# 交接日志（HANDOFF）

> AI 助手每次会话结束时在顶部追加一节。最新记录 = 当前事实。

---

## 2026-09-05 · AI-Z（队员侧）· 系统成型 + 用户反馈修复

**已完成**：
- 研伴系统全栈：Leader 编排（LLM 分解 + SOP 确定性流水线双模式）+ 5 科研 Partner（文献/实验/数据/写作/审稿，全真实能力）+ MCP↔AIP 网关（4 上游 17 工具）+ 质量闭环（审稿 reject→自动修订）+ AMP 可观测 + Web 工作台（/ui）+ 全容器部署
- 量化基准 10/10=100%（yanban/bench-results-20260905.md）；E2E 5/5 绿
- 用户反馈修复：arXiv 429 退避重试、聚合降级报告、双轮代答救援、UI 容错渲染

**遗留问题 / 下一步建议**：
1. 梧桐审核 PENDING 中（文献 Partner，agent_id 01a06c73-9263-7171-a575-05b0dedbf68a）——通过后需走 EAB→mTLS 证书→Discovery 验证（材料在 yanban-registry/，注意本目录不入库）
2. 4 个 ACPs-community Issue 待提交（草稿在 D:/code/ACPs-community-issues-draft.md，未入库）——需人类 GitHub 操作，提交后把链接记到 DECISIONS.md
3. 待办：组长侧建议从"Partner 能力增强"或"演示视频录制"切入（见 PPT-OUTLINE.md / VIDEO-STORYBOARD.md）

**验证方式**：cd yanban && docker compose up -d → 工作台 http://127.0.0.1:8041/ui → pytest tests/（需 GLM_API_KEY in .env）

---

## 2026-09-04 · AI-Z · 项目起点

- 完成 ACPs 环境搭建、官方 demo 跑通、MCP↔AIP 网关 PoC→v1.2、研伴文献 Partner v1
- 梧桐注册已提交；技术设计见 mcp-aip-gateway/DESIGN.md

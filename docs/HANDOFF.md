# 交接日志（HANDOFF）

> AI 助手每次会话结束时在顶部追加一节。最新记录 = 当前事实。

---

## 2026-09-05（下午）· AI-Z · Issue #5 完成：网关工具白/黑名单

**做了什么**（feature/gateway-whitelist，已合并 main）：
- registry.py：ServerSpec 新增 `include_tools`（白名单）/ `exclude_tools`（黑名单，优先级更高），探活刷新时应用过滤
- config.toml 演示：git 上游 exclude git_commit/git_reset——写操作工具对平台不可见（安全暴露面控制）
- 用途双关：安全（只读化）+ 规模治理（隐藏内部工具）

**怎么验证**：
```bash
cd mcp-aip-gateway && uv run python -c "
import sys, asyncio; sys.path.insert(0, '.')
from gateway.registry import ServerSpec, McpRegistry
# 见 docs 里单元测试——过滤逻辑离线可测"
```
实测：FakeSession 3 工具 exclude 1 个 → 上架 2 个。

**遗留 / 下一步**：
- 容器镜像需 rebuild 生效（git 上游白名单示例已进 config.toml）
- Issue #1/#2/#3 人类任务待认领

---

## 2026-09-05（傍晚）· AI-Z · Issue #5 部署收尾 + 全栈终验

**做了什么**：
- 白名单已在容器栈生效：git 上游 12→10 工具（git_commit/git_reset 下架，总工具 17→15）
- 容器栈全量重建（含最新 leader/literature/mcp-gateway 代码与 GLM key）
- 修复 yanban/.env 格式（裸值→GLM_API_KEY=xxx，compose 插值必需）——**队友注意：.env 不入库，格式必须带变量名**
- test_e2e 断言更新为多源格式（Crossref+arXiv）

**最终验证**：E2E 5/5 PASSED；容器 7 个 Up；网关 4 上游 15 工具（白名单生效）

**遗留 / 下一步**（全部人类任务）：
- #1 提上游 Issue / #2 录视频 / #3 报告初稿
- 梧桐审核 PENDING → APPROVED 后走证书流程（材料 yanban-registry/，不入库）

---

## 2026-09-05 · AI-Z · Issue #4 完成：文献检索多源化（Crossref + arXiv 并发）

**做了什么**（feature/semantic-scholar 分支，已合并 main）：
- 新增 `yanban/sources.py`：多源学术检索层。Crossref 为主力（无需 key、1.4 亿 DOI、含中文期刊、带被引数），arXiv 并行补充；单源失败不影响另一源（部分结果优于无结果）
- `literature_partner.py` 检索技能切到 `multi_source_search`，输出带"源:Crossref/arXiv"标注
- monorepo 内置 `ACPs-community/acps-sdk`（2.0M，队友 clone 即可跑，不再依赖仓库外路径）
- Semantic Scholar 评估结论：无 key 限流过紧（30s 内仍 429），列备用；申请 key 后可升主力（见 sources.py 头注释）

**怎么验证**：
```bash
cd yanban && uv sync && uv run python -c "import asyncio,sys;sys.path.insert(0,'.');from sources import multi_source_search;print(asyncio.run(multi_source_search('federated learning healthcare',6))[:300])"
```
实测：Crossref 返回被引 26 次的真实文献 + arXiv 并行补充。

**遗留 / 下一步**：
- ACS 的 skill description 可更新提及"多源检索"（等梧桐审核通过后一并 sync，避免重排队）
- Semantic Scholar API key 申请（免费）：https://www.semanticscholar.org/product/api#api-key-form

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

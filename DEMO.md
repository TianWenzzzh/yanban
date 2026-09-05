# 研伴系统 · 5 分钟演示脚本（对应比赛视频结构）

> 前置：`bash -c "cd D:/code/mcp-aip-gateway && uv run uvicorn gateway.partner:app --port 8021"`、
> `cd D:/code/yanban && uv run python run_all_partners.py`、
> `cd D:/code/yanban && GLM_API_KEY=<key> uv run uvicorn leader:app --port 8041` 全部在线。
> 验证：`curl http://127.0.0.1:8041/health` 与 `curl http://127.0.0.1:8021/health`。

## 0. 开场（30 秒）——痛点与定位

**讲稿**：研究生科研任务（查文献、做实验、写论文、审稿）要切换多个异构工具；
MCP 生态有上千工具但连不上国标 AIP 平台。研伴 = 基于 AIP 国标（GB/Z 185）的科研协作多智能体系统，
通过 MCP↔AIP 适配网关把全球 MCP 工具生态接入梧桐平台。

**镜头**：本页 + 架构图（DESIGN.md §3）。

## 1. 平台视角：多智能体在线与身份（45 秒）

```bash
curl http://127.0.0.1:8031/health   # 文献 Partner（AIC 身份码）
curl http://127.0.0.1:8021/acs      # 网关聚合 ACS：5 上游 19 技能（动态生成，宿主机模式）
```

**讲稿**：每个 Partner 都有 AIC 国标身份，聚合 ACS 通过梧桐官方 schema 校验，可被 Discovery 语义检索。

## 2. 单 Partner 能力演示（60 秒）

```bash
# 文献检索（真实 arXiv）+ 综述框架（GLM）
uv run python leader.py "检索 knowledge graph embedding 文献 2篇"
```

**讲稿**：注意它先 arXiv 真实检索，再由 GLM 基于真实结果生成综述提纲——不编造数据。

## 3. 核心创新：MCP↔AIP 网关（75 秒）

```bash
# AIP 任务直接调用官方 MCP 服务器工具（git 读取研伴仓库提交历史）
curl http://127.0.0.1:8021/health   # 5 上游在线：yanban/fetch/git/httpdemo/time
# 提交 {"tool":"git__git_log","arguments":{"repo_path":"D:/code/yanban"}} 到 8021/rpc
```

**讲稿**：MCP 工具**零改动**被翻译为 AIP Partner 技能；上游失联自动撤架、恢复自动上架。
工具生态再大，平台上只看到一个标准 AIP 智能体。

## 4. 灵魂交互：awaiting-input 反问闭环（60 秒）

```bash
# 给 review Partner 发一句短草稿 → 反问 → Leader/用户补全 → 完成
```

**讲稿**：这是 AIP 状态机 awaiting-input/continue 的正确用法——Partner 主动要参数，
而不是带着缺失参数瞎跑；Leader 具备代答与兜底能力。

## 5. 端到端编排：一句话科研任务（75 秒）

```bash
# POST http://localhost:8041/task {"query": "调研大模型多智能体协作研究现状，设计验证实验，并评审结论写作"}
# 轮询 GET /task/{id}
```

**讲稿**：Leader 把一句话分解为文献检索+实验设计+写作+审稿 4 个子任务**并发**执行，
跨智能体 RPC 数十次，聚合为结构化报告。基准测试 10 任务成功率 100%（bench-results-20260905.md）。

## 6. 可信与可观测（40 秒）

```bash
uv run python amp_report.py   # 心跳/调用量/耗时/成功率统计表
```

**讲稿**：基于 v2.2.0 AMP 能力，全部 Agent 心跳与访问审计落盘，支撑平台 Monitor 与审计回溯；
mTLS + AIC 身份绑定在平台接入态全程开启。

## 收尾（15 秒）

标准 × 平台 × 生态的交叉点：AIP 国标的首个 MCP 适配网关 + 首个科研多智能体编排系统。

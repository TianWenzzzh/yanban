# 研伴 Mesh：基于 AIP 国标的异构智能体动态发现与 MCP 工具生态可信协同平台

> 技术报告 v0.9（2026-09-12）｜ 定位口径：面向 GB/Z 185—2026 智能体互联标准的协议适配与可信协同实践
> 数据原则：全部量化数字引用实测文件（标注路径），不含估算与修饰；[待补] 处为 v5 终验后填充项

## 1. 作品概述

研伴 Mesh 是一套**双协议面、三传输上游**的智能体协同系统，由两个子系统集成：

- **万桥 WanBridge**（`~/code/mcp-aip-gateway`）：MCP↔AIP↔A2A 全协议互操作网关——把任意 MCP Server（stdio/streamable-http）与远端 A2A Agent 的能力零改动翻译为 AIP 国标 Partner；自身同时暴露 AIP 与 A2A 两个协议面（同一能力目录）。
- **研伴科研协作团队**（`~/code/yanban`）：Leader 编排器 + 5 科研 Partner（文献/实验/数据/写作/审稿）+ 梧桐 Discovery 动态发现 + 质量闭环（审→改→再审）。

科研场景只是验证载体：系统解决的是**协议割裂、静态注册、工具膨胀、协同无闭环、身份不可信**五个通用问题。

### 关键数字（唯一口径见 `输出/证据/量化指标统一口径_20260918.md`；实测日期 2026-09-18）
| 维度 | 数字 | 来源 |
|---|---|---|
| 万桥单测 | **192 passed**（6.28s） | `cd mcp-aip-gateway && uv run pytest tests/ -q` |
| 一致性套件 | **62 passed / 0 failed / 0 skipped** | `uv run python tests/conformance/run_conformance.py`（同日重生成 docs/conformance_report.md） |
| 互操作基准 | 12 任务×5 轮 60/60（2026-09-12），级联开销 +2~3ms | docs/bench_interop_results.md |
| 生态探针 | 12/12 PASS（协议形状，2026-09-12） | docs/probe_self_report.md |
| 研伴单测 | **34 passed / 5 deselected**（离线） | `cd yanban && uv run pytest tests/ -q` |
| 真实 GLM 端到端 | 文献检索/综述/审稿全链 | docs/quality_experiment*.json |

## 2. 需求分析

1. **异构协议割裂**：MCP 已成工具事实标准，A2A 被捐 Linux 基金会，国标 AIP 落地起步——三协议间无翻译层，工具生态进不了国标平台。
2. **静态注册脆弱**：Leader 写死 Partner 端口，平台 Discovery 形同虚设；上游失联即全家失败。
3. **工具膨胀**：聚合网关工具数增长后 LLM 误选率上升（行业公认痛点，RAG-MCP 路线）。
4. **协同无闭环**：多 Agent 流水线各环节产物不贯通、审稿不改稿、改稿不复审。
5. **身份不可信**：MCP 无身份验证、A2A 点对点无可信机制（国标宣讲材料点名问题）。

## 3. 技术方案

### 3.1 万桥：确定性协议翻译层（不做编排）
- 三传输上游统一治理：stdio / streamable-http / **a2a**（AgentCard 探活、失联撤架、指数退避自动重连）
- 技能弱契约如实声明（A2A 无 inputSchema 不编造参数表）
- 双面同进程：POST /rpc 说 AIP、POST / + well-known 说 A2A，能力同源
- A2A 任务接口完备：tasks/send|message/send、tasks/get、tasks/cancel（语义核实官方 a2a-sdk 1.1.2）、message/stream（SSE 三帧）+ tasks/resubscribe
- /tools/search：关键词 + GLM embedding-3 向量双模式（语义层降级关键词）
- AMP 全链审计：AIP 面与 A2A 面 NDJSON 独立落盘

### 3.2 研伴：三层发现 + 真 DAG 编排
- **三层端点解析**：梧桐 Discovery（ADP 协议，语义匹配+本地重排）→ 失败回落静态 partners.toml——动态发现与比赛演示兜底兼得（`yanban/discovery.py`）
- **DAG 执行器**：stage 依赖声明、拓扑序、上游产物注入下游（编号引用）、依赖失败传递式 skipped、成环退化并行
- **质量闭环三策略**：GA flash 重写 / GB 意见注入不重写 / GC 强模型重写（`quality_experiment_v2.py` 对照实验）
- **诚实四指标**：TaskCompletion / PartialCompletion / RPCSuccess / CapabilityCoverage（`metrics.py`）

### 3.3 可信身份（分模式）
- `YANBAN_IDENTITY_MODE=demo|trusted`（R21）：demo 保持开放（演示兜底），trusted 开启服务端身份绑定——peer AIC 来自 mTLS 客户端证书，伪造 senderId → **-32009 授权失败**，无证书 → **-32008 认证缺失**（错误码语义核实官方 SDK）
- 平台链（2026-09-18 已完成）：审核 **APPROVED**（平台处理时间 2026-09-06 17:41）→ 正式 AIC 读回 **`1.2.156.3088.1.BUPT.BNN2UD.FCVKF6.LNA1Y9.19KN`**（`acps-cli agent check`，agent_id `01a06c73-9263-7171-a575-05b0dedbf68a`）→ EAB + ACME 签发 **clientAuth / serverAuth 双证书**（Ed25519，有效期至 2026-11-06，`cert status` = **VALID**）→ 证书已落位 `yanban-registry/keyfiles/certs/` 并同步 `literature_partner.py::PARTNER_AIC` 与 ACS。待办：平台侧 AMQP inbox 的认证方式待平台方澄清（MQ Broker 不接受 Agent 证书作为登录凭据，见 `输出/证据/平台接入/E5_平台MQ探测/`）；若走 HTTPS JSONRPC 端点则需公网部署（serverAuth 证书已备好）

## 4. 项目实施（关键里程碑）

| 阶段 | 交付 | 证据 |
|---|---|---|
| 第一夜 | 研伴全家桶 5 Partner+Leader+网关，10 任务基准 | bench-results-*.md |
| 万桥之夜 | A2A 双向桥+一致性套件+互操作基准+白皮书 | 12 commits（06:48 中断后补课收官） |
| v3 闭环之夜 | A2A 上游接入注册表、任务接口、双面同进程、级联回环基准 n=5 | 晨报_2026-09-12_新机首夜 |
| v4 研伴 Mesh | 真发现、真 DAG、四指标、闭环实验 v1（含不利数据）、万桥流式 | 7 commits |
| v5 可信身份 | 身份模式化+拒绝测试、Discovery 真实联测、向量检索、实验 v2 | 见 PROGRESS_v5 |

## 5. 应用成效（量化）

- 级联回环：万桥级联一跳协议开销 **+2~3ms**（13-16ms vs 同轮直连 11-14ms）——翻译层不主导时延
- 互操作基准 v0.2：**60/60 全绿**（n=5，波动可复现）
- 断线恢复：上游挂→撤架→恢复→**自动上架无需重启**（指数退避 2-30s）
- 诚实四指标（bench-results-20260917.md，10 任务全链真实 GLM）：**Task Completion 90%（9/10）｜Partial Completion 100%｜RPC Success 90%（27/30）｜Capability Coverage 92%（12/13）**。工程价值注脚：首轮实测 Task Completion 曾为 0%（SDK 30s 硬编码超时+LLM 60s 超时两处系统性缺陷），被诚实指标体系当场揭穿，修复后 0%→90%——指标体系自身完成了一次实战校准
- 质量闭环对照实验（3 主题×2 repeats×6 策略，多维 rubric 评审）：**GD Best-of-2 选优 9.8 分（最低 8.8、零幻觉）> GC 强模型重写 9.2 > 单 Agent 8.1 > GA flash 重写 7.3 > 无闭环基线 4.9**——闭环增益 +4.9 分级且 Best-of-2 消除方差（docs/quality_experiment_v2.md，原始数据可复现）

## 6. 工程实录（踩坑与解决，答辩素材）

1. **基准当测谎仪**：互操作基准首轮炸出多上游启动竞态（全局 Event 被首个就绪上游放行）；后又有 `pytest | tail` 管道掩码退出码带病提交——红线 R11 因此设立
2. **SDK 契约与文档不符**：TaskCommand 注释称 taskId 可不填、服务端必查；AMP NDJSON 外层 body 包装；错误码 -32008/-32009 认证授权分离——全部以官方源码核实为准（R12 方法论）
3. **无代理环境降级链**：GitHub/DockerHub 被墙 → 阿里 PyPI 镜像取官方 SDK 源码定案协议语义；debian 源被墙 → 1panel 镜像源拉 pgvector 官方镜像
4. **反中断协议**：三夜连续冲刺零成果损失——晨报活文档+30 分钟存活戳+小步 commit；06:48 中断的收官由次夜补课完成

## 7. 产品体验工作台（2026-09-18 夜班新增）

- 定位：把展示层从单文件 ui.html 升级为工作台产品（`webui/`，Vite + React 18 + TypeScript strict + Tailwind）——对话式主入口 + 引导式三步任务下发 + DAG 流水线可视化 + 真实数据概览 + 双协议面演示；后端协议层与算法核心零改动，Leader 仅新增只读端点与 dist 静态托管
- 五页信息架构：**新任务**（Hero 引导 + 三步向导：研究主题 → 范围与约束（可跳过）→ 确认提交，引导语为前端常量，零新增 LLM 调用）、**任务记录**（localStorage 持久化，点击回看报告）、**数据概览**（四指标卡 / 质量闭环对照条形图 / rubric 五维 donut / 对抗样例表，全部数字经 Leader 只读端点 `/stats/bench`、`/stats/quality` 解析 bench-results-20260917.md 与 quality_experiment_data_v2.json 实时返回，页脚标注数据来源，零 mock）、**协议演示**（同一问题走 AIP 面 `/rpc` 与 A2A 面 AgentCard+tasks/send 左右并排，实测结果逐字一致，页脚引用 bench_interop D2 全回环语义；下挂 AMP 审计尾巴：logs/ NDJSON 最新 50 行的调用方/动作/耗时/结果码）、**设置**（identity mode 当前态 + partners.toml 端点表，只读）
- DAG 流水线面板：按 plan+subresults 渲染阶段卡（partner/状态徽章/耗时/RPC 次数/依赖/错误摘要），2.5s 轮询实时刷新；结束后渲染 quality_gate 轮次时间线（第 N 轮审稿判定 → 是否自动修订），配色语义对齐旧 badge（completed 绿/running 橙/failed 红/awaiting 紫）
- 单端口部署：`leader.py` 挂载 `webui/dist` 静态托管（8041/ 即新版工作台，/ui 旧版兜底保留）；`demo.sh` 一键演示（栈拉起 → 7 端点探活 → 自动提交 SOP 演示任务）
- 工程约束兑现：基线 192/62/34 改前改后不变；全部截图归档 `docs/screenshots/20260918/`

## 8. 总结与展望

- 已验证：四协议格局下的确定性翻译（国标×MCP×A2A）、动态发现+静态兜底的分层注册、真 DAG 产物贯通、四指标诚实评估、分模式可信身份
- 边界（诚实声明）：不做 LLM 编排（万桥）；流式粒度为任务级（上游为同步模型）；质量闭环的模型强度依赖（v1 实验如实记录）
- 展望：SSE 增量 token 流、gRPC 绑定、跨域转发链（ADP forwarder）、trusted 模式全链实装

---
*附：全部量化数据的生成脚本与原始 JSON 在两仓内，复现命令见各文件头部。*

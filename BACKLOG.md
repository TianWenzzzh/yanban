# 研伴共享任务表（三赛道唯一台账）

规则：

- 任何功能/优化/修复，**先在这里登记一行**，再动代码。一个功能只登记一次，用「影响赛道」标记它要落到哪些壳。
- 状态取值：`待认领 / 进行中 / 待验收 / 完成 / 冻结不修`。
- 「核心改动」指 `code/yanban` 里的改动；「壳改动」指同步到哪个壳或哪个平台配置。
- 完成标准 = `ops/verify_all.py` 全绿 + 证据列有可复核产物 + 受影响壳已同步或明确登记「不同步，理由」。
- 赛道代号：`core` 核心仓；`aic` 全球校园智能体互联决赛；`hw` 华为 ICT 赛题2（AgentArts）；`qoder` Qoder 高效创造力大赛（当前冻结）。

| ID | 功能/任务 | 影响赛道 | 核心改动 | 壳改动 | 测试 | 证据 | 状态 |
|---|---|---|---|---|---|---|---|
| B-001 | Phase 0 四棵脏树稳态冻结（提交+tag，不 reset 不 push） | core/aic/qoder | 是（freeze 提交） | finals/baseline/studyhack 各自 freeze 提交 | git status 全 0 | tag `freeze-phase0-20261201*` | 完成 |
| B-002 | 核心真相边界与同步/验收机制（本机制） | core | 是（ops/、合同测试、公共 API） | 无 | verify_all | docs/CORE_BOUNDARY.md | 完成 |
| B-003 | AgentArts MCP 服务公网部署（8043 + Caddy /mcp + Bearer） | hw | 否 | 杭州 ECS 新增独立容器 `yanban-agentarts-mcp`（`127.0.0.1:8043`，复用本地既有镜像 `yanban-leader:latest`，只读挂载当前核心树）+ Caddy **新站点块**；AIC 七服务与 ros1 站零改动（状态码改动前后逐条比对一致） | 8 门全绿含负控：health 200／无 token 401／错 token 401／握手 `yanban-evidence-tools` v0.1.0 protocol 2025-11-25／2 工具／真检索 count=5 含真 DOI／真引用 coverage=1.0／编造 `[99]` → true_gap=1 coverage=0.0；公网侧 `ssl_verify_result=0`（未用 `-k`） | `agentarts/deploy/RUNBOOK.md`；端点 `https://mcp.47.114.38.125.sslip.io/mcp`（LE 证书至 2027-03-01）；日志 `输出/_logs/{verify_mcp_public,caddy_route,recon_hz_ecs,probe_hz_deps,probe_image_compat}_20261201.log` | 完成（🔴 宿主机 2026-12-06 23:59 到期，续费是用户付款动作） |
| B-004 | AgentArts 控制台：MCP 服务 + 知识库 + 两条工作流 + 多智能体 + 部署 API | hw | 否 | AgentArts 平台配置 | 试运行截图 | `agentarts/deploy/CONSOLE_CHECKLIST.md`（MCP 字段值/两工具准确签名与陷阱/知识库 10 篇配比/两条工作流节点链与可粘提示词/路由提示词/发布认证/5 条平台未核实能力/试运行记录表）；控制台截图待补 | 进行中（清单就绪，待用户在华为云控制台执行） |
| B-005 | `/agentarts/chat` typed 包装 + Demo 页面 | hw | 是（agentarts/ 加法） | 8042 代理 | 代理测试 | 待补 | 待认领 |
| B-006 | AIC 决赛深度优化批次 1（互联取证/性能/答辩演示） | aic | 是 | sync 到 aic-finals | verify_all --full | 待补 | 待认领 |
| B-007 | AIC 12-11 冻结与彩排 | aic | 否 | release tag | verify_all --full | 待补 | 待认领 |
| B-008 | 华为 12-15 材料：信息表/设计文档/演示视频 | hw | 否 | 平台+文档 | 人工核对 | `agentarts/deploy/DESIGN_DOC.md`（12 节设计文档，全部读数为实测并标注出处，未实测项一律写「待补」）；`agentarts/deploy/CHAMPIONSHIP_PLAN.md`（v1.1：夺冠定位、官方规则与案例解码、政策立意、AgentArts 多智能体/工具流/两条工作流、HarmonyOS+BFF、30 用例四组对照、14 天冲刺、风险与评委问答；2026-12-02 官方详情页已核验初赛评分 **创新性 60%+应用价值 40%**、截止 **2026-12-15 18:00**、页面显示**报名已结束**；[模板 1](https://e.huawei.com/cn/talent/backplatform/#/download?fileId=16769&edocId=M3T1A82N1317412811624698043) 需华为账号登录；最高前置门＝核验本队 11-30 前报名且审核通过）；`agentarts/deploy/VIDEO_STORYBOARD.md`（4:40 八镜分镜，镜5/镜6 用已实测真读数，含录制纪律与 3 条如实披露的限制）；知识库语料 **10 篇已备齐**（`输出/hw_agentarts_20261201/kb_corpus/`，`sha256sum -c` 10/10 OK，合计 12,868,611 B）；**待补**：作品信息收集表（缺官方 Word 模板）、PPT、视频录制 | 进行中 |
| B-009 | Qoder 站点：初赛结果出来前保持冻结，只读证据 | qoder | 否 | 无 | 无 | freeze 审计文档 | 冻结不修 |
| B-010 | 私有远端备份：main fast-forward + finals/baseline 分支 + core/studyhack backup 分支/tag | core/aic/hw/qoder | 否 | 远端 `TianWenzzzh/yanban`（PRIVATE） | `git ls-remote` 10/10 命中 | `docs/CORE_BOUNDARY.md` 备份映射 | 完成 |
| B-011 | 🔴 杭州 ECS `47.114.38.125` 续费（2026-12-06 23:59 到期） | aic/hw | 否 | 阿里云实例 | 到期时间现读 | 报价 1 个月 61.52 元／1 年 308.07 元；`agentarts/deploy/RUNBOOK.md` 首要风险节；11-27 询价时有一笔未支付订单挡住配置变更（未取消） | 待用户付款（不续费则 8041 提交入口与 MCP 端点一起消失） |
| B-012 | 核验本队华为 ICT 已在规定截止前报名且审核通过 | hw | 否 | 华为 ICT 账号 | 官网报名状态截图 | 官方详情页 2026-12-02 显示「报名已结束」（报名截止字段 2026-11-30 23:59:59）；`agentarts/deploy/CHAMPIONSHIP_PLAN.md` 前置门 | 待用户在华为账号现读（登录态我无法代查） |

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
| B-003 | AgentArts MCP 服务公网部署（8043 + Caddy /mcp + Bearer） | hw | 否 | ECS 新增独立进程，不碰 8041 | 握手+401/400 实测 | 待部署后补 | 待认领（需用户授权部署） |
| B-004 | AgentArts 控制台：MCP 服务 + 知识库 + 两条工作流 + 多智能体 + 部署 API | hw | 否 | AgentArts 平台配置 | 试运行截图 | 控制台截图 | 待认领 |
| B-005 | `/agentarts/chat` typed 包装 + Demo 页面 | hw | 是（agentarts/ 加法） | 8042 代理 | 代理测试 | 待补 | 待认领 |
| B-006 | AIC 决赛深度优化批次 1（互联取证/性能/答辩演示） | aic | 是 | sync 到 aic-finals | verify_all --full | 待补 | 待认领 |
| B-007 | AIC 12-11 冻结与彩排 | aic | 否 | release tag | verify_all --full | 待补 | 待认领 |
| B-008 | 华为 12-15 材料：信息表/设计文档/演示视频 | hw | 否 | 平台+文档 | 人工核对 | 待补 | 待认领 |
| B-009 | Qoder 站点：初赛结果出来前保持冻结，只读证据 | qoder | 否 | 无 | 无 | freeze 审计文档 | 冻结不修 |

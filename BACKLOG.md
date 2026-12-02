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
| B-003 | AgentArts MCP 服务公网部署（8043 + Caddy /mcp + Bearer） | hw | 否 | 杭州 ECS 新增独立容器 `yanban-agentarts-mcp`（`127.0.0.1:8043`，复用本地既有镜像 `yanban-leader:latest`，只读挂载当前核心树）+ Caddy **新站点块**；AIC 七服务与 ros1 站零改动（状态码改动前后逐条比对一致） | 8 门全绿含负控：health 200／无 token 401／错 token 401／握手 `yanban-evidence-tools` v0.1.0 protocol 2025-11-25／2 工具／真检索 count=5 含真 DOI／真引用 coverage=1.0／编造 `[99]` → true_gap=1 coverage=0.0；公网侧 `ssl_verify_result=0`（未用 `-k`） | `agentarts/deploy/RUNBOOK.md`；端点 `https://mcp.47.114.38.125.sslip.io/mcp`（LE 证书至 2027-03-01）；日志 `输出/_logs/{verify_mcp_public,caddy_route,recon_hz_ecs,probe_hz_deps,probe_image_compat}_20261201.log` | 完成（宿主机续费见 B-011，已至 2027-01-06） |
| B-004 | AgentArts 控制台：MCP 服务 + 知识库 + 两条工作流 + 多智能体 + 部署 API | hw | 否 | AgentArts 平台配置 | 试运行截图 | `agentarts/deploy/CONSOLE_CHECKLIST.md`（MCP 字段值/两工具准确签名与陷阱/知识库 10 篇配比/两条工作流节点链与可粘提示词/路由提示词/发布认证/5 条平台未核实能力/试运行记录表）；控制台截图待补 | 进行中（清单就绪，待用户在华为云控制台执行） |
| B-005 | `/agentarts/chat` typed 包装 + Demo 页面 | hw | 是（agentarts/ 加法） | 8042 代理 | 代理测试 | 待补 | 待认领 |
| B-006 | AIC 决赛深度优化批次 1（互联取证/性能/答辩演示） | aic | 是 | sync 到 aic-finals | verify_all --full | `输出/决赛冲刺_20261125/11-决赛冲刺规划v2_20261202.md`（12-02 重排：线上/离线/生产机三面现读、11 天排期带判据、三级降级链、完成审计与已知限制）；互联取证与性能抽检仍未闭合 | 进行中 |
| B-007 | AIC 12-11 冻结与彩排 | aic | 否 | release tag | verify_all --full | 待补 | 待认领 |
| B-008 | 华为 12-15 材料：信息表/设计文档/演示视频 | hw | 否 | 平台+文档 | 人工核对 | `agentarts/deploy/DESIGN_DOC.md`（12 节设计文档，全部读数为实测并标注出处，未实测项一律写「待补」）；`agentarts/deploy/CHAMPIONSHIP_PLAN.md`（v1.1：夺冠定位、官方规则与案例解码、政策立意、AgentArts 多智能体/工具流/两条工作流、HarmonyOS+BFF、30 用例四组对照、14 天冲刺、风险与评委问答；2026-12-02 官方详情页已核验初赛评分 **创新性 60%+应用价值 40%**、截止 **2026-12-15 18:00**、页面显示**报名已结束**；[模板 1](https://e.huawei.com/cn/talent/backplatform/#/download?fileId=16769&edocId=M3T1A82N1317412811624698043) 需华为账号登录；最高前置门＝核验本队 11-30 前报名且审核通过）；`agentarts/deploy/VIDEO_STORYBOARD.md`（4:40 八镜分镜，镜5/镜6 用已实测真读数，含录制纪律与 3 条如实披露的限制）；知识库语料 **10 篇已备齐**（`输出/hw_agentarts_20261201/kb_corpus/`，`sha256sum -c` 10/10 OK，合计 12,868,611 B）；**待补**：作品信息收集表（缺官方 Word 模板）、PPT、视频录制 | 进行中 |
| B-009 | Qoder 站点：初赛结果出来前保持冻结，只读证据 | qoder | 否 | 无 | 无 | freeze 审计文档 | 冻结不修 |
| B-010 | 私有远端备份：main fast-forward + finals/baseline 分支 + core/studyhack backup 分支/tag | core/aic/hw/qoder | 否 | 远端 `TianWenzzzh/yanban`（PRIVATE） | `git ls-remote` 10/10 命中 | `docs/CORE_BOUNDARY.md` 备份映射 | 完成 |
| B-011 | 杭州 ECS `47.114.38.125` 到期与续费 | aic/hw | 否 | 阿里云实例 | 到期时间现读 | 2026-11-27T04:10Z 控制台现读：`renewalCompleted: true`，到期 **2027-01-06T23:59:59+08:00**，覆盖 12-13 决赛与 12-15 华为截止（`输出/决赛冲刺_20261125/candidate-acceptance-v2/ecs-expiry-after-renewal-20261127.json`）；报价与续费前读数在同目录 `ecs-expiry-20261127.json`／`ecs-cost-decision-20261127.json` | 完成（🔴 遗留：到期时间只在 11-27 现读过一次，上场前须再用控制台核一次；本会话无浏览器通道，代读不了） |
| B-012 | 核验本队华为 ICT 已在规定截止前报名且审核通过 | hw | 否 | 华为 ICT 账号 | 官网报名状态截图 | 官方详情页 2026-12-02 显示「报名已结束」（报名截止字段 2026-11-30 23:59:59）；`agentarts/deploy/CHAMPIONSHIP_PLAN.md` 前置门 | 待用户在华为账号现读（登录态我无法代查） |
| B-013 | 暗色主题下示例页与协议页残留一整片浅色画布（slate 色族不进 CSS 变量） | aic | 否（改动落在 finals 分支 `yanban/webui`） | 需重打云包并部署 8041，入口资产由 `index-CE2jW692.js` 变 `index-Desvf6M3.js` | `finals_browser.cjs` 新增 `assertDarkCanvas`：植入前 sample@1366/protocol@1366 判红并点名 `bg-slate-50`，修复后 8 模式×2 视口全绿 | finals 提交 `537cc02`；红绿留证 `输出/决赛冲刺_20261125/candidate-acceptance-v2/dark-canvas-fix/` | 待上线（用户 12-02 定：与 12-05 之后那次生产写入合并，12-11 前完成即可；这段窗口无评委看 AIC 站，Qoder 版正在评审期只读不动） |
| B-014 | 离线演示包与线上构建同源刷新（v3） | aic | 否 | 交付 ZIP + 现场降级链 | `verify_offline_v3.py` 16 门：88 条目逐字节、83 个 assets 全回读、三路由渲染去重 3/3、黑洞代理对照真开火、只绑 127.0.0.1 | `yanban-aic-offline-v3.zip` 1,658,584 B／sha `1532c467…`；`candidate-acceptance-v2/offline-archive-v3.json`；`offline-v3/report.json` | 完成（B-013 上线后须重打 v4，否则包与线上不同源） |
| B-015 | 离线示例「核对日期」回到今天，并把页面与导出两处抄本并成一个常量 | aic | 否（finals 分支 `webui/src`） | 随 B-013 一起上线 | 构建产物含 `finalsSample` 新串；`finals_browser.cjs sample` rc=0；dump-dom 现读渲染文本 = 「离线示例 · 2026-12-02 核对」 | finals 提交 `4c49852`；核对方法：两条 arXiv abs 页 `citation_title` 与正文引句逐字命中、license 链接均为 `licenses/by/4.0/` | 待上线 |
| B-016 | 核心仓暗色仍是整页 `filter: invert` 反相，finals 已换成语义色板；两边各修各的会越漂越远 | core/aic | 是（webui 色板架构 + 7 页） | 各壳 webui | 先照 `assertDarkCanvas` 补一条「覆盖范围」门，再谈迁移 | core `webui/src/index.css:166` 的 `filter: invert(0.94) hue-rotate(180deg)` 与其上方注释；finals `webui/tailwind.config.js` 已接 `--gray-*` | 待认领（不阻塞 12-13，属核心线） |
| B-017 | 暗色语义色管辖面补齐 + 答辩模式删手写 `dark:` 变体 + 可点尺寸到 44px | aic | 否（finals 分支 `webui`） | 随 B-013 一起上线 | 常驻门 `tests2/test_dark_palette_coverage.py`（普查非空 + 差集判红）；UX 仪器 `webui/fixtures/finals_ux_audit.cjs` 10 个组合对比度不达 AA 0 处、<24px 0 处（现网基线是 12 处、最低 1.22） | finals 提交 `8de83e4`；读数与截图 `candidate-acceptance-v2/dark-canvas-fix/ux-audit-{LIVE-before,LOCAL-after}.json`、`yb_defense_390_red.png` | 待上线 |

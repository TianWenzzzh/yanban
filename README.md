# 研伴 · 科研协作智能体团队

2026 第八届全球校园人工智能算法精英大赛「智能体互联」算法主题赛参赛作品。
基于 AIP 国标（GB/Z 185 / ACPs v2.2.0）的科研协作多智能体系统 + 自研 MCP↔AIP 协议适配网关（万桥 WanBridge）。

## 仓库导航（新会话/AI 必读顺序）

1. [docs/HANDOFF.md](docs/HANDOFF.md) — **交接日志：当前进度与下一步（最新一节）**
2. [docs/DECISIONS.md](docs/DECISIONS.md) — 已定决策与架构红线
3. [docs/TEAM-WORKFLOW.md](docs/TEAM-WORKFLOW.md) — 人机协作协议
4. [docs/CALL_GUIDE.md](docs/CALL_GUIDE.md) — **对外调用指引（把「研伴」调起来；含「次数怎么被平台数到」）**
5. [yanban/](yanban/README.md) — 系统主体（Leader/Partner/质量闭环/工作台/测试/基准）
6. [mcp-aip-gateway/DESIGN.md](mcp-aip-gateway/DESIGN.md) — 网关设计与验证报告
7. [docs/competition/PPT素材包_20261024/00_先读我_给PPT队友.md](docs/competition/PPT素材包_20261024/00_先读我_给PPT队友.md) — **答辩 PPT 素材包（17 页文案/讲稿、11 张架构图、截图、官方要求与评分对照）**

## 快速启动（一键部署）

```bash
cd yanban
cp .env.example .env      # 填入真实 GLM_API_KEY
bash deploy.sh            # 构建并拉起 7 服务 + 健康探活
# 工作台: http://localhost:8041/   网关 A2A 面: http://localhost:8021/
```

## 测试基线（2026-10-07 实测）

| 套件 | 结果 |
|---|---|
| yanban pytest（G1 全量，从仓根跑） | **860 passed / 5 deselected / 2 xfailed**（RC=0；权威行现读 `yanban/docs/RUNTIME_STATE.md` 的 `^G1 pytest=`） |
| 业务验收（外部视角打线上登记入口） | `AC_RC=0`：走真实检索、三篇各自可核验（逐颗回 Crossref 比题名/年份/作者 `AC_RC=0`）、无综述模板、缺主题才追问、mTLS 面同答、逐发落账 |
| 上报器（接心跳改造后） | 离线自测六格 `SHIPSELF＝OK` ＋ 6 枚植入 `PLANT_RC=0`；生产机 `SHIP_RC=0`／部署后 `VERIFY_RC=0`；平台侧读回 `HB2RC=0` |
| 检索尺子（英译＋相关性＋去重＋条数裁剪） | 8 条用例 ＋ 5 枚植入 `PLANT_RC=0`（等价改写不红、还原逐字相等） |
| mcp-aip-gateway pytest | **192 passed**（2026-09-18 实测） |
| AIP 国标一致性套件 | **62 passed / 0 failed**（2026-09-18 实测） |
| 生态探针 / 互操作基准 | 12/12 PASS、12 任务 × 5 轮 = 60/60（2026-09-12），级联开销 +2~3ms |

## 比赛关键日期与平台进度

- 初赛截止 **2026-10-15 20:00**（技术报告 PDF ≤10M + 视频 3-5min + 答辩PPT + 佐证材料 + 代码网盘链接）
- 梧桐平台接入 = 一票否决项。**当前进度（2026-10-07）**：
  - 在册记录已是 **1.5.1** ／ AIC `1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO`／入口
    `https://47.95.252.83:8443/rpc`（IP 形式＋mTLS；域名形状 `…sslip.io` 的 SNI 被链路重置，已实测证伪）。
    平台规则实测：**每次审批通过都授予全新 AIC**（客户端不能自选、已通过不可改）⇒ 运行身份/卡/证书必须一起迁。
  - 线上运行身份、智能体卡、服务端账本 callee 三处已现读对齐 …1DHO；MQ/群组身份仍是 `…05BB`（平台卡收件箱冻结值）。
  - **「被调用次数」已闭环并有真实外部调用方**：上报管道（Kafka `wt.ioa.pub:19092`）＋自调回路常驻，
    24h 窗口现读 caller/callee 榜有数；外部团队 `…EZTK03.RZFXLE.0RMY` 已打进 16 发全 200 并逐发落账。
  - 心跳上报已接：`amp.heartbeat` 平台侧读回证实在册那颗在主题内（LogAppendTime，DLQ 未增长）。
  - ✅ 2026-10-07 14:2x 证书这一格已闭：`ops/migrate_r309_identity.py` M0—M7 全过（`MIGRATE_RC=0`），
    现在**在册卡 / 运行身份 / 证书身份三者逐字一致**（三臂复验：照 …1DHO 卡 SDK 默认档 `REACHED_PROTOCOL`，
    把 expected 换成旧那颗必须 BLOCKED＝分辨力负控）；1.5.0 那张死路卡已按拍板删除（`DELETE_RC=0`）。
  - 对外怎么调、「次数怎么被平台数到」：见 [docs/CALL_GUIDE.md](docs/CALL_GUIDE.md)；全线时间线与后续方向见 HANDOFF 最新节。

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

## 快速启动（一键部署）

```bash
cd yanban
cp .env.example .env      # 填入真实 GLM_API_KEY
bash deploy.sh            # 构建并拉起 7 服务 + 健康探活
# 工作台: http://localhost:8041/   网关 A2A 面: http://localhost:8021/
```

## 测试基线

| 套件 | 结果 |
|---|---|
| yanban pytest | **832 passed / 5 deselected / 2 xfailed（采集 834，2026-10-06）**；权威行现读 `yanban/docs/RUNTIME_STATE.md` 的 `^G1 pytest=` |
| 平台侧端到端（2026-10-06 实测） | 照 [docs/CALL_GUIDE.md](docs/CALL_GUIDE.md) 的地址实调：默认档 SDK 全链通（mTLS 身份断言过、协议层应答）；被调用计数在平台排行榜上**实测出现并持续增长**（单侧不计入，双侧配对口径） |
| mcp-aip-gateway pytest | **192 passed**（2026-09-18 实测） |
| AIP 国标一致性套件 | **62 passed / 0 failed**（2026-09-18 实测） |
| 生态探针 | 12/12 PASS（2026-09-12） |
| 互操作基准 | 12 任务 × 5 轮 = 60/60（2026-09-12），级联开销 +2~3ms |

## 比赛关键日期与平台进度

- 初赛截止 **2026-10-15 20:00**（技术报告 PDF ≤10M + 视频 3-5min + 答辩PPT + 佐证材料 + 代码网盘链接）
- 梧桐平台接入 = 一票否决项。**当前进度（2026-10-06 晚）**：
  - 注册—重登记闭环完成：1.5.0 版登记卡已通过；**平台在审批时给新版本授予新 AIC**（客户端不能自选、已通过不可改）——
    现役身份 `yanban-literature` ／ AIC `1.2.156.3088.1.BUPT.BNN2UD.B3AOPA.DZGBZX.1022`／
    mTLS 入口 `https://47.95.252.83.sslip.io:8443/rpc`（生产机＝同学名下 2GiB 轻量机，非 80/443 对外可达）。
  - **「被调用次数」已闭环**：外部 Agent 的 AMP 上报管道（Kafka `wt.ioa.pub:19092`）＋ 自调回路已在生产机上常驻；
    平台排行榜上我们的计数实测出现并持续增长（口径：access 日志按 `correlationId` 双侧配对，见平台 docs.html）。
  - 对外怎么调、「次数怎么被平台数到」：见 [docs/CALL_GUIDE.md](docs/CALL_GUIDE.md)；全线时间线与后续方向见 HANDOFF 最新节。

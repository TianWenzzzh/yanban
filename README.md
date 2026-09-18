# 研伴 · 科研协作智能体团队

2026 第八届全球校园人工智能算法精英大赛「智能体互联」算法主题赛参赛作品。
基于 AIP 国标（GB/Z 185 / ACPs v2.2.0）的科研协作多智能体系统 + 自研 MCP↔AIP 协议适配网关（万桥 WanBridge）。

## 仓库导航（新会话/AI 必读顺序）

1. [docs/HANDOFF.md](docs/HANDOFF.md) — **交接日志：当前进度与下一步（最新一节）**
2. [docs/DECISIONS.md](docs/DECISIONS.md) — 已定决策与架构红线
3. [docs/TEAM-WORKFLOW.md](docs/TEAM-WORKFLOW.md) — 人机协作协议
4. [yanban/](yanban/README.md) — 系统主体（Leader/Partner/质量闭环/工作台/测试/基准）
5. [mcp-aip-gateway/DESIGN.md](mcp-aip-gateway/DESIGN.md) — 网关设计与验证报告

## 快速启动（一键部署）

```bash
cd yanban
cp .env.example .env      # 填入真实 GLM_API_KEY
bash deploy.sh            # 构建并拉起 7 服务 + 健康探活
# 工作台: http://localhost:8041/   网关 A2A 面: http://localhost:8021/
```

## 测试基线（2026-09-18 实测）

| 套件 | 结果 |
|---|---|
| mcp-aip-gateway pytest | **192 passed** |
| AIP 国标一致性套件 | **62 passed / 0 failed** |
| yanban pytest | **34 passed / 5 deselected** |
| 生态探针 | 12/12 PASS（2026-09-12） |
| 互操作基准 | 12 任务 × 5 轮 = 60/60（2026-09-12），级联开销 +2~3ms |

## 比赛关键日期与平台进度

- 初赛截止 **2026-10-15 20:00**（技术报告 PDF ≤10M + 视频 3-5min + 答辩PPT + 佐证材料 + 代码网盘链接）
- 梧桐平台接入 = 一票否决项。**当前进度**：注册 **APPROVED**（2026-09-06 17:41）→ 正式 AIC 读回（`1.2.156.3088.1.BUPT.BNN2UD.FCVKF6.LNA1Y9.19KN`）→ mTLS 双证书签发（clientAuth/serverAuth，`cert status` = VALID，有效期至 2026-11-06）。待办：AMQP inbox 认证方式待平台方澄清（详见 HANDOFF 最新节）。

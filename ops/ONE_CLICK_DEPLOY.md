# 一键部署说明 —— 研伴（智能体互联赛题）

**包名**：`AIC-2026-69822219-智能体互联-研伴`
**适用**：源码包 `AIC-2026-69822219-智能体互联-研伴-源代码.zip` 解压后的目录

---

## 0. 前置条件

| 项 | 要求 |
|---|---|
| Docker | 24+，`docker compose` v2（`docker compose version` 可验） |
| Docker Compose | 已在 `yanban/docker-compose.yml` 中定义 7 个服务，无需另写 |
| Python（可选） | 3.11+，仅在不用容器直跑时需要 |
| 智谱 GLM API Key | **必填**，免费档 `glm-4-flash` 即可跑通全流程 |
| 网络 | 需能访问 `open.bigmodel.cn`（GLM）、`export.arxiv.org`（文献检索）、`wt.ioa.pub`（梧桐平台） |

---

## 1. 解压与进入目录

```bash
unzip AIC-2026-69822219-智能体互联-研伴-源代码.zip
cd AIC-2026-69822219-智能体互联-研伴-源代码
```

包内三块：`yanban/`（研伴本体）、`mcp-aip-gateway/`（MCP↔AIP 网关）、`acps-sdk/`（上游 SDK）。

---

## 2. 配置密钥（**唯一必填项**）

```bash
cd yanban
cp .env.example .env
# 编辑 .env，填入 GLM_API_KEY
```

`.env.example` 里只有一个必填项：

| 变量 | 必填 | 说明 |
|---|---|---|
| `GLM_API_KEY` | ✅ | 智谱 AI API Key（<https://open.bigmodel.cn/> 获取）。用于 Leader 任务分解/聚合、文献综述生成、实验方案生成、网关向量检索 |
| `GLM_BASE_URL` | — | 默认 `https://open.bigmodel.cn/api/paas/v4` |
| `GLM_MODEL` | — | 默认 `glm-4-flash`（免费档） |
| `YANBAN_IDENTITY_MODE` | — | `demo`（默认，外部调用方无需证书）／`trusted`（服务端校验 peer mTLS 证书，平台正式接入时用） |

> 🔴 **安全提醒**：`.env` 含真实密钥，已被 `.gitignore` 与打包脚本硬排除，**严禁提交或外发**。
> 本源码包内只有 `.env.example` 占位模板。

---

## 3. 启动（容器，推荐）

```bash
cd yanban
GLM_API_KEY=<你的key> docker compose up -d
```

`docker-compose.yml` 已定义全部服务：

| 服务 | 端口 | 说明 |
|---|---|---|
| `mcp-gateway` | 8021 | MCP↔AIP 协议适配网关（聚合 4 个上游 MCP Server 的 17 个工具） |
| `literature` | 8031 | 文献检索 Partner（arXiv 真实检索 + GLM 综述框架） |
| `experiment` | 8032 | 实验设计 Partner |
| `analysis` | 8033 | 数据分析 Partner（纯 Python 真实统计） |
| `writing` | 8034 | 论文写作 Partner |
| `review` | 8035 | 模拟审稿 Partner（三审稿人 + Meta 结论） |
| `leader` | 8041 | 研伴 Leader（任务分解 → 并发编排 → 聚合报告），同时托管工作台 UI |

构建镜像需要 `yanban/Dockerfile.partner`（`context: ..`，即包根目录）。

---

## 4. 验证

```bash
# 4.1 探活
for p in 8021 8031 8032 8033 8034 8035 8041; do
  echo -n "port $p -> "; curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:$p/health
done

# 4.2 主题抽取体检（33 条用例：槽位/口语/英文/长句/负例）
#     脚本已随包放在 yanban/topic_health_check.py，开箱即跑（只用包内自带 SDK）
cd yanban && PYTHONPATH=../acps-sdk python topic_health_check.py
# 期望：PASS 33/33

# 4.3 提交一个真实任务
curl -X POST http://localhost:8041/task -H "Content-Type: application/json" \
  -d '{"query": "检索 multi-agent 文献 2篇，并写一段相关工作"}'
# 轮询结果
curl http://localhost:8041/task/<task_id>
```

---

## 5. 不用容器直跑（可选）

```bash
# 5.1 依赖
pip install -e ../acps-sdk
pip install fastapi uvicorn httpx

# 5.2 起 5 个 Partner
cd yanban && python run_all_partners.py

# 5.3 起网关（另开终端）
cd ../mcp-aip-gateway && uvicorn gateway.partner:app --port 8021

# 5.4 起 Leader（另开终端）
cd ../yanban && uvicorn leader:app --port 8041
```

---

## 6. 工作台 UI

```bash
cd yanban/webui
npm install
npm run build          # 构建产物由 Leader 单端口托管
cd .. && uvicorn leader:app --port 8041
# 浏览器打开 http://localhost:8041/
```

开发模式（:8090，`/task` 等接口代理到 8041）：

```bash
cd yanban/webui && npm run dev
```

一键演示（拉起整栈 + 探活 + 自动提交演示任务）：

```bash
cd yanban && bash demo.sh
```

---

## 7. 接入梧桐智能体互联平台

本作品已在梧桐平台（`https://wt.ioa.pub/`）完成注册与在册验证。

| 项 | 值 |
|---|---|
| 智能体名称 | 研伴 · 文献检索智能体 |
| AIC | `1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO` |
| 对外端点 | `https://<公网IP>:8443/rpc`（HTTPS + mTLS，平台要求） |
| ACS 智能体卡 | `yanban/acs/acs-literature.json`（另含 analysis / experiment / writing / review 四张） |

平台侧卡片由 `yanban/gen_acs.py` 生成，并用官方 schema 校验（见 `mcp-aip-gateway/tests/conformance/`）。

**身份模式**：平台正式接入时把 `YANBAN_IDENTITY_MODE=trusted`，
由服务端校验 peer mTLS 证书链（证书 SAN 为 `URI:acps://<AIC>`，需加载 Agent CA 信任链）。
本地联调用默认的 `demo` 模式即可。

---

## 8. 常见问题

| 现象 | 原因与处理 |
|---|---|
| `GLM_API_KEY` 相关报错 | 没配或填错。`cp .env.example .env` 后填入；容器方式用 `GLM_API_KEY=<key> docker compose up -d` |
| 镜像构建慢/失败 | 构建需拉 Python 依赖，国内网络建议配置镜像源；也可改用第 5 节直跑方式 |
| 文献检索无结果 | 需能访问 `export.arxiv.org`；检查出网代理 |
| 端口被占用 | `docker compose ps` 看占用；改 `docker-compose.yml` 里对应端口映射 |
| 平台调用报身份不匹配 | `YANBAN_IDENTITY_MODE` 与平台接入方式不一致；平台侧需 `trusted` |
| 主题抽取返回「请补充研究主题」 | 该说法不在规则通道覆盖范围时**故意反问**（宁缺毋造）。可跑 `ops/topic_health_check.py` 看当前覆盖的 33 种形状 |

---

## 9. 目录索引

```
yanban/                        研伴本体（原创，MIT）
├── leader.py                  Leader 编排入口
├── orchestrator.py            任务分解 / 并发编排 / 聚合
├── literature_partner.py      文献检索 Partner（主题抽取核心）
├── partner_*.py               其余 Partner
├── companion/                 认知层（意图抽取 / 对话 / 报告 / 评审）
├── sources.py                 检索层（arXiv / Crossref / GLM 综述）
├── partner_base.py            AIP 任务接入基类
├── identity_mode.py           身份绑定（demo / trusted）
├── llm.py                     GLM 统一封装（重试 / JSON 模式）
├── gen_acs.py                 ACS 智能体卡生成 + schema 校验
├── acs/                       5 份在册智能体卡
├── docker-compose.yml         7 服务编排
├── Dockerfile.partner         Partner 镜像
├── webui/                     工作台前端（Vite + React 18 + TS strict）
├── tests/ tests2/             测试（含 33 条主题抽取体检用例）
└── .env.example               环境变量模板（无真实密钥）

mcp-aip-gateway/               MCP↔AIP 协议适配网关（MIT）
acps-sdk/                      AIP-PUB / ACPs-community v2.2.0 上游 SDK（木兰宽松 v2，原样未改）
```

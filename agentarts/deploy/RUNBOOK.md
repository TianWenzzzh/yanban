# B-003 AgentArts MCP 公网部署 —— 竣工记录与运维手册

**状态：已部署并验证通过（2026-12-01）**
**公网端点：`https://mcp.47.114.38.125.sslip.io/mcp`**

---

## 宿主机到期状态：已续费至 2027-01-06（2026-12-02 更正本节）

| 项 | 值 | 来源 |
|---|---|---|
| 实例 | `i-bp10svpd97wyvyj2vwt8`（杭州，2C4G，`ecs.e-c1m2.large`，包年包月） | 控制台只读快照 `输出/决赛冲刺_20261125/candidate-acceptance-v2/ecs-expiry-20261127.json` |
| 续费前到期 | 2026-12-06T23:59:59+08:00（`renewalCompleted: false`） | 同上，**该读数已被下行取代** |
| 续费后到期 | **2027-01-06T23:59:59+08:00**，`renewalCompleted: true`，覆盖 12-13 决赛与 12-15 华为截止 | 同目录 `ecs-expiry-after-renewal-20261127.json`（2026-11-27T04:10Z 控制台现读） |
| 续费报价 | 1 个月 61.52 元／1 年 308.07 元（券后，折合 45.12/月） | `ecs-cost-decision-20261127.json` |

> 本节原文写的是"12-06 到期、不续费则服务消失"，那是 11-27 03:38 之前的旧读数被当成现状。
> 本仓 2026-12-01 部署时只读了 `ecs-expiry-20261127.json`，没读同目录的续费后快照，因此结论过期。

**遗留动作**：付款已完成，但到期时间只在 11-27 现读过一次。12-13 上场前用阿里云控制台再核一次
（本会话无浏览器通道，无法代读），并把 `expiresAt` 抄进决赛检查表。

---

## 一、竣工实况（as-built，全部实测）

### 宿主机
| 项 | 实测值 |
|---|---|
| 主机 | `47.114.38.125` / hostname `iZ97wyvyj2vwt8Z` |
| 系统 | Ubuntu 22.04.5 LTS，kernel 5.15.0-190-generic |
| Docker | server **29.8.1**；**dockerhub 不可达**（TCP 443 探测失败）→ 只能用本地镜像 |
| PyPI | `pypi.org` **不可达**；`http://mirrors.cloud.aliyuncs.com/pypi/simple/` **可达（0.034s，内网免流量）** |
| 部署前资源 | Mem 3623MiB / available 959MiB / swap 用 97MiB；磁盘 40G 用 28G 余 10G(74%)；load 0.05 |
| 文献源出网 | crossref **200**(2.6s)、arxiv **301**(0.7s)、openalex **200**(2.2s)、**semscholar 429**（公共 API 限流，预期） |

### 本服务
| 项 | 值 |
|---|---|
| 容器名 | `yanban-agentarts-mcp`（label `track=hw-agentarts`） |
| 镜像 | **`yanban-leader:latest`**（本地既有镜像，Python 3.14.10，**mcp 2.3.0 已内置**）→ 无需 build、无需 pull、无需 pip |
| 代码 | `/opt/yanban-agentarts/core` **只读**挂载到容器 `/app`，覆盖镜像内 11-26 的旧快照 |
| 上传包 | `yb_core_for_mcp.tar.gz`，116 条目 / 2,300,356 B / sha256 `fcf015ce802407952ff0c365123f3b0a416a58a3c0a6c30857fb21a42d8f5a79`（本地与远端逐字一致） |
| 端口 | `-p 127.0.0.1:8043:8043` → **只对宿主 loopback 开放，公网唯一入口是 Caddy 443** |
| 资源限额 | `--memory 320m --memory-swap 384m --cpus 0.5`（给 AIC 生产留余量） |
| 重启策略 | `--restart unless-stopped`，`--no-healthcheck`（镜像自带 healthcheck 与本服务无关） |
| 环境变量 | `/opt/yanban-agentarts/mcp.env`，权限 **600**；`HOST=0.0.0.0`（容器内必须）`PORT=8043` `PATH=/mcp` `JSON=0` `STATELESS=0` |
| Token | 在服务器上用 `openssl rand -hex 32` 生成后直接写入 mcp.env，**从未经聊天/日志/stdout**。需要时自己 SSH 执行 `cat /opt/yanban-agentarts/mcp.env` |

> 为什么容器内 `HOST=0.0.0.0` 而不是 `127.0.0.1`：`mcp_server.py:93` 的守卫要求"非本机 host 必须有 token"，
> 而 `streamable_http_app(host=...)` 在 host 为 loopback 时会自动开启 DNS-rebinding 防护
> （`allowed_hosts=["127.0.0.1:*","localhost:*","[::1]:*"]`），那会**拒掉 Caddy 透传的
> `Host: mcp.47.114.38.125.sslip.io`**。所以必须用 `0.0.0.0`，并由 docker 的 `-p 127.0.0.1:...` 保证不对外。

### Caddy
| 项 | 值 |
|---|---|
| 容器 | `caddy-https`（`caddy:2`，**host 网络**，已 Up 8 周），版本 **v2.11.4** |
| 配置文件 | 宿主 `/opt/caddy/Caddyfile` → 容器 `/etc/caddy/Caddyfile` |
| 改动方式 | **只追加一个新站点块**，`47.114.38.125.sslip.io`（AIC 的 AIP mTLS 端点）与 `ros1.…` 两个既有块**一字未动** |
| 备份 | `/opt/caddy/Caddyfile.bak-20261201T153557Z` |
| 新块内容 | `Caddyfile.mcp.snippet`：`reverse_proxy 127.0.0.1:8043 { flush_interval -1 }` + gzip + 安全头 + 访问日志 `/config/mcp-access.log`（10MiB×3 轮转） |
| `flush_interval -1` 依据 | 同一份 Caddyfile 里 dashscope SSE 反代已在用这个写法 → 不是凭记忆写的 |
| 证书 | **Let's Encrypt**，`CN=mcp.47.114.38.125.sslip.io`，notBefore `Dec 1 14:37:37 2026 GMT`，notAfter **`Mar 1 14:37:36 2027 GMT`** |
| DNS | `mcp.47.114.38.125.sslip.io` → `47.114.38.125`（服务器上 `getent` 实测） |

---

## 二、验收证据（8/8 全绿，含负控）

跑法：服务器上用同一镜像起临时容器，`--network host --add-host mcp.…:127.0.0.1`，token 由 `--env-file` 注入（不打印）。
探针：[`verify_mcp_probe.py`](verify_mcp_probe.py)；日志：`输出/_logs/verify_mcp_public_20261201.log`

| 门 | 判定 | 实测读数 |
|---|---|---|
| 1 | `GET /health` 免鉴权 200 | `{"status":"ok","service":"yanban-agentarts-mcp"}` |
| 2 | `POST /mcp` 无 token → 401 | 401 |
| 3 | `POST /mcp` 错 token → 401 | 401 |
| 4 | initialize 握手 + serverInfo | `name=yanban-evidence-tools version=0.1.0 protocol=2025-11-25` |
| 5 | `tools/list` 恰好两个 | `['ground_claims','search_literature']` |
| 6 | 真实文献检索 | `count=5`，含真 DOI：`10.18653/v1/2025.findings-emnlp.335`、`10.48550/arxiv.2411.00053`、`10.48550/arxiv.2604.17148` 等，`oa=True` |
| 7 | 真引用被正确接地 | `cited=1 grounded=1 coverage=1.0 true_gap=0 misnumbered=0` |
| 8 | **负控**：编造的 `[99]` 必须被判出 | `cited=1 grounded=0 true_gap=1 coverage=0.0` |

**gate8 是这把尺子的分辨力证明**：如果它也 PASS 成 `grounded=1`，说明工具在盖章而非核对，前 7 门全绿也没有意义。

### 公网侧独立验证（从本机 Windows 直连，不经服务器）
| 检查 | 实测 |
|---|---|
| `https://mcp.47.114.38.125.sslip.io/health` | **200**，`ssl_verify_result=0` → **证书被系统信任，全程没用 `-k`** |
| `POST /mcp` 无 token | **401** |

### 对既有生产的影响（零影响，逐条比对）
| 对象 | 改动前 | 改动后 |
|---|---|---|
| `https://ros1.47.114.38.125.sslip.io/` | 200 | 200 |
| `https://47.114.38.125.sslip.io/`（AIC 的 AIP 端点） | 404 | 404（该端点 GET / 本就返回 404） |
| 8021 / 8032 / 8033 / 8034 / 8035 / 8041 `/health` | 200 | 全部 200 |
| 18031（literature，Caddy 上游） | 200 | 200 |

`02_add_caddy_route.sh` 把这个比对做成了**硬门**：状态码只要变化就自动还原备份并 reload 回去。

其余证据日志（均在 `输出/_logs/`）：`recon_hz_ecs_20261201.log`（只读勘察）、`probe_hz_deps_20261201.log`（镜像/镜像源/DNS）、`probe_image_compat_20261201.log`（兼容性核对，抓到镜像缺 `engine.normalize_hit`）、`caddy_route_20261201.log`。

---

## 三、日常运维

```bash
ssh root@47.114.38.125

docker ps --filter name=yanban-agentarts-mcp        # 状态
docker logs --tail 100 yanban-agentarts-mcp         # 日志
docker restart yanban-agentarts-mcp                 # 重启
docker stats --no-stream yanban-agentarts-mcp       # 资源占用
curl -s http://127.0.0.1:8043/health                # 本机健康
tail -50 /opt/caddy/data/../config/mcp-access.log 2>/dev/null || docker exec caddy-https tail -50 /config/mcp-access.log
```

更新代码（核心仓有改动时）：
```bash
# 本机：重打包（务必排除点文件，本机 code/yanban/.env 含真实密钥）
cd D:/AIC智能体互联/code/yanban
tar czf /tmp/yb_core_for_mcp.tar.gz --exclude='.*' --exclude='__pycache__' \
    --exclude='*.pyc' --exclude='*.bak_*' \
    companion agentarts acs *.py pyproject.toml partners.toml workflows.toml uv.lock
sha256sum /tmp/yb_core_for_mcp.tar.gz
scp /tmp/yb_core_for_mcp.tar.gz root@47.114.38.125:/tmp/
# 服务器：解包 + 重启（挂载是只读的，改完必须重启容器才生效）
ssh root@47.114.38.125 'set -e; rm -rf /opt/yanban-agentarts/core/*; \
  tar xzf /tmp/yb_core_for_mcp.tar.gz -C /opt/yanban-agentarts/core; \
  sha256sum /tmp/yb_core_for_mcp.tar.gz; \
  docker restart yanban-agentarts-mcp'
# 然后重跑 8 门验收
```

---

## 四、回滚（每步独立可执行，按序做）

```bash
ssh root@47.114.38.125
# 1) 撤 Caddy 路由（用部署时留下的备份）
cp -a /opt/caddy/Caddyfile.bak-20261201T153557Z /opt/caddy/Caddyfile
docker exec caddy-https caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker exec caddy-https caddy reload  --config /etc/caddy/Caddyfile --adapter caddyfile
curl -s -o /dev/null -w 'ros1=%{http_code}\n' https://ros1.47.114.38.125.sslip.io/

# 2) 停并删容器
docker rm -f yanban-agentarts-mcp

# 3) 确认 AIC 生产未受影响
for p in 8021 8032 8033 8034 8035 8041 18031; do
  printf '%s -> %s\n' "$p" "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health)"
done

# 4) 需要彻底清除时（含 token）
shred -u /opt/yanban-agentarts/mcp.env 2>/dev/null || rm -f /opt/yanban-agentarts/mcp.env
rm -rf /opt/yanban-agentarts
rm -f /tmp/yb_core_for_mcp.tar.gz /tmp/yb_compat.py /tmp/yb_recon_20261201.sh /tmp/yb_probe_deps.sh
```
证书不会被回滚动作吊销（LE 有速率限制，留着无害；到期自动失效）。

---

## 五、踩到的坑（都已实测，别再踩）

1. **镜像内核心代码是旧的**：`yanban-leader:latest` 的 `/app/companion/literature/engine.py` **没有 `normalize_hit`**，而 `agentarts/tools.py` 要用它。靠只读挂载当前核心树解决。挂载前的 `precheck.py` 会把这条钉住，缺了就拒绝起容器。
2. **`docker run` 别忘 `--pull never`**：该机 dockerhub TCP 443 不通，漏了这个参数会卡在拉取超时。
3. **本机 Git Bash 会把 `/mcp` 转成 Windows 路径**：`AGENTARTS_MCP_PATH=/mcp` 经 MSYS 转换后 starlette 断言 `Routed paths must start with '/'` 直接崩。本地自测必须 `export MSYS_NO_PATHCONV=1`（`00_local_selftest.sh` 已内置）。**Linux 服务器无此问题。**
4. **本机 `NO_PROXY` 值非法**（`[::1]` 形式），httpx 在构造期就抛 `InvalidURL: Invalid port ':1]'`，表现为"检索全部返回 0 篇"而非报错。跑之前 `unset NO_PROXY`。
5. **Semantic Scholar 恒定 429**：`tools.py` 用 `return_exceptions=True` 静默跳过失败的源，所以**总数为 0 时不会报错**。判断检索是否健康要看逐源命中，不能只看 `count`。
6. **`ssh host 'bash -s' <<EOF` 里如果有命令吃 stdin，脚本会被吃掉后半截**（实测 RC=127、后半段静默不执行）。可靠做法：先 `cat > /tmp/x.sh` 再 `bash /tmp/x.sh < /dev/null`。
7. **`mcp` 2.3.0 的客户端 API 改名了**：是 `streamable_http_client`（不是旧版的 `streamablehttp_client`），且**没有 `headers` 参数**，鉴权头要通过自定义 `httpx.AsyncClient` 传。`InitializeResult` 的 Python 属性是 `server_info`（`serverInfo` 只是别名）。
8. **`/health` 是免鉴权的**（`mcp_server.py:105` 的 `exempt_paths`），所以它能当探活，但不能当鉴权证据；鉴权证据是 gate2/gate3 的 401。

---

## 六、AgentArts 控制台要填的值

| 字段 | 值 |
|---|---|
| 传输类型 | Streamable HTTP |
| 服务 URL | `https://mcp.47.114.38.125.sslip.io/mcp` |
| 请求头 | `Authorization` = `Bearer <在服务器上 cat /opt/yanban-agentarts/mcp.env 取>` |
| 预期握手 | `yanban-evidence-tools` v0.1.0，2 个工具 |

详细 checklist 见 [`CONSOLE_CHECKLIST.md`](CONSOLE_CHECKLIST.md)。

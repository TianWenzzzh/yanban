# AMP 心跳/调用上报链路运维（amp-ship / selfcall / watchdog）

> 起因：2026-10-31 平台状态查询显示「离线」，实际服务健康——`yanban-amp-ship` 上报器容器被清理掉，
> 心跳只写进共享卷、没人送平台。恢复与加固的读数见 `.workbuddy/memory/2026-10-31.md`。

## 链条与判据

```
各服务 --AMP NDJSON--> docker 卷 yanban_shared-logs
                              │
                    yanban-amp-ship（常驻，ro 挂卷）
                              │ produce
                              ▼
              wt.ioa.pub:19092  主题 amp.heartbeat / amp.access
                              │ monitor → alive-delta
                              ▼
        discovery `aliveMap`（页面「在线/最近心跳」只认这里）
```

- **在线 ≠ 服务可达**：`/health` 200、卡片 200 都不代表在线；只有心跳进 `amp.heartbeat` 才算。
- 平台侧健康与否可现场读：`https://wt.ioa.pub/discovery/admin/alive-sync/status`（`running` / `lastDeltaReceivedAt`）。

## 三个对象

| 名称 | 作用 | 端口 | 是否需要 |
|---|---|---|---|
| `yanban-amp-ship` | 把卷里的 AMP NDJSON 新行 produce 到平台 Kafka | 无 | **必需**（缺了=离线） |
| `yanban-selfcall` | 每 180s 一次真检索，制造「被调用」记录 | 无 | 可选（耗 GLM 额度） |
| `yb_watchdog.sh` | root cron `*/2`：拉起 exited 容器、巡检 /health、**重建缺失的 amp-ship / aip-tls** | — | 必需 |

## 重建上报器（唯一正确形状）

```bash
docker run -d --name yanban-amp-ship --restart unless-stopped --network yanban_default \
  --entrypoint python3 -e AMP_STATE=/ship/amp_ship_state_wd.json \
  -v yanban_shared-logs:/logs:ro -v /root/yanban_amp_ship:/ship \
  yanban-literature:latest /ship/amp_ship_r308c.py
```

🔴 **必须带 `-e AMP_STATE=` 指向一份新位点文件**。沿用旧 `amp_ship_state.json` 会从 10-29 的偏移续传，
把停机期间积压的心跳**按当前时间戳回灌**平台，污染心跳读数。

自调回路（需要时）：

```bash
docker run -d --name yanban-selfcall --restart unless-stopped --network yanban_default \
  --entrypoint python3 -v yanban_shared-logs:/logs -v /root/yanban_amp_ship:/ship \
  yanban-literature:latest /ship/selfcall_r308c.py
```

脚本本体：`/root/yanban_amp_ship/amp_ship_r308c.py`、`/root/yanban_amp_ship/selfcall_r308c.py`
（仓库副本：`ops/amp_ship_r308c.py`、`ops/selfcall_r308c.py`；丢了可用 gzip+base64 经命令助手上传）。

## 装/更新 watchdog

单一真相＝`ops/yb_watchdog.sh`，线上路径 `/usr/local/bin/yb_watchdog.sh`（两者 sha256 应逐字相等）。

```bash
# A) 本机一键（经阿里云命令助手）：
bash ops/install_yb_watchdog.sh --emit-remote > /tmp/i.sh
YB_AK=… YB_SK=… python ops/swas_exec.py --file /tmp/i.sh     # 幂等：内容相同会打印 WATCHDOG_ALREADY_CURRENT

# B) 服务器上（仓库已 checkout）：
bash ops/install_yb_watchdog.sh [--self-test]
```

`--self-test` 会 `docker rm -f yanban-amp-ship` 再跑一次 watchdog，8 秒内应回到 Up（短暂断心跳，别在演示中跑）。

## 验证读数（按顺序）

1. 容器：`docker ps --filter name=yanban-amp-ship --format '{{.Status}}'` → `Up …`
2. 日志：`docker logs --tail 5 yanban-amp-ship` 应有 `INIT|` / `BOOT|`，随后每 15 秒一条 `SM| topic=amp.heartbeat`
3. 平台主题：`python 输出/scripts/probe_r309_heartbeat_on_platform.py` → `HB2RC=0` 且命中我方 AIC
4. 平台名册：`POST https://wt.ioa.pub/discovery/acps-adp-v2/discover`（filtered/aic）→ `alive:true`，`aliveLastSeenAt` 随秒推进

## 停止语义（容易踩）

- `docker stop yanban-amp-ship` → watchdog 2 分钟内**重建**（这是设计，别当成故障）。
- `docker stop yanban-selfcall` → watchdog 通用分支会把它**拉起来**；真要停必须 `docker rm -f yanban-selfcall`。
- 想彻底停心跳（不推荐）：先删 watchdog 里的 amp-ship 块，再 `docker rm -f`。

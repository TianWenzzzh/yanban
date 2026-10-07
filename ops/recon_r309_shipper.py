#!/usr/bin/env python3
"""轮 309 部署前的只读勘察：上报器容器现在跑的是什么、共享卷里有哪些 NDJSON、状态文件长什么样。

零写入：只 `docker ps/inspect`、`ls -l`、`cat` 状态文件、`tail -c` 取文件尾几十字节。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ds302_recon_r309", str(HERE / "data_snapshot_r302.py"))
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)

print("TARGET|" + ds.target(), flush=True)
conn = ds._conn()


def r(cmd, to=180):
    _, o, e = conn.exec_command(cmd, timeout=to)
    o.channel.recv_exit_status()
    return (o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace"))


for label, cmd in (
    ("PS", "docker ps -a --format '{{.Names}}|{{.Status}}|{{.RunningAt}}' | head -20"),
    # 🔴 ENV 只打**键名**不打值：容器里带着 GLM_API_KEY，整段 `docker inspect` 会把凭据抄进上下文与日志
    ("INSPECT", "docker inspect -f 'CMD={{json .Config.Cmd}} ENTRY={{json .Config.Entrypoint}} "
                "MOUNTS={{range .Mounts}}{{.Source}}=>{{.Destination}} {{end}} "
                "ENVKEYS={{range .Config.Env}}{{println .}}{{end}}' yanban-amp-ship "
                "| sed 's/=.*$//' | tr '\\n' ';' "),
    ("SHIPDIR", "ls -l /root/yanban_amp_ship/"),
    ("STATE", "cat /root/yanban_amp_ship/amp_ship_state.json"),
    ("LOGSLS", "docker exec yanban-amp-ship ls -l /logs 2>/dev/null | head -20"),
    ("TAILLOG", "docker logs --tail 12 yanban-amp-ship 2>&1 | tail -12"),
):
    o, e = r(cmd)
    print("=== %s ===\n%s%s" % (label, o[-2600:], ("[stderr]" + e[:300]) if e.strip() else ""), flush=True)
conn.close()
print("RECON_RC=0", flush=True)
sys.exit(0)

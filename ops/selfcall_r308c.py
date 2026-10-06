#!/usr/bin/env python3
"""轮 308c 自调回路：`leader → 文献检索` 的周期性**真调用**（两侧 AMP 记录都落共享卷，由上报器送平台）。

跑在 `yanban-selfcall` 容器里（镜像＝已 load 的 yanban-literature:latest，零 build）：
    docker run -d --name yanban-selfcall --restart unless-stopped --network yanban_default \
        -v yanban_shared-logs:/logs -v /root/yanban_amp_ship:/ship \
        yanban-literature:latest python3 /ship/selfcall_r308c.py

为什么要有它：平台排行榜按 access 日志「双方匹配」计调用/被调用（docs.html），而我们此前
**两侧一条都没上报过**。这一支负责"产真的调用记录"：caller 侧记录由 SDK 客户端挂
`AccessEmitter` 写进共享卷（官方 demo-leader 的同款装配），callee 侧记录由被调的文献伙伴自己写
（轮 308c 已补 `correlation_id`）。两份都落在 /logs 里，由 `amp_ship_r308c.py` 逐行上报。

判据/语义（写死）：
  D1 每个周期发**一次** `start`（真检索句，循环取池子）；session/task id 每发唯一。
  D2 caller 侧记录文件＝`/logs/amp_access_leaderclient.jsonl`（aic＝LEADER_AIC；文件名与平台侧
     谁写的无关，平台按记录里的 `aic`/`caller`/`callee` 字段归因）。
  D3 目标＝`YANBAN_SELFCALL_URL`（默认容器网络内 `http://yanban-literature-1:8031/rpc`）；
     明文 HTTP ⇒ `identity_binding_enabled=False`（无 TLS peer 证书可断言，别把闸门关错地方）。
  D4 周期 `YANBAN_SELFCALL_S`（默认 180 秒）；单次失败只印错、**继续下一周期**（常驻不许死）。
  D5 打印：每发一行 `SC|n=… took_ms=… state=… task=…`；每 10 发一行 `SCSTAT|…`。
零改动承诺：不写 /app、不重启别的容器；只往 /logs 追加 caller 记录（那是它存在的意义）。
"""
from __future__ import annotations

import asyncio
import os
import re
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, "/app")

from acps_sdk.aip.aip_rpc_client import AipRpcClient   # noqa: E402
from acps_sdk.amp import AccessEmitter                  # noqa: E402

LEADER_AIC = os.environ.get("YANBAN_LEADER_AIC", "1.2.156.3088.1.1.LDR001.LDR001.1.0002")
URL = os.environ.get("YANBAN_SELFCALL_URL", "http://yanban-literature-1:8031/rpc")
INTERVAL = float(os.environ.get("YANBAN_SELFCALL_S", "180"))
CALLER_LOG = Path(os.environ.get("YANBAN_SELFCALL_LOG", "/logs/amp_access_leaderclient.jsonl"))
TEXTS = [
    "检索多智能体协作方向的文献 3 篇",
    "检索检索增强生成与知识图谱融合的代表性论文 3 篇",
    "检索联邦学习在医疗影像中的应用文献 3 篇",
    "检索大语言模型智能体工具调用的最新文献 3 篇",
]


def partner_aic() -> str:
    """从被调方的 `/health` **现读**它的身份（不是读文件副本）。

    🔴 轮 308c 实测踩过：本容器用镜像里的 `/app`，而身份迁移是 `docker cp` 进
    **literature 那个容器**的可写层——driver 读自己 `/app/literature_partner.py`
    拿到的是镜像里的旧常量（BOOT 显示 05BB 而线上已是 1022）。
    被调方自己报的身份才是运行时真值，顺带天然跟随后续任何迁移。
    """
    import json
    import urllib.request
    health_url = URL.rsplit("/rpc", 1)[0] + "/health"
    with urllib.request.urlopen(health_url, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))["aic"]


async def main() -> int:
    callee_aic = partner_aic()
    emitter = AccessEmitter(CALLER_LOG, aic=LEADER_AIC)
    client = AipRpcClient(
        partner_url=URL,
        leader_id=LEADER_AIC,
        access_emitter=emitter,
        callee_aic=callee_aic,
        caller_service="yanban-leader",
        callee_service="yanban-literature",
        identity_binding_enabled=False,
    )
    print("BOOT|leader=%s callee=%s url=%s interval=%ss log=%s"
          % (LEADER_AIC, callee_aic, URL, INTERVAL, CALLER_LOG), flush=True)
    n = 0
    while True:
        n += 1
        t0 = time.monotonic()
        text = TEXTS[(n - 1) % len(TEXTS)]
        session_id = "sess-" + str(uuid.uuid4())
        try:
            r = await client.start_task(session_id, text)
            state = getattr(getattr(r, "status", None), "state", None)
            print("SC|n=%d took_ms=%d state=%s task=%s" % (n, int((time.monotonic() - t0) * 1000),
                                                           state, getattr(r, "taskId", None)), flush=True)
        except Exception as e:  # noqa: BLE001 — 单次失败只印错，回路继续
            print("SC|n=%d took_ms=%d FAILED %s: %s" % (n, int((time.monotonic() - t0) * 1000),
                                                        type(e).__name__, str(e)[:200]), flush=True)
        if n % 10 == 0:
            print("SCSTAT|sent=%d caller_log_bytes=%d" % (n, CALLER_LOG.stat().st_size
                                                          if CALLER_LOG.exists() else -1), flush=True)
        await asyncio.sleep(max(1.0, INTERVAL - (time.monotonic() - t0)))


if __name__ == "__main__":
    asyncio.run(main())

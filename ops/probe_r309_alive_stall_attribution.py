#!/usr/bin/env python3
"""轮 309 归因：平台 alive-delta 流里**所有人**的 lastSeenAt 停在什么时候——分清"我方形状不对"与"平台管道停了"。

上一台量到：delta 流里找不到我方那颗（`{}`），但对照那条**别人的**记录 `lastSeenAt=2026-10-06T16:04:11Z`
出现在**最新**的 4000 条里。这有两条解释，必须分开：
  A) 平台侧 heartbeat→alive 读模型自 10-06 16:0xZ 起对**所有**智能体都不再刷新 ⇒ 我们查不到不是我们的锅；
  B) 只有我们不刷新（别人还在正常进 alive）⇒ 回头查我方心跳形状/上报路径。
判据（跑前写死）：扫 delta 流最新 N 条，按小时统计 `lastSeenAt`，取**最大值**：
  max(lastSeenAt) 早于"现在减 6 小时" ⇒ 判 A（全平台停摆，附逐小时分布与不同 AIC 数）
  否则 ⇒ 判 B（别人在刷新，我方要自查）
零写入。
"""
from __future__ import annotations

import collections
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
FETCH = importlib.util.module_from_spec(
    importlib.util.spec_from_file_location("fetch_dist_r309",
                                          os.path.join(PKG, "输出", "scripts", "probe_r309_kafka_fetch.py")))
FETCH.__spec__.loader.exec_module(FETCH)

TOPIC = "amp.heartbeat.alive-delta"
N = 20000


def main() -> int:
    latest = FETCH.list_offsets(TOPIC, 0)
    start = max(0, (latest or 1) - N)
    off, scanned = start, 0
    by_hour: collections.Counter = collections.Counter()
    aics: set[str] = set()
    kinds: collections.Counter = collections.Counter()
    newest = ""
    for _ in range(400):
        data = FETCH.fetch(TOPIC, off)
        if not data:
            break
        batches = FETCH.decode_batches(data, limit=200)
        if not batches:
            break
        nxt = None
        for b in batches:
            nxt = b["base_offset"] + max(b["count"], 1)
            for v in b["values"]:
                scanned += 1
                try:
                    d = json.loads(v.decode("utf-8", "replace"))
                except Exception:  # noqa: BLE001
                    continue
                ident = str(d.get("id") or "")
                if ident.startswith("urn:amp:alive:"):
                    aics.add(ident[len("urn:amp:alive:"):])
                kinds[str(d.get("kind"))] += 1
                ts = str((d.get("payload") or {}).get("lastSeenAt") or "")
                if ts:
                    by_hour[ts[:13]] += 1
                    if ts > newest:
                        newest = ts
        if nxt is None or nxt <= off:
            break
        off = nxt
        if off >= (latest or 0):
            break

    now = datetime.now(timezone.utc).isoformat()
    print("S0|主题 %s latest=%s｜扫了 %d 条（偏移 %d→%d）｜不同 AIC %d 颗｜kind 分布=%s"
          % (TOPIC, latest, scanned, start, off, len(aics), dict(kinds)), flush=True)
    print("S0|现在（UTC）%s" % now[:19], flush=True)
    top = sorted(by_hour.items(), reverse=True)[:8]
    print("S1|lastSeenAt 最近 8 个小时档：%s" % top, flush=True)
    print("S1|全样本里最新的 lastSeenAt = %s" % (newest or "（一条都没有）"), flush=True)
    stalled = False
    if newest:
        try:
            dt = datetime.fromisoformat(newest.replace("Z", "+00:00"))
            stalled = (datetime.now(timezone.utc) - dt).total_seconds() > 6 * 3600
        except Exception:  # noqa: BLE001
            stalled = False
    print("判读｜%s" % ("✅ A：全平台 heartbeat→alive 读模型停在 %s（>6 小时前），"
                       "查不到任何「最近才上线」的智能体是这条管道的既有状态，不是我方心跳形状问题"
                       % newest[:19] if stalled else
                       "🔴 B：lastSeenAt 最新到 %s（还在刷新）⇒ 别人在进、我们不在 ⇒ 回头查我方心跳形状/上报路径"
                       % newest[:19]), flush=True)
    print("STALL_RC=%d" % (0 if stalled else 3), flush=True)
    return 0 if stalled else 3


if __name__ == "__main__":
    sys.exit(main())

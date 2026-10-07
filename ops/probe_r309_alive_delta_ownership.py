#!/usr/bin/env python3
"""轮 309 归因最后一格：我们那颗 AIC 到底有没有进平台的 **alive-delta 流**。

为什么这台决定归属：首页那个框查的是 discovery 的「在线名册」。名册 = 10-01 快照 + 之后的 delta。
上一台量到：心跳主题在长（Δ=552）、delta 主题也在长（Δ=968），但 discovery 自己的
`lastDeltaReceivedAt` 停在 2026-10-06T11:58:48Z、`lastSeenSeq=2380012`，且它报了
`lastError: AliveSyncError: Provider /sync/snapshot 响应为空（无 meta 行）`。
⇒ 两种可能必须分开：
  A) monitor-server 收了我们的心跳并**发布了 delta**，只是 discovery 没消费 ⇒ 断点在平台消费端（我方无更多可做）
  B) monitor-server 根本没把我们的心跳认成 alive（那 delta 里不会有我们）⇒ 回头查我方形状
做法：读 `amp.heartbeat.alive-delta` 最近若干条，找 `id == urn:amp:alive:<我们的 AIC>`，
命中即 A；一条都没有即 B。零写入，只读偏移与记录。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import urllib.request
import ssl

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRIPTS = os.path.join(PKG, "输出", "scripts")


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


FETCH = load("fetch_delta_r309", "probe_r309_kafka_fetch.py")
TOPIC = "amp.heartbeat.alive-delta"
MINE = ("1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO",
        "1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB")
STATUS = "https://wt.ioa.pub/discovery/admin/alive-sync/status"


def main() -> int:
    latest = FETCH.list_offsets(TOPIC, 0)
    print("D0|%s latest=%s" % (TOPIC, latest), flush=True)
    try:
        req = urllib.request.Request(STATUS, headers={"accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
            st = json.loads(r.read().decode("utf-8", "replace"))
        shard = (st.get("shards") or {}).get("hb-000") or {}
        print("D0|discovery 消费位点：lastSeenSeq=%s 它记的 kafkaNextOffset=%s｜主题真实 latest=%s｜"
              "落后=%s 条｜lastDeltaReceivedAt=%s"
              % (shard.get("lastSeenSeq"), shard.get("kafkaNextOffset"), latest,
                 (latest or 0) - int(shard.get("kafkaNextOffset") or 0), st.get("lastDeltaReceivedAt")), flush=True)
        print("D0|它的 lastError=%s" % json.dumps(st.get("lastError"), ensure_ascii=False), flush=True)
    except Exception as e:  # noqa: BLE001
        print("D0|⚠ status 读不到（%r）" % (e,), flush=True)

    start = max(0, (latest or 1) - 4000)
    off = start
    seen_mine: dict[str, list] = {}
    sample_other = None
    scanned = 0
    for _ in range(60):
        data = FETCH.fetch(TOPIC, off)
        if not data:
            break
        batches = FETCH.decode_batches(data, limit=200)
        if not batches:
            break
        last = None
        for b in batches:
            last = b["base_offset"] + max(b["count"], 1)
            for v in b["values"]:
                scanned += 1
                try:
                    d = json.loads(v.decode("utf-8", "replace"))
                except Exception:  # noqa: BLE001
                    continue
                ident = str(d.get("id") or "")
                for aic in MINE:
                    if aic in ident:
                        seen_mine.setdefault(aic[-13:], []).append(
                            {"op": d.get("op"), "kind": d.get("kind"), "seq": d.get("seq"),
                             "lastSeenAt": (d.get("payload") or {}).get("lastSeenAt")})
                if ident and sample_other is None:
                    sample_other = (ident[-13:], d.get("op"), d.get("kind"),
                                    (d.get("payload") or {}).get("lastSeenAt"))
        if last is None or last <= off:
            break
        off = last
        if off >= (latest or 0):
            break
    print("D1|扫描 %d 条 delta（偏移 %d→%d），其中我方命中：%s"
          % (scanned, start, off, json.dumps(seen_mine, ensure_ascii=False)[:600] or "{}"), flush=True)
    print("D1|对照样本（别人的那颗）：%s" % (sample_other,), flush=True)
    hit = bool(seen_mine)
    print("判读｜%s" % ("✅ A：monitor-server 已把我方心跳发布进 alive-delta，是 discovery 端没消费"
                       "（它自己的消费位点与 lastError 在 D0 行）⇒ 我方链路已到边界，需平台方恢复快照/消费"
                       if hit else
                       "🔴 B：delta 流里没有我方那颗 ⇒ 不能读成「平台没消费」，要回头查我方心跳形状"
                       "（但 D0 显示 discovery 停在 10-06 11:58Z，这条本身仍要报平台方）"), flush=True)
    print("DELTA_RC=%d" % (0 if hit else 3), flush=True)
    return 0 if hit else 3


if __name__ == "__main__":
    sys.exit(main())

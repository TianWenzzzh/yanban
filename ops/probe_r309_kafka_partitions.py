#!/usr/bin/env python3
"""轮 309 只读探针：平台 Kafka 上 amp.* 各主题到底有多少分区（决定上报器要不要按 aic 分区）。

为什么要现量：monitor-server 的 `app/heartbeat/writer.py:88—97` 会校验
`heartbeat_input_partition_count == amp.heartbeat 实际分区数`（C-CONF-1），而
`app/heartbeat/sharding.py:72—118` 规定 **C-SHARD-4：输入分区按 aic 走 Kafka murmur2**；
我们那台上报器对 access 是**轮转分区**发的（已实测能被平台计入）。心跳要不要改形状，
取决于实际分区数：1 个分区时轮转与按 aic 是同一个格子，>1 才需要 murmur2。
本探针零写入、零主题创建，只发 ApiVersions/Metadata 这类只读请求。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHIP = ROOT / "输出" / "scripts" / "amp_ship_r308c.py"


def load_ship():
    spec = importlib.util.spec_from_file_location("ship_under_probe_r309", str(SHIP))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def topic_partitions(mod, topic: str, cid: int) -> list[int]:
    return mod.partitions_of(topic, cid)


def main() -> int:
    mod = load_ship()
    print("BROKER|%s" % (mod.BROKER,), flush=True)
    out = {}
    cid = 7000
    for topic in ("amp.access", "amp.heartbeat", "amp.heartbeat.alive-delta",
                  "amp.heartbeat.dlq", "amp.message", "amp.audit", "amp.metrics"):
        try:
            parts = topic_partitions(mod, topic, cid)
            cid += 1
        except Exception as e:  # noqa: BLE001
            print("ERR|%s|%r" % (topic, e), flush=True)
            continue
        out[topic] = len(parts)
        print("PART|%s=%d %s" % (topic, len(parts), sorted(parts)[:8]), flush=True)
    print("JSON|%s" % json.dumps(out, ensure_ascii=False), flush=True)
    hb = out.get("amp.heartbeat", 0)
    print("VERDICT|amp.heartbeat 分区数=%d ⇒ %s"
          % (hb, "轮转与按 aic 同格，上报器不必改分区函数" if hb <= 1
             else "必须按 C-SHARD-4 用 murmur2(aic) 选分区"), flush=True)
    print("HBRC=0", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

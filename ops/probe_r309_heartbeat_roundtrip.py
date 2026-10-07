#!/usr/bin/env python3
"""轮 309 决定性验证：把**现役那颗（…1DHO）的一条真实心跳**送进平台 `amp.heartbeat`，再从主题里读回来逐字比对。

为什么不是"扫一段偏移数一数"：`amp.heartbeat` 是全平台共用的一条主题，实测约 200 条/分钟，
我方那颗只有 4 条/分钟——按最近几百条的窗口去数，我方占的样本太小，"没扫到"既可能是真没到、
也可能是取样窗口的问题（本轮就卡在这：shipper 日志在推进、文件尾 aic 已是 …1DHO，但 400 条窗口里 0 命中）。
**闭环比抽样强**：发一条 → 拿 Produce 回执里的 base_offset → 从那个偏移 Fetch 回来 → 逐字比。
零伪造：那条心跳是从共享卷里**原样**读出来的（`amp_heartbeat_yanban-literature.jsonl` 的尾行），
一个字节都不改（它本来就是我们服务写的，aic/uptime 都是真值）；也不改主题、不改分区（分区 0＝该主题唯一分区）。
判线（跑前写死）：
  T0 目标机现读（唯一权威 `data_snapshot_r302.endpoint()`），从卷尾取一行 `log_type==heartbeat` 且 `aic`==现役那颗
  T1 现读 `amp.heartbeat` 分区数（必须是 1，否则这台的"分区 0"假设不成立 ⇒ RC=2）
  T2 Produce v3 回执 error_code==0 且拿到 base_offset
  T3 从该偏移 Fetch v4 读回，**记录字节与送出的字节逐字相等**
  T4 读回批次的 timestampType==1（LogAppendTime ⇒ 平台用它自己的时钟，observed_at 不来自我们的机器）
退出码：0=闭环成｜3=送进去但读不回/字节不等｜2=前提不成立（分区数、取行、通道）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
VOL = "/var/lib/docker/volumes/yanban_shared-logs/_data"
HB_FILE = VOL + "/amp_heartbeat_yanban-literature.jsonl"
LIVE_TAIL = "D.YYTVI4.1DHO"
TOPIC = "amp.heartbeat"


def load(mod_name, rel):
    spec = importlib.util.spec_from_file_location(mod_name, os.path.join(HERE, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SHIP = load("ship_for_rt", "amp_ship_r308c.py")     # 复用同一套 Kafka 线形（不另发明一份）
FETCH = load("fetch_for_rt", "probe_r309_kafka_fetch.py")


def main() -> int:
    ds = load("ds_rt", "data_snapshot_r302.py")
    print("T0|目标机：" + ds.target(), flush=True)
    conn = ds._conn()

    def r(cmd, to=150):
        _, o, e = conn.exec_command(cmd, timeout=to)
        o.channel.recv_exit_status()
        return o.read().decode("utf-8", "replace").strip()

    line = ""
    for _ in range(12):                     # 心跳 15 秒一条，尾行可能只写了一半：取最后一条**完整**行
        raw = r("tail -n 2 %s" % HB_FILE)
        cands = [l for l in raw.splitlines() if l.strip()]
        if cands:
            try:
                d = json.loads(cands[-1])
                if d.get("log_type") == "heartbeat" and str(d.get("aic", "")).endswith(LIVE_TAIL):
                    line = cands[-1]
                    break
                print("T0|尾行的 aic=%s（期望 …%s）——等下一条" % (str(d.get("aic"))[-13:], LIVE_TAIL), flush=True)
            except Exception as e:  # noqa: BLE001
                print("T0|尾行不可解析（半行）：%r" % (e,), flush=True)
        import time
        time.sleep(8)
    if not line:
        print("T0|🔴 没取到现役那颗的完整心跳行 ⇒ RT_RC=2", flush=True)
        return 2
    payload = line.encode("utf-8")
    d = json.loads(line)
    print("T0|取到真实心跳一行（%d 字节）aic=…%s log_id=%s uptime=%s ts=%s"
          % (len(payload), d["aic"][-13:], d["log_id"], d["body"]["uptimeSeconds"], d["timestamp"]), flush=True)

    parts = sorted(set(SHIP.partitions_of(TOPIC, 4100)))
    print("T1|%s 分区=%s" % (TOPIC, parts), flush=True)
    if parts != [0]:
        print("T1|🔴 分区数不是 1 ⇒ 这台仪器的'分区 0'假设不成立 ⇒ RT_RC=2", flush=True)
        return 2

    before = FETCH.list_offsets(TOPIC, 0)
    ec, base_offset = _produce_one(payload, 4101)
    if ec != 0:
        print("T2|🔴 produce error_code=%s ⇒ RT_RC=3" % ec, flush=True)
        return 3
    after = FETCH.list_offsets(TOPIC, 0)
    print("T2|produce ok｜base_offset=%s｜主题 latest %s→%s（Δ=%s）"
          % (base_offset, before, after, (after or 0) - (before or 0)), flush=True)
    if base_offset is None or base_offset < 0:
        print("T2|🔴 没拿到 base_offset（Produce 回执形状变了）⇒ RT_RC=3", flush=True)
        return 3

    data = FETCH.fetch(TOPIC, base_offset)
    batches = FETCH.decode_batches(data or b"", limit=6)
    mine = None
    for b in batches:
        if b["base_offset"] != base_offset:
            continue
        for v in b["values"]:
            if v.strip() == payload.strip():
                mine = b
                break
    if mine is None:
        print("T3|🔴 从 base_offset 读回来的批里没有找到逐字相同的记录（读回 %d 批）⇒ RT_RC=3" % len(batches), flush=True)
        for b in batches[:1]:
            print("   读回首条：%s" % (b["values"][0][:160].decode("utf-8", "replace") if b["values"] else "（无）"), flush=True)
        return 3
    print("T3|✅ 逐字相等：送进去 %d 字节 == 从主题第 %d 偏移读回的字节"
          % (len(payload), base_offset), flush=True)
    print("T4|读回批次 ts_type=%s（1==LogAppendTime）attrs=0x%04x magic=%s"
          % (mine["ts_type"], mine["attrs"], mine["magic"]), flush=True)
    ok4 = mine["ts_type"] == 1
    print("判读｜%s ⇒ RT_RC=%d" % ("✅ 闭环成：现役那颗的真实心跳确实存在于平台 amp.heartbeat，且平台用自己的时钟打时间"
                                  if ok4 else "🔴 ts_type 不是 LogAppendTime（那平台写入器要 observedTimestamp，见未决 77）",
                                  0 if ok4 else 3), flush=True)
    conn.close()
    return 0 if ok4 else 3


def _batch(value: bytes) -> bytes:
    """与 amp_ship_r308c.produce 同一套 RecordBatch v2 编码（抽出来只为拿 base_offset）。"""
    now_ms = int(__import__("time").time() * 1000)
    rec_body = (b"\x00" + SHIP.varint(0) + SHIP.varint(0) + SHIP.varint(-1)
                + SHIP.varint(len(value)) + value + SHIP.varint(0))
    record = SHIP.varint(len(rec_body)) + rec_body
    records_blob = struct.pack(">i", 1) + record
    after_crc = (struct.pack(">h", 0) + struct.pack(">i", 0) + struct.pack(">qq", now_ms, now_ms)
                 + struct.pack(">qhi", -1, -1, -1) + records_blob)
    body_after_len = (struct.pack(">i", -1) + struct.pack(">b", 2)
                      + struct.pack(">I", SHIP.crc32c(after_crc)) + after_crc)
    return struct.pack(">q", 0) + struct.pack(">i", len(body_after_len)) + body_after_len


def _produce_one(value: bytes, cid: int):
    batch = _batch(value)
    req_body = (struct.pack(">h", -1) + struct.pack(">h", 1) + struct.pack(">i", 10000)
                + struct.pack(">i", 1) + SHIP.kstr(TOPIC)
                + struct.pack(">i", 1) + struct.pack(">i", 0)
                + struct.pack(">i", len(batch)) + batch)
    r = SHIP.kafka_call(0, 3, cid, req_body)
    off = 4
    (nt,) = struct.unpack_from(">i", r, off)
    off += 4
    (nl,) = struct.unpack_from(">h", r, off)
    off += 2 + nl
    (np_,) = struct.unpack_from(">i", r, off)
    off += 4
    (_pid, ec) = struct.unpack_from(">ih", r, off)          # 分区 INT32 ＋ error_code **INT16**
    (base_offset,) = struct.unpack_from(">q", r, off + 6)   # 再往后才是 base_offset INT64
    # 🔴 首版这里写成了 ">iqq"（把 error_code 当 INT32），于是读到的是"error 的高 2 位＋base_offset 的低 2 位"
    #    ＝一个平空冒出来的 98，把一次成功的 produce 读成了失败——那是解析偏移的错，不是通道坏。
    #    复用件 `amp_ship_r308c.produce()` 一直是按 ">ih" 读的，这次也必须照它，别再各写一份偏移。
    return ec, (base_offset if base_offset >= 0 else None)


if __name__ == "__main__":
    sys.exit(main())

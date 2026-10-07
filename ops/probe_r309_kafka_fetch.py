#!/usr/bin/env python3
"""轮 309 只读探针：平台 Kafka 上 `amp.heartbeat` 里**已经有**的记录长什么样（零写入）。

为什么必须现量：平台写入器判「这条心跳的时间」的顺序是（`monitor-server/app/heartbeat/writer.py`）
  ① Kafka 批的 LogAppendTime（`timestamp_type==1`，:241—247）
  ② 记录 JSON 里的 `observedTimestamp`（:248—256）
  ③ 两个都没有 ⇒ :311 `UntimedHeartbeatError` ⇒ 直接进 `amp.heartbeat.dlq`（:177—188）
而我们容器里 SDK 写出的心跳行**没有** `observedTimestamp` 这个键（`acps_sdk/amp/models.py:115—131` 的
`HeartbeatLogRecord` 里就没有）⇒ 「照原样转发」到底被认还是全进 DLQ，取决于这个主题的时间戳类型。
猜错的方向会把「上报了」写成事实，而平台一条都不认——所以先把别人已经投在心上的记录读回来看一眼。

形状：只发 ApiVersions / ListOffsets / Fetch 三类只读请求；版本按 broker 报的范围取（实测 Fetch 支持 4..13，
ListOffsets 0..6），偏移按应答 hex 逐字段核过（诊断件 `输出/_scratch/diag_r309_kafka_fetch2.py`）。
判线（跑前写死）：
  F1 两个主题的 latest offset 基线（部署后要对账的就是这两个数）
  F2 读回 amp.heartbeat 最新批次：magic / attrs / **ts_type** / 记录数 / 首条记录原文
  F3 判读句：ts_type==1 ⇒ 照原样转发即被认；==0 ⇒ 转发时必须补 `observedTimestamp`
退出码：0=拿到 F1+F2 读数；3=任一没拿到（不许把「没读到」写成「平台没问题」）。
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve()
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
spec = importlib.util.spec_from_file_location("ship_for_fetch_probe_r309",
                                              str(ROOT / "输出" / "scripts" / "amp_ship_r308c.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

CID = [9000]
FETCH_VER = 4        # broker 报的 Fetch 下限（ApiVersions 实测 4..13）
LISTOFF_VER = 1      # v1 应答无 throttle，按 49 字节实测布局核过


def _req(api_key: int, ver: int, body: bytes) -> bytes:
    CID[0] += 1
    return M.kafka_call(api_key, ver, CID[0], body)


def api_versions() -> dict[int, tuple[int, int]]:
    """ApiVersions v0 应答：error_code(INT16) + 数组(INT32) + 每条 (key,min,max) 各 INT16。"""
    r = _req(18, 0, b"")
    off = 4
    (ec,) = struct.unpack_from(">h", r, off)
    off += 2
    (ac,) = struct.unpack_from(">i", r, off)
    off += 4
    out: dict[int, tuple[int, int]] = {}
    for i in range(ac):
        k, mv, mx = struct.unpack_from(">hhh", r, off + 6 * i)
        out[k] = (mv, mx)
    return out


def list_offsets(topic: str, partition: int = 0, timestamp: int = -1) -> int | None:
    body = struct.pack(">i", -1) + struct.pack(">i", 1) + M.kstr(topic)
    body += struct.pack(">i", 1) + struct.pack(">i", partition) + struct.pack(">q", timestamp)
    r = _req(2, LISTOFF_VER, body)
    off = 4
    (tc,) = struct.unpack_from(">i", r, off)
    off += 4
    for _ in range(max(tc, 0)):
        (nl,) = struct.unpack_from(">h", r, off)
        off += 2 + nl
        (pc,) = struct.unpack_from(">i", r, off)
        off += 4
        for _ in range(pc):
            off += 4                                  # partition
            (ec,) = struct.unpack_from(">h", r, off)
            off += 2
            (_ts,) = struct.unpack_from(">q", r, off)
            off += 8
            (o,) = struct.unpack_from(">q", r, off)
            off += 8
            if ec == 0:
                return o
    return None


def _rv(d: bytes, off: int) -> tuple[int, int]:
    shift = n = 0
    while True:
        b = d[off]
        off += 1
        n |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return (n >> 1) if (n & 1) == 0 else ~((n >> 1) - 1), off


def decode_batches(data: bytes, limit: int = 3) -> list[dict]:
    """RecordBatch v2 头 + 每条记录的 value（我们的 NDJSON 行）。

    字段偏移（对着 Fetch 读回的字节核过，不是照记忆写的）：
      baseOffset@0(8) batchLength@8(4) leaderEpoch@12(4) **magic@16(1)** crc@17(4)
      **attributes@21(2)** lastOffsetDelta@23(4) **baseTimestamp@27(8)** maxTimestamp@35(8)
      producerId@43(8) producerEpoch@51(2) baseSequence@53(4) **recordsCount@57(4)** records@61
    """
    out = []
    off = 0
    n = len(data)
    while off + 61 <= n and len(out) < limit:
        base_offset, batch_len = struct.unpack_from(">qi", data, off)
        if batch_len <= 0 or off + 12 + batch_len > n:
            break
        magic = data[off + 16]
        if magic != 2:
            out.append({"base_offset": base_offset, "magic": int(magic), "attrs": -1,
                        "ts_type": None, "count": -1, "values": []})
            off += 12 + batch_len
            continue
        attrs = struct.unpack_from(">H", data, off + 21)[0]
        first_ts = struct.unpack_from(">q", data, off + 27)[0]
        count = struct.unpack_from(">i", data, off + 57)[0]
        rec = {"base_offset": base_offset, "magic": 2, "attrs": int(attrs),
               "ts_type": int((attrs >> 3) & 1), "count": int(count),
               "first_ts": int(first_ts), "values": []}
        ro = off + 61
        bend = off + 12 + batch_len
        for _ in range(min(count, 5)):
            if ro >= bend:
                break
            size, ro = _rv(data, ro)
            rstart = ro
            ro = rstart + size
            if size <= 0:
                continue
            (_rattribs, p) = _rv(data, rstart)
            (_ts_delta, p) = _rv(data, p)
            (_off_delta, p) = _rv(data, p)
            (klen, p) = _rv(data, p)
            p += max(klen, 0)
            (vlen, p) = _rv(data, p)
            rec["values"].append(data[p:p + max(vlen, 0)])
        out.append(rec)
        off += 12 + batch_len
    return out


def fetch(topic: str, offset: int, partition: int = 0, max_bytes: int = 262144) -> bytes | None:
    """Fetch v4 应答：throttle + topics[name, partitions[err, hw, last_stable, aborted(可为 -1), records]]。"""
    body = (struct.pack(">i", -1) + struct.pack(">i", 500) + struct.pack(">i", 1)
            + struct.pack(">i", max_bytes) + struct.pack(">b", 0)
            + struct.pack(">i", 1) + M.kstr(topic)
            + struct.pack(">i", 1) + struct.pack(">i", partition) + struct.pack(">q", offset)
            + struct.pack(">i", max_bytes))
    r = _req(1, FETCH_VER, body)
    off = 4 + 4                                  # cid + throttle
    (tc,) = struct.unpack_from(">i", r, off)
    off += 4
    if tc != 1:
        return None
    (nl,) = struct.unpack_from(">h", r, off)
    off += 2 + nl
    (pc,) = struct.unpack_from(">i", r, off)
    off += 4
    if pc != 1:
        return None
    off += 4                                     # partition index
    (ec,) = struct.unpack_from(">h", r, off)
    off += 2
    if ec != 0:
        print("FETCHERR|%s ec=%d" % (topic, ec), flush=True)
        return None
    off += 8 + 8                                 # high_watermark + last_stable_offset
    (at,) = struct.unpack_from(">i", r, off)
    off += 4
    if at > 0:                                   # 数组可能是 null(-1)，只有正数才跟着 12×n 字节
        off += 12 * at
    (rl,) = struct.unpack_from(">i", r, off)
    off += 4
    if rl <= 0:
        return b""
    return r[off:off + rl]


def read_back(topic: str, want: int = 2) -> tuple[int | None, list[dict]]:
    latest = list_offsets(topic)
    if latest is None:
        return None, []
    start = max(0, latest - want)
    data = fetch(topic, start)
    if data is None:
        return latest, []
    return latest, decode_batches(data)


def main() -> int:
    print("BROKER|%s" % (M.BROKER,), flush=True)
    try:
        av = api_versions()
        print("APIVER|fetch=%s listoffsets=%s produce=%s" % (av.get(1), av.get(2), av.get(0)), flush=True)
        if av.get(1, (0, 0))[0] > FETCH_VER or av.get(1, (0, 99))[1] < FETCH_VER:
            print("🔴|broker 不支持 Fetch v%d（范围 %s）⇒ 读数不可用" % (FETCH_VER, av.get(1)), flush=True)
            print("HBRC=3", flush=True)
            return 3
    except Exception as e:  # noqa: BLE001
        print("APIVER|拿不到 %r（继续按 v4 试）" % (e,), flush=True)

    rc = 0
    for topic in ("amp.heartbeat", "amp.heartbeat.dlq"):
        try:
            latest, batches = read_back(topic)
        except Exception as e:  # noqa: BLE001
            print("ERR|%s %r" % (topic, e), flush=True)
            rc = 3
            continue
        print("F1|OFF|%s latest=%s" % (topic, latest), flush=True)
        if latest is None:
            rc = 3
            continue
        if not batches:
            print("F2|%s 该区间没有可读批次（空主题或偏移落空）" % topic, flush=True)
            continue
        for b in batches[:2]:
            print("F2|BATCH|%s base=%s magic=%s attrs=0x%04x ts_type=%s count=%s first_ts=%s"
                  % (topic, b["base_offset"], b["magic"], b["attrs"], b["ts_type"], b["count"],
                     b.get("first_ts")), flush=True)
            for v in b["values"][:1]:
                txt = v.decode("utf-8", "replace")
                print("F2|RECORD|%s %s" % (topic, txt[:220]), flush=True)
                try:
                    d = json.loads(txt)
                    print("F2|FIELDS|%s logType=%r aic=%r keys=%s observedTimestamp=%r"
                          % (topic, d.get("logType") or d.get("log_type"), d.get("aic"),
                             sorted(d)[:10], d.get("observedTimestamp")), flush=True)
                except Exception:  # noqa: BLE001
                    print("F2|FIELDS|%s 不是单行 JSON（长度 %d）" % (topic, len(txt)), flush=True)
        if topic == "amp.heartbeat":
            ts = batches[0]["ts_type"]
            print("F3|amp.heartbeat 现存批次 timestampType=%s ⇒ %s"
                  % (ts, "照原样转发即被认（LogAppendTime）" if ts == 1 else
                     "CreateTime：转发时必须补 observedTimestamp，否则 writer:311 判 Untimed→DLQ"), flush=True)
    print("HBRC=%d" % rc, flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""轮 308c 常驻上报器：共享卷里的 `amp_access*.jsonl` **新行** → 平台 Kafka `amp.access`。

跑在 `yanban-amp-ship` 容器里（镜像＝已 load 的 yanban-literature:latest，零 build）：
    docker run -d --name yanban-amp-ship --restart unless-stopped --network yanban_default \
        -v yanban_shared-logs:/logs:ro -v /root/yanban_amp_ship:/ship \
        yanban-literature:latest python3 /ship/amp_ship_r308c.py

判据/语义（写死，改动要在提交信息里说明）：
  S1 「新行」＝**本进程启动之后**追加的行：启动时对已存在的文件把位点设在文件尾；启动之后才出现的
     文件从 0 开始转（它只可能装启动之后的记录）——与平台自己的 Fluent Bit 参考配置
     `Read_From_Head False` 同义。
  S2 位点＝{文件名: 字节偏移}，落 `/ship/amp_ship_state.json`；重启续传：不重发已转行、不丢未转行。
     只按**完整行**（以 \n 结尾）推进位点，半行留到下一轮。
  S3 逐行 Produce v3（acks=1，分区轮转）；error_code!=0 ⇒ **不推进位点**、下一轮重试；
     文件变小（被截断）⇒ 位点归零重来；文件消失 ⇒ 从状态里去掉。
  S4 每轮落盘一次状态；Kafka 连接每次新建（简单稳）；任何异常 sleep 5 再继续（常驻不许死）。
  S5 stdout 日志：每转一行 `SM|file=… off=… ok`，每 60 秒 `STAT|shipped_total=… files=…`。
只读承诺：只读 /logs（挂载为 :ro）；写只落 /ship（宿主目录）。
"""
from __future__ import annotations

import json
import os
import socket
import struct
import sys
import time

BROKER = (os.environ.get("AMP_BROKER_HOST", "wt.ioa.pub"), int(os.environ.get("AMP_BROKER_PORT", "19092")))
TOPIC = os.environ.get("AMP_TOPIC", "amp.access")
LOGS = os.environ.get("AMP_LOGS_DIR", "/logs")
STATE = os.environ.get("AMP_STATE", "/ship/amp_ship_state.json")
GLOB_PREFIX = os.environ.get("AMP_FILE_PREFIX", "amp_access")
POLL = float(os.environ.get("AMP_POLL_S", "5"))

_POLY = 0x82F63B78
_T = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ _POLY if c & 1 else c >> 1
    _T.append(c)


def crc32c(data: bytes) -> int:
    crc = 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ _T[(crc ^ b) & 0xFF]
    return crc ^ 0xFFFFFFFF


def varint(n: int) -> bytes:
    n = (n << 1) if n >= 0 else ((-n << 1) - 1)
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            break
    return bytes(out)


def kstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">h", len(b)) + b


def kreq(api_key: int, ver: int, cid: int, body: bytes, client_id: bytes = b"yanban-ship-r308c") -> bytes:
    h = struct.pack(">hhi", api_key, ver, cid) + kstr(client_id.decode())
    return struct.pack(">i", len(h) + len(body)) + h + body


def recv_exact(s: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = s.recv(n - len(buf))
        if not chunk:
            raise EOFError("closed (%d/%d)" % (len(buf), n))
        buf += chunk
    return buf


def kafka_call(api_key: int, ver: int, cid: int, body: bytes) -> bytes:
    s = socket.create_connection(BROKER, timeout=15)
    try:
        s.sendall(kreq(api_key, ver, cid, body))
        n = struct.unpack(">i", recv_exact(s, 4))[0]
        return recv_exact(s, n)
    finally:
        s.close()


def partitions_of(topic: str, cid: int) -> list[int]:
    for count_field in (0, -1):
        try:
            r = kafka_call(3, 0, cid, struct.pack(">i", count_field))
        except Exception:  # noqa: BLE001
            continue
        off = 4
        (bc,) = struct.unpack_from(">i", r, off)
        off += 4
        for _ in range(bc):
            off += 4
            (hl,) = struct.unpack_from(">h", r, off)
            off += 2
            off += hl + 4
        (tc,) = struct.unpack_from(">i", r, off)
        off += 4
        for _ in range(tc):
            off += 2
            (tl,) = struct.unpack_from(">h", r, off)
            off += 2
            name = r[off:off + tl].decode()
            off += tl
            (pc,) = struct.unpack_from(">i", r, off)
            off += 4
            plist = []
            for _ in range(pc):
                off += 2
                (pid,) = struct.unpack_from(">i", r, off)
                off += 4
                off += 4
                (rc,) = struct.unpack_from(">i", r, off)
                off += 4 + 4 * rc
                (ic,) = struct.unpack_from(">i", r, off)
                off += 4 + 4 * ic
                plist.append(pid)
            if name == topic:
                return plist
    return []


def produce(topic: str, partition: int, value: bytes, cid: int) -> int:
    """返回 error_code；异常向上抛（调用方不推进位点）。"""
    now_ms = int(time.time() * 1000)
    rec_body = (b"\x00" + varint(0) + varint(0) + varint(-1)
                + varint(len(value)) + value + varint(0))
    record = varint(len(rec_body)) + rec_body
    records_blob = struct.pack(">i", 1) + record
    after_crc = (struct.pack(">h", 0)
                 + struct.pack(">i", 0)
                 + struct.pack(">qq", now_ms, now_ms)
                 + struct.pack(">qhi", -1, -1, -1)
                 + records_blob)
    body_after_len = (struct.pack(">i", -1) + struct.pack(">b", 2)
                      + struct.pack(">I", crc32c(after_crc)) + after_crc)
    batch = struct.pack(">q", 0) + struct.pack(">i", len(body_after_len)) + body_after_len
    req_body = (struct.pack(">h", -1) + struct.pack(">h", 1) + struct.pack(">i", 10000)
                + struct.pack(">i", 1) + kstr(topic)
                + struct.pack(">i", 1) + struct.pack(">i", partition)
                + struct.pack(">i", len(batch)) + batch)
    r = kafka_call(0, 3, cid, req_body)
    off = 4
    (nt,) = struct.unpack_from(">i", r, off)
    off += 4
    (nl,) = struct.unpack_from(">h", r, off)
    off += 2 + nl
    (np_,) = struct.unpack_from(">i", r, off)
    off += 4
    (_pid, ec) = struct.unpack_from(">ih", r, off)
    return ec


def load_state() -> dict:
    try:
        return json.loads(open(STATE, encoding="utf-8").read())
    except Exception:  # noqa: BLE001
        return {"files": {}, "initialized": False}


def save_state(st: dict) -> None:
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, STATE)


def main() -> int:
    st = load_state()
    if not st.get("initialized"):
        # 首跑：已存在的文件把位点设在文件尾（Read_From_Head False 语义）
        for name in sorted(os.listdir(LOGS)):
            if name.startswith(GLOB_PREFIX) and name.endswith(".jsonl"):
                p = os.path.join(LOGS, name)
                st["files"][name] = os.path.getsize(p)
        st["initialized"] = True
        save_state(st)
        print("INIT|已存在文件位点设在文件尾：%s" % {k: v for k, v in st["files"].items()}, flush=True)
    parts: list[int] = []
    shipped = 0
    cid = 1000
    last_stat = 0.0
    while True:
        try:
            if not parts:
                parts = sorted(set(partitions_of(TOPIC, cid)))
                cid += 1
                if not parts:
                    print("WARN|拿不到 %s 分区，5s 重试" % TOPIC, flush=True)
                    time.sleep(5)
                    continue
            for name in sorted(os.listdir(LOGS)):
                if not (name.startswith(GLOB_PREFIX) and name.endswith(".jsonl")):
                    continue
                p = os.path.join(LOGS, name)
                try:
                    size = os.path.getsize(p)
                except OSError:
                    continue
                off = st["files"].get(name)
                if off is None or off > size:
                    off = 0 if st.get("initialized") else size
                if off >= size:
                    continue
                with open(p, "rb") as f:
                    f.seek(off)
                    data = f.read()
                nl = data.rfind(b"\n")
                if nl < 0:
                    continue
                chunk, consumed = data[:nl + 1], off + nl + 1
                skip_rest = False
                for line in chunk.splitlines():
                    if not line.strip():
                        continue
                    fails = 0
                    while True:
                        try:
                            ec = produce(TOPIC, parts[shipped % len(parts)], line, cid)
                            cid += 1
                        except Exception as e:  # noqa: BLE001
                            ec = None
                            print("WARN|produce 异常 %r，5s 重试（位点不推进）" % (e,), flush=True)
                        if ec == 0:
                            shipped += 1
                            break
                        fails += 1
                        if fails >= 20:
                            # 毒丸行的次序被后面的记录超越：整块停在这里，位点不推进，
                            # 别的机制（人看日志）来处置——不许静默跳过。
                            print("🔴|同一行连续 %d 次送不进（error=%s）⇒ 本轮停止推进位点，等处置"
                                  % (fails, ec), flush=True)
                            skip_rest = True
                            break
                        time.sleep(5)
                    if skip_rest:
                        break
                if skip_rest:
                    continue
                st["files"][name] = consumed
                save_state(st)
                print("SM|file=%s off=%d shipped=%d" % (name, consumed, shipped), flush=True)
            # 清理已消失的文件
            for name in list(st["files"]):
                if not os.path.exists(os.path.join(LOGS, name)):
                    del st["files"][name]
                    save_state(st)
        except Exception as e:  # noqa: BLE001 — 常驻进程不许因任何单点异常退出
            print("WARN|主循环异常 %r，5s 后继续" % (e,), flush=True)
            parts = []
            time.sleep(5)
        if time.time() - last_stat > 60:
            print("STAT|shipped_total=%d files=%s" % (shipped, sorted(st["files"])), flush=True)
            last_stat = time.time()
        time.sleep(POLL)


if __name__ == "__main__":
    sys.exit(main())

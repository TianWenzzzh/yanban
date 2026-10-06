r"""轮 308c：把**我们自己的** AMP access 记录上报到平台（`wt.ioa.pub:19092`）——第一发通道验证。

为什么要有这台：平台 docs.html 明写「外部 Agent 规划上报端点（Kafka/TLS）：wt.ioa.pub:19092」，
而排行榜（首页「梧桐智能体调用排行榜」＝`/internal/matched-stats/top`）的口径是
「统计 access 日志……按 taskId 双方匹配作为 1 次调用/被调用」——**不上报就永远数不上**（实测我们
四张榜全零、任何一颗 AIC 都没出现）。本轮先用**现成的真记录**（共享卷里 `amp_access_*.jsonl` 的尾行）
把"能不能送进去、送进去以后分区高水位涨不涨、DLQ 涨不涨"这三点量出来；常驻上报器留给下一格。

判据（跑前写死，跑完不许改口径）：
  U0 目标机现读 `data_snapshot_r302.target()`；从共享卷取指定账本文件的尾 N 行（默认
     `amp_access_yanban-literature.jsonl`，N=2）；文件/行取不到 ⇒ RC=2（仪器不成立）。
  U1 现读 amp.access 与 amp.access.dlq 的**逐分区高水位**（ListOffsets -1；不看文件、不看日志）。
  U2 逐行 Produce v3（acks=1，纯 stdlib：CRC32C＋RecordBatch v2＋zigzag varint），要求每条
     响应 error_code==0 且 base_offset 严格递增。
  U3 复读高水位：amp.access 的 Δ 必须**恰好等于行数**；amp.access.dlq 的 Δ 必须**等于 0**。
  U4 判读行 ＋ 退出码。
退出码：0＝送出且对账全过｜3＝produce 报错或对账不符（通道收下了但读数不对）｜2＝仪器/通道不成立。
🔴 申报：本台**会向平台上报我们自己的 access 记录**——这就是被测行为本身（不是"只读"），
   记录逐字取自共享卷、不改一个字节；不写线上任何文件、不重启、不动容器。
"""
from __future__ import annotations

import base64
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# 走 base64 落到宿主 /tmp 再执行（与 probe_r308_glm_timing 同款：避免引号/GBK 双坑）
SNIPPET = r'''
import hashlib, os, socket, struct, sys, time

BROKER = ("wt.ioa.pub", 19092)
TOPIC = os.environ.get("AMP_TOPIC", "amp.access")
DLQ = os.environ.get("AMP_DLQ", "amp.access.dlq")
VOL = os.environ.get("AMP_VOL", "/var/lib/docker/volumes/yanban_shared-logs/_data")
FNAME = os.environ.get("AMP_FILE", "amp_access_yanban-literature.jsonl")
NLINES = int(os.environ.get("AMP_LINES", "2"))

# ---- CRC32C（Castagnoli；Kafka RecordBatch v2 的 crc 字段要的就是它，不是 zlib.crc32）----
_POLY = 0x82F63B78
_T = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ _POLY if c & 1 else c >> 1
    _T.append(c)

def crc32c(data):
    crc = 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ _T[(crc ^ b) & 0xFF]
    return crc ^ 0xFFFFFFFF

def varint(n):
    n = (n << 1) if n >= 0 else ((-n << 1) - 1)   # zigzag
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            break
    return bytes(out)

def kstr(s):
    b = s.encode("utf-8")
    return struct.pack(">h", len(b)) + b

def kreq(api_key, ver, cid, body, client_id=b"yanban-r308c"):
    h = struct.pack(">hhi", api_key, ver, cid) + kstr(client_id.decode())
    return struct.pack(">i", len(h) + len(body)) + h + body

def recv_exact(s, n):
    buf = b""
    while len(buf) < n:
        chunk = s.recv(n - len(buf))
        if not chunk:
            raise EOFError("closed (%d/%d)" % (len(buf), n))
        buf += chunk
    return buf

def kafka_call(api_key, ver, cid, body):
    s = socket.create_connection(BROKER, timeout=15)
    try:
        s.sendall(kreq(api_key, ver, cid, body))
        n = struct.unpack(">i", recv_exact(s, 4))[0]
        return recv_exact(s, n)
    finally:
        s.close()

def partitions_of(topic, cid):
    """Metadata v0：挑出目标主题的分区号清单。"""
    for count_field in (0, -1):
        try:
            r = kafka_call(3, 0, cid, struct.pack(">i", count_field))
        except Exception:
            continue
        off = 4
        (bc,) = struct.unpack_from(">i", r, off); off += 4
        for _ in range(bc):
            off += 4
            (hl,) = struct.unpack_from(">h", r, off); off += 2
            off += hl + 4
        (tc,) = struct.unpack_from(">i", r, off); off += 4
        for _ in range(tc):
            off += 2
            (tl,) = struct.unpack_from(">h", r, off); off += 2
            name = r[off:off + tl].decode(); off += tl
            (pc,) = struct.unpack_from(">i", r, off); off += 4
            plist = []
            for _ in range(pc):
                off += 2
                (pid,) = struct.unpack_from(">i", r, off); off += 4
                off += 4
                (rc,) = struct.unpack_from(">i", r, off); off += 4 + 4 * rc
                (ic,) = struct.unpack_from(">i", r, off); off += 4 + 4 * ic
                plist.append(pid)
            if name == topic:
                return plist
    return []

def hw(partitions, topic, cid):
    """ListOffsets v1：逐分区 latest offset（高水位）。"""
    parts = struct.pack(">i", len(partitions))
    for p in partitions:
        parts += struct.pack(">iq", p, -1)
    body = struct.pack(">i", -1) + struct.pack(">i", 1) + kstr(topic) + parts
    r = kafka_call(2, 1, cid, body)
    off = 4
    (nt,) = struct.unpack_from(">i", r, off); off += 4
    out = {}
    for _ in range(nt):
        (nl,) = struct.unpack_from(">h", r, off); off += 2
        off += nl
        (np_,) = struct.unpack_from(">i", r, off); off += 4
        for _ in range(np_):
            p, ec = struct.unpack_from(">ih", r, off); off += 6
            off += 8
            (o,) = struct.unpack_from(">q", r, off); off += 8
            out[p] = (ec, o)
    return out

def produce(topic, partition, value, cid):
    """Produce v3（非 flexible）；一条记录一个 RecordBatch v2。返回 (error_code, base_offset, batch_bytes)。"""
    now_ms = int(time.time() * 1000)
    rec_body = (b"\x00" + varint(0) + varint(0) + varint(-1)
                + varint(len(value)) + value + varint(0))
    record = varint(len(rec_body)) + rec_body
    records_blob = struct.pack(">i", 1) + record
    after_crc = (struct.pack(">h", 0)                      # attributes
                 + struct.pack(">i", 0)                    # lastOffsetDelta
                 + struct.pack(">qq", now_ms, now_ms)      # base/max timestamp
                 + struct.pack(">qhi", -1, -1, -1)         # producerId/Epoch/Sequence
                 + records_blob)
    body_after_len = (struct.pack(">i", -1)                # partitionLeaderEpoch
                      + struct.pack(">b", 2)               # magic
                      + struct.pack(">I", crc32c(after_crc))
                      + after_crc)
    batch = struct.pack(">q", 0) + struct.pack(">i", len(body_after_len)) + body_after_len
    req_body = (struct.pack(">h", -1)                      # transactional_id = null
                + struct.pack(">h", 1)                     # acks
                + struct.pack(">i", 10000)                 # timeout_ms
                + struct.pack(">i", 1) + kstr(topic)
                + struct.pack(">i", 1)
                + struct.pack(">i", partition)
                + struct.pack(">i", len(batch)) + batch)
    r = kafka_call(0, 3, cid, req_body)
    off = 4
    (nt,) = struct.unpack_from(">i", r, off); off += 4
    (nl,) = struct.unpack_from(">h", r, off); off += 2
    off += nl
    (np_,) = struct.unpack_from(">i", r, off); off += 4
    (pid, ec) = struct.unpack_from(">ih", r, off); off += 6
    (base_off,) = struct.unpack_from(">q", r, off)
    return ec, base_off, len(batch)

def main():
    path = os.path.join(VOL, FNAME)
    if not os.path.exists(path):
        print("U0|NO_FILE %s" % path); return 2
    lines = [l for l in open(path, "rb").read().splitlines() if l.strip()][-NLINES:]
    if not lines:
        print("U0|EMPTY %s" % path); return 2
    print("U0|file=%s last_lines=%d last_sha256_12=%s" % (FNAME, len(lines),
          hashlib.sha256(lines[-1]).hexdigest()[:12]))
    parts = sorted(set(partitions_of(TOPIC, 41)))
    if not parts:
        print("U1|NO_PARTITIONS %s" % TOPIC); return 2
    before = hw(parts, TOPIC, 42)
    before_dlq = hw(parts, DLQ, 43)
    print("U1|topic=%s partitions=%s hw_before=%s" % (TOPIC, parts,
          {p: before.get(p, (None, None))[1] for p in parts}))
    print("U1|dlq=%s hw_before=%s" % (DLQ, {p: before_dlq.get(p, (None, None))[1] for p in parts}))
    target = parts[0]
    ok_ec, base_prev = True, None
    for i, line in enumerate(lines):
        try:
            ec, base_off, blen = produce(TOPIC, target, line, 50 + i)
        except Exception as e:
            print("U2|line=%d PRODUCE_EXC %r" % (i, e)); return 3
        inc = (base_prev is None) or (base_off > base_prev)
        print("U2|line=%d partition=%d error_code=%d base_offset=%d batch_bytes=%d monotonic=%s"
              % (i, target, ec, base_off, blen, inc))
        ok_ec = ok_ec and (ec == 0) and inc
        base_prev = base_off
    after = hw(parts, TOPIC, 44)
    after_dlq = hw(parts, DLQ, 45)
    d_ok = sum(after.get(p, (0, 0))[1] - before.get(p, (0, 0))[1] for p in parts)
    d_dlq = sum(after_dlq.get(p, (0, 0))[1] - before_dlq.get(p, (0, 0))[1] for p in parts)
    print("U3|hw_after=%s delta_total=%d (expect %d) dlq_delta=%d (expect 0)"
          % ({p: after.get(p, (None, None))[1] for p in parts}, d_ok, len(lines), d_dlq))
    good = ok_ec and d_ok == len(lines) and d_dlq == 0
    print("U4|%s" % ("OK: 记录已被平台 broker 收下（高水位涨、DLQ 未涨）" if good else "MISMATCH"))
    print("AMP_UPLOAD_RC=%s" % (0 if good else 3))
    return 0 if good else 3

sys.exit(main())
'''.strip("\n")

PASSTHROUGH = ("AMP_FILE", "AMP_LINES", "AMP_TOPIC", "AMP_DLQ", "AMP_VOL")


def main() -> int:
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    print("U0｜目标机现读：" + ds.target(), flush=True)
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("U0|🔴 SSH 通道不可用 %r ⇒ AMP_UPLOAD_RC=2" % (e,), flush=True)
        return 2

    def r(cmd, to=300):
        _, o, er = conn.exec_command(cmd, timeout=to)
        return (o.channel.recv_exit_status(), o.read().decode("utf-8", "replace"),
                er.read().decode("utf-8", "replace"))

    b64 = base64.b64encode(SNIPPET.encode("utf-8")).decode("ascii")
    rc1, _, e1 = r("printf '%%s' '%s' | base64 -d > /tmp/r308c_amp_upload.py" % b64)
    if rc1 != 0:
        print("U0|🔴 测量件没落到宿主 /tmp rc=%s err=%s ⇒ AMP_UPLOAD_RC=2" % (rc1, e1[:200]), flush=True)
        return 2
    envs = " ".join("%s=%s" % (k, os.environ[k]) for k in PASSTHROUGH if k in os.environ)
    rc2, out2, err2 = r("PYTHONUTF8=1 %s python3 /tmp/r308c_amp_upload.py" % envs)
    for line in (out2 or "").strip().splitlines():
        print(line, flush=True)
    if (err2 or "").strip():
        print("STDERR|" + err2.strip()[:400], flush=True)
    if "AMP_UPLOAD_RC=" not in (out2 or ""):
        print("判读｜🔴 没读到判定行（宿主 rc=%s）⇒ AMP_UPLOAD_RC=2" % rc2, flush=True)
        return 2
    code = 0 if "AMP_UPLOAD_RC=0" in out2 else 3
    r("rm -f /tmp/r308c_amp_upload.py")
    print("判读｜宿主 rc=%s｜临时件已清 ⇒ 见上面 AMP_UPLOAD_RC 那行（3=通道收下但读数不对）" % rc2, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())

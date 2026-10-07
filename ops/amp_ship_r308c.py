#!/usr/bin/env python3
"""轮 308c 常驻上报器：共享卷里的 AMP NDJSON **新行** → 平台 Kafka（按文件前缀分主题）。

跑在 `yanban-amp-ship` 容器里（镜像＝已 load 的 yanban-literature:latest，零 build）：
    docker run -d --name yanban-amp-ship --restart unless-stopped --network yanban_default \
        -v yanban_shared-logs:/logs:ro -v /root/yanban_amp_ship:/ship \
        yanban-literature:latest --entrypoint python3 /ship/amp_ship_r308c.py

轮 309 扩到心跳（队长交接文档验收⑤「心跳状态 unknown」的本方可控根因）：
  实测（`输出/scripts/probe_r309_handoff_baseline.py` T5）旧形状 `GLOB_PREFIX="amp_access"` 只转 access，
  而 6 个 `amp_heartbeat_*.jsonl`（各 ~24 MB、每 15 秒一颗一行）**一条都没进过 Kafka** ⇒ 平台侧那颗 AIC 的心跳
  永远是 unknown。机制在平台侧读源码确认（`monitor-server/app/heartbeat/writer.py`）：
  :53 消费 `settings.heartbeat_topic`（默认 `amp.heartbeat`）、:300 只认 `logType=="heartbeat"`、
  :305 取 `aic`、:241—254 取 observed_at_ms（LogAppendTime 优先，否则记录里的 `observedTimestamp`），
  两者都没有 ⇒ :311 `UntimedHeartbeatError` → 直接进 `amp.heartbeat.dlq`。
  主题时间戳类型现量（`输出/scripts/probe_r309_kafka_fetch.py`）：`amp.heartbeat` 现存批次 attrs=0x0008
  ⇒ **LogAppendTime** ⇒ 照原样转发就带平台侧时钟，不需要往记录里塞 `observedTimestamp`。
  分区形状现量（`输出/scripts/probe_r309_kafka_partitions.py`）：`amp.heartbeat` **1 个分区** ⇒
  C-SHARD-4 那套 murmur2(aic) 分区在这里与轮转同格，不引入。
  🔴 转发范围收窄到**在册那颗智能体**的心跳文件（理由见下面 ROUTES 那段）；平台侧读回的证据在
  `输出/证据/轮309/我方心跳在平台侧读回.log`（首版按整族转，四颗内部合成号各 17 条进了主题 ⇒ 已收窄）。

判据/语义（写死，改动要在提交信息里说明）：
  S1 「新行」＝**本进程启动之后**追加的行：启动时对已存在的文件把位点设在文件尾；启动之后才出现的
     文件从 0 开始转（它只可能装启动之后的记录）——与平台自己的 Fluent Bit 参考配置
     `Read_From_Head False` 同义。
  S1b 换代（`AMP_GEN` 变了，例如这次给路由表加心跳）时**已经存在但状态里没有**的文件按 S1 前半句
     处理＝位点设在尾巴：否则接心跳那一发会把几十万行历史心跳一次性灌进平台。
  S2 位点＝{文件名: 字节偏移}，落 `/ship/amp_ship_state.json`；重启续传：不重发已转行、不丢未转行。
     只按**完整行**（以 \n 结尾）推进位点，半行留到下一轮。
  S3 逐行 Produce v3（acks=1，该主题的分区轮转）；error_code!=0 ⇒ **不推进位点**、下一轮重试；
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
LOGS = os.environ.get("AMP_LOGS_DIR", "/logs")
STATE = os.environ.get("AMP_STATE", "/ship/amp_ship_state.json")
GEN = os.environ.get("AMP_GEN", "r309")
POLL = float(os.environ.get("AMP_POLL_S", "5"))

# 前缀 → 主题（`AMP_ROUTES` 用逗号分隔的 `前缀:主题` 覆盖）。未知前缀的文件**不转**——
# 共享卷里还有别的 NDJSON（例如平台的 smoke/metrics），把它们塞进 amp.access 会污染计数口径。
# 🔴 心跳那一格按**在册那颗智能体的文件名**收窄（`amp_heartbeat_yanban-literature*`），不是整族 `amp_heartbeat_*`：
#    卷里另有 analysis/experiment/review/writing/mcp-gateway 五份心跳，它们的 `aic` 是我方**内部合成号**
#    （ANA001.1.0000 这类），平台并没有登记过这些身份。心跳的主题进了 writer 就直接写进共享的
#    alive 读模型（`monitor-server/app/heartbeat/writer.py:305,317`）⇒ 转过去等于在平台的「在线智能体」
#    名册里造出四颗不存在的智能体。2026-10-07 首版按整族转过（实测 4 颗合成号各 17 条进了主题，
#    见 `输出/证据/轮309/我方心跳在平台侧读回.log`），本轮收窄并把这个决定钉进自测 V6。
ROUTES = tuple(
    (item.split(":", 1)[0], item.split(":", 1)[1])
    for item in os.environ.get(
        "AMP_ROUTES", "amp_access:amp.access,amp_heartbeat_yanban-literature:amp.heartbeat").split(",")
)


def topic_for(name: str) -> str | None:
    """这个文件该进哪个主题；不在路由表里 ⇒ None（不转）。"""
    if not name.endswith(".jsonl"):
        return None
    for prefix, topic in ROUTES:
        if name.startswith(prefix):
            return topic
    return None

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
            if topic_for(name):
                st["files"][name] = os.path.getsize(os.path.join(LOGS, name))
        st["initialized"] = True
        st["gen"] = GEN
        save_state(st)
        print("INIT|已存在文件位点设在文件尾：%s" % {k: v for k, v in st["files"].items()}, flush=True)
    parts_by_topic: dict[str, list[int]] = {}
    shipped = 0
    cid = 1000
    last_stat = 0.0
    # 换代标记：本轮（且只本轮）把「状态里没有」的文件按 S1 前半句设到尾巴。
    # 🔴 必须在扫完文件之后再落新 gen，否则同代里后来冒出来的文件也会被当成老文件⇒ 永远不转。
    stale_gen = st.get("gen") != GEN
    print("BOOT|gen=%s routes=%s stale_gen=%s" % (GEN, list(ROUTES), stale_gen), flush=True)
    while True:
        try:
            for name in sorted(os.listdir(LOGS)):
                topic = topic_for(name)
                if not topic:
                    continue
                if not parts_by_topic.get(topic):
                    got = sorted(set(partitions_of(topic, cid)))
                    cid += 1
                    if not got:
                        print("WARN|拿不到 %s 分区，5s 重试" % topic, flush=True)
                        time.sleep(5)
                        continue
                    parts_by_topic[topic] = got
                    print("PART|%s=%d" % (topic, len(got)), flush=True)
                p = os.path.join(LOGS, name)
                try:
                    size = os.path.getsize(p)
                except OSError:
                    continue
                off = st["files"].get(name)
                if off is None:
                    # S1b：同一代里新冒出来的文件从 0 起；换代时才出现的文件（老文件、状态里没有）设到尾巴
                    off = size if stale_gen else 0
                    st["files"][name] = off
                    save_state(st)
                    print("NEW|%s off=%d" % (name, off), flush=True)
                elif off > size:
                    off = 0
                    st["files"][name] = off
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
                            plist = parts_by_topic[topic]
                            ec = produce(topic, plist[shipped % len(plist)], line, cid)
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
                print("SM|file=%s topic=%s off=%d shipped=%d" % (name, topic, consumed, shipped), flush=True)
            # 清理：文件消失了，或**这一代的路由表已经不含它**（例如心跳从整族收窄到在册那颗）。
            # 🔴 不收窄那一支的话，状态里会一直挂着「看着像在册、其实一行都不转」的条目，
            #    下一个人读 STAT 行就会把没转的文件当成在转——这条按本轮真实发生过的情形写死。
            for name in list(st["files"]):
                if not os.path.exists(os.path.join(LOGS, name)) or not topic_for(name):
                    del st["files"][name]
                    save_state(st)
                    print("DROP|%s" % name, flush=True)
            if stale_gen:
                # 换代那一轮扫完了：此后「状态里没有」的文件只可能是刚冒出来的新文件 ⇒ 从 0 起转
                st["gen"] = GEN
                save_state(st)
                stale_gen = False
                print("GEN|换代位点已固化＝%s" % GEN, flush=True)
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

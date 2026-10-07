#!/usr/bin/env python3
"""轮 309 只读探针：我们自己的心跳**是不是真的到了平台 Kafka**（从指定偏移往下扫，逐条数 AIC）。

为什么这台是决定性的：`deploy_r309_shipper.py` 的 SM 行只证明「本方把行交给了 broker」，
不证明「平台上那条主题里存着我们的心跳、而且带的是我们的 AIC」。这里直接把 `amp.heartbeat`
从给定偏移读回来，按记录里的 `aic` 归组计数，并报每批的 timestampType——
writer 判时间就靠这一位（`monitor-server/app/heartbeat/writer.py:241`），ts_type=0 且记录里没有
`observedTimestamp` 会全数进 DLQ（:311），那种「转发了但平台一条都不认」必须在这里被抓出来。

零写入：只有 ListOffsets / Fetch。判线：
  H1 扫描区间内**至少有 1 条**记录的 aic 属于我们（`code/yanban` 各服务现役常量，现读不抄）
  H2 我们那些批次的 ts_type 必须一致且等于 1（==0 ⇒ 当场报「会被判 Untimed→DLQ」）
  H3 DLQ 的 latest 与心跳基线比不许因为我们而涨（读数照打，归因留给人）
退出码：0=H1+H2 过｜3=没扫到我们的记录（不许读成「平台没问题」）。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve()
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("fetch_probe_r309", "输出/scripts/probe_r309_kafka_fetch.py")


def our_aics() -> set[str]:
    """现役代码里出现过的我方 AIC（现读 `code/yanban` 全树，不抄第二份名单）。"""
    out: set[str] = set()
    for f in (ROOT / "code" / "yanban").rglob("*.py"):
        try:
            txt = f.read_text(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            continue
        out.update(re.findall(r"1\.2\.156\.3088\.1\.[A-Za-z0-9._-]+", txt))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", type=int, default=-1,
                    help="起始偏移；-1＝从 latest-400 起（只看最近这几分钟）")
    ap.add_argument("--max-fetch", type=int, default=25)
    a = ap.parse_args()

    latest = P.list_offsets("amp.heartbeat")
    dlq = P.list_offsets("amp.heartbeat.dlq")
    print("H0|amp.heartbeat latest=%s dlq_latest=%s" % (latest, dlq), flush=True)
    if latest is None:
        print("HB2RC=3", flush=True)
        return 3
    mine = our_aics()
    print("H0|我方在册 AIC %d 颗（现读 code/yanban）：%s"
          % (len(mine), ", ".join(sorted(x[-13:] for x in mine))), flush=True)
    off = max(0, latest - 400) if a.start < 0 else a.start

    counts: dict[str, int] = {}
    ts_types: set[int] = set()
    other_types: set[str] = set()
    scanned = 0
    for _ in range(a.max_fetch):
        data = P.fetch("amp.heartbeat", off)
        if not data:
            break
        batches = P.decode_batches(data, limit=200)
        if not batches:
            break
        last = None
        for b in batches:
            last = b["base_offset"] + max(b["count"], 1)
            if b["magic"] != 2:
                continue
            ts_types.add(b["ts_type"])
            for v in b["values"]:
                scanned += 1
                try:
                    d = json.loads(v.decode("utf-8", "replace"))
                except Exception:  # noqa: BLE001
                    continue
                aic = str(d.get("aic") or "")
                if aic in mine:
                    counts[aic] = counts.get(aic, 0) + 1
                elif aic:
                    other_types.add(aic[-4:])
        if last is None or last <= off:
            break
        off = last
        if off >= latest:
            break

    print("H1|扫描记录 %d 条（偏移区间到 %d），其中我方：\n%s"
          % (scanned, off, json.dumps({k[-13:]: v for k, v in sorted(counts.items())}, ensure_ascii=False)),
          flush=True)
    print("H1|非我方的 AIC 尾段（样本，证明这条主题大家都在用）：%s"
          % ", ".join(sorted(other_types)[:12]), flush=True)
    print("H2|批次 timestampType 集合=%s ⇒ %s"
          % (sorted(ts_types), "全部 LogAppendTime，writer 走优先级①，会被认"
             if ts_types == {1} else "🔴 含 CreateTime(0)：记录里又没 observedTimestamp ⇒ 那一批会进 DLQ"),
          flush=True)

    rc = 0
    if not counts:
        print("H1|🔴 没扫到我方心跳 ⇒ 不能读成「平台已收到」", flush=True)
        rc = 3
    if ts_types and ts_types != {1}:
        print("H2|🔴 时间戳类型不是 LogAppendTime ⇒ 需要给转发补 observedTimestamp", flush=True)
        rc = 3
    print("HB2RC=%d" % rc, flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())

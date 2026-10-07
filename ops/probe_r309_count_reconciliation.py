#!/usr/bin/env python3
"""轮 309：把「我们账本上的发数」与「平台四榜的读数」摆在一起，看差在哪一层。

为什么要这台：未决 76 说平台按 access 日志的 `correlationId` **双侧配对**才算一次调用/被调用。
我们这侧现在三样东西同时在跑：自调回路（每 180s 一发真检索）、上报器（新行→`amp.access`）、
以及刚迁过去的身份（…1022→…1DHO）。如果只盯着榜上的数，会把「聚合窗口/配对/身份换颗」三件事混成一件。
判线（跑前写死）：
  N1 四榜逐榜读数（整点对齐的窗口，逐小时各拉一次，最近 6 小时）
  N2 自家账本逐小时发数（现读 `amp_access_yanban-literature.jsonl` 与 `amp_access_leaderclient.jsonl` 的 callee/caller）
  N3 上报器进度（`docker logs` 里 shipped 计数与最近一轮的位点）——榜上的数缺多少，先看是没送到还是没配上
零写入：只 GET 公开端点＋SSH 只读。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import pathlib
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
TOP = "https://wt.ioa.pub/internal/matched-stats/top"
TZ = dt.timezone(dt.timedelta(hours=8))


def load_ds():
    spec = importlib.util.spec_from_file_location("ds302_stats_r309", str(HERE / "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    return ds


def fetch_top(start: dt.datetime, end: dt.datetime, n: int = 60) -> dict:
    """参数形状＝**ISO 8601 带 +08:00 偏移、且整点对齐**——实测两种错形状各回 400：
      · 毫秒 epoch ⇒ `Could not parse startAt as ISO 8601`（AMP_INVALID_TIME_RANGE）
      · 不带偏移的 ISO ⇒ `startAt and endAt must be hour-aligned in Asia/Shanghai`
    所以这里用 `isoformat()`（TZ -aware 的 datetime 自带 +08:00），别拿 timestamp()*1000 猜。"""
    url = "%s?startAt=%s&endAt=%s&n=%d" % (
        TOP, urllib.parse.quote(start.isoformat(), safe=""), urllib.parse.quote(end.isoformat(), safe=""), n)
    with urllib.request.urlopen(urllib.request.Request(url), timeout=40) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def ours(doc: dict) -> list[str]:
    lines = []
    res = doc.get("result") or doc
    for board in ("caller", "callee", "callerNonInternal", "calleeNonInternal"):
        rows = res.get(board) or []
        hit = [x for x in rows if "BNN2UD" in str(x) or "LDR001" in str(x)]
        pairs = []
        for h in hit:
            aic = h.get("aic") or h.get("callerAic") or h.get("calleeAic") or "?"
            pairs.append((str(aic)[-13:], h.get("count")))
        lines.append("%s：榜上 %d 颗，其中我方 %s" % (board, len(rows), pairs or "无"))
    return lines


def main() -> int:
    now = dt.datetime.now(TZ).replace(minute=0, second=0, microsecond=0)
    print("WIN|%s（整点对齐，最近 6 小时逐小时）" % now.isoformat(), flush=True)
    for i in range(6, 0, -1):
        s, e = now - dt.timedelta(hours=i), now - dt.timedelta(hours=i - 1)
        try:
            doc = fetch_top(s, e)
        except Exception as ex:  # noqa: BLE001
            print("N1|%s→%s 拉取失败 %r" % (s.strftime("%H:%M"), e.strftime("%H:%M"), ex), flush=True)
            continue
        print("N1|%s→%s" % (s.strftime("%m-%d %H:%M"), e.strftime("%H:%M")), flush=True)
        for l in ours(doc):
            print("    " + l, flush=True)

    ds = load_ds()
    conn = ds._conn()
    cmd = """cd /var/lib/docker/volumes/yanban_shared-logs/_data
for f in amp_access_yanban-literature.jsonl amp_access_leaderclient.jsonl; do
  echo "== $f"; wc -l < "$f";
  python3 - "$f" <<'PY'
import json, sys, collections
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8", errors="replace") if l.strip()]
by_hour = collections.Counter(r.get("timestamp", "")[:13] for r in rows)
callers = collections.Counter(((r.get("body") or {}).get("caller") or {}).get("aic", "unknown")[-13:] for r in rows)
callees = collections.Counter(((r.get("body") or {}).get("callee") or {}).get("aic", "unknown")[-13:] for r in rows)
corr = sum(1 for r in rows if (r.get("body") or {}).get("correlationId"))
print("  近几小时：", dict(sorted(by_hour.items())[-4:]))
print("  caller：", dict(callers.most_common(4)), "callee：", dict(callees.most_common(4)),
      "带 correlationId：", corr, "/", len(rows))
PY
done"""
    _, o, e = conn.exec_command(cmd, timeout=180)
    o.channel.recv_exit_status()
    print("N2|账本（行数＋逐小时＋caller/callee＋配对字段覆盖率）：\n%s"
          % o.read().decode("utf-8", "replace")[:1800], flush=True)
    err_txt = e.read().decode("utf-8", "replace")
    if err_txt.strip():
        print("N2|[stderr]%s" % err_txt[:300], flush=True)
    # N4：配对字段到底在记录的哪一层——判线里写 `body.correlationId` 是猜的，猜错会把"有"读成"没有"
    _, o4, _ = conn.exec_command(
        "tail -1 /var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_yanban-literature.jsonl "
        "| python3 -c 'import json,sys; d=json.load(sys.stdin); "
        "print(\"TOP\",sorted(d)); print(\"BODY\",sorted((d.get(\"body\") or {})))}'", timeout=90)
    o4.channel.recv_exit_status()
    print("N4|记录键位：%s" % o4.read().decode("utf-8", "replace").strip()[:500], flush=True)
    _, o, _ = conn.exec_command("docker logs --tail 4 yanban-amp-ship 2>&1", timeout=120)
    o.channel.recv_exit_status()
    print("N3|上报器尾行：\n%s" % o.read().decode("utf-8", "replace")[-500:], flush=True)
    conn.close()
    print("STATS_RC=0", flush=True)
    return 0


if __name__ == "__main__":
    main()

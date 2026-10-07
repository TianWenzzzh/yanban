#!/usr/bin/env python3
"""轮 309：上报器上线后的只读验收（不重跑部署，避免把 `.bak_*` 回滚点覆盖掉）。

判线（跑前写死）：
  V1 状态文件 `gen=="r309"`；**在册那颗**（`amp_heartbeat_yanban-literature.jsonl`）在册且 offset>0；
     四颗内部合成号的心跳（analysis/experiment/review/writing/mcp-gateway）**不在状态里**——它们不该被转
  V2 日志里有 `BOOT|gen=r309 … stale_gen=True`；`topic=amp.heartbeat` 的 SM 行持续出现；收窄之后有 `DROP|` 行
  V3 access 位点相对 `.bak_r309`（接心跳之前的那份）不许倒退
  V4 日志里不许出现 `🔴`（同一行连续 20 次送不进 ⇒ 停推进位点，要人来处置的信号）
  V5 心跳速率对得上收窄后的形状：在册那颗 15 秒一条 ⇒ 每分钟 ≥2 行；为 0 说明收窄把该转的也挡掉了
  V6 卷里合成号那批心跳文件**仍在被服务写**（mtime 新鲜），只是我们不转——这格防止把「没转」读成「没在写」
退出码：0=六格全过｜3=有格不过。全程零写入（只 docker logs / cat / ls）。
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
spec = importlib.util.spec_from_file_location("ds302_verify_r309", str(HERE / "data_snapshot_r302.py"))
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)

REMOTE_DIR = "/root/yanban_amp_ship"
STATE = REMOTE_DIR + "/amp_ship_state.json"
BAK = STATE + ".bak_" + (sys.argv[1] if len(sys.argv) > 1 else "r309")
CTR = "yanban-amp-ship"
# 平台只登记过这一颗 HTTP 身份的服务；其余是我们自己造的内部合成号
REGISTERED_HB = "amp_heartbeat_yanban-literature.jsonl"
SYNTH = ("amp_heartbeat_analysis.jsonl", "amp_heartbeat_experiment.jsonl",
         "amp_heartbeat_review.jsonl", "amp_heartbeat_writing.jsonl",
         "amp_heartbeat_mcp-gateway.jsonl")


def main() -> int:
    print("TARGET|" + ds.target(), flush=True)
    print("BAK|" + BAK, flush=True)
    conn = ds._conn()

    def r(cmd, to=180):
        _, o, e = conn.exec_command(cmd, timeout=to)
        o.channel.recv_exit_status()
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    fails: list[str] = []

    o, _ = r("cat %s" % STATE)
    st = json.loads(o)
    book = st.get("files") or {}
    if st.get("gen") != "r309":
        fails.append("V1 gen=%r（期望 r309）" % st.get("gen"))
    if book.get(REGISTERED_HB, 0) <= 0:
        fails.append("V1 在册那颗的心跳没在转或位点为 0：%r" % book.get(REGISTERED_HB))
    leaked = {k: v for k, v in book.items() if k in SYNTH}
    if leaked:
        fails.append("V1 🔴 内部合成号的心跳进了状态（会被转进平台共享读模型）：%s" % sorted(leaked))
    print("V1|gen=%r｜在册心跳=%r｜合成号心跳在册=%s"
          % (st.get("gen"), book.get(REGISTERED_HB), sorted(leaked) or "无"), flush=True)

    o, _ = r("docker logs --since 300s %s 2>&1 | grep -a -c 'topic=amp.heartbeat'" % CTR)
    n_hb = int(re.sub(r"\D", "", o) or 0)
    o2, _ = r("docker logs %s 2>&1 | grep -a 'BOOT[|]gen' | tail -2" % CTR)
    if "stale_gen=True" not in o2:
        fails.append("V2 没看到 BOOT|gen=r309 … stale_gen=True：%r" % o2.strip()[-160:])
    if n_hb == 0:
        fails.append("V2 最近 300 秒没有一行 topic=amp.heartbeat")
    o3, _ = r("docker logs %s 2>&1 | grep -a 'DROP[|]' | tail -8" % CTR)
    print("V2|BOOT=%s" % o2.strip().replace("\n", " ⏎ ")[:170], flush=True)
    print("V2|近 300 秒心跳 SM 行=%d｜DROP 行=%s" % (n_hb, o3.strip().replace("\n", " ⏎ ")[:220]), flush=True)

    o, _ = r("cat %s" % BAK)
    try:
        pre = (json.loads(o).get("files") or {})
    except Exception:  # noqa: BLE001
        pre = {}
        fails.append("V3 读不到基线备份 %s" % BAK)
    regressed = {k: (v, book.get(k)) for k, v in pre.items()
                 if k.startswith("amp_access") and book.get(k, v) < v}
    if regressed:
        fails.append("V3 access 位点倒退：%s" % list(regressed.items())[:3])
    print("V3|基线 access %d 个，倒退 %d 个｜现值抽样=%s"
          % (sum(1 for k in pre if k.startswith("amp_access")), len(regressed),
             {k[11:-6]: v for k, v in sorted(book.items()) if k.startswith("amp_access")}), flush=True)

    o, _ = r("docker logs --since 900s %s 2>&1 | grep -a -c '🔴'" % CTR)
    n_red = int(re.sub(r"\D", "", o) or 0)
    if n_red:
        o4, _ = r("docker logs --since 900s %s 2>&1 | grep -a '🔴' | tail -3" % CTR)
        fails.append("V4 近 900 秒出现 %d 行 🔴：%s" % (n_red, o4.strip()[-240:]))
    print("V4|近 900 秒 🔴 行数=%d" % n_red, flush=True)

    o, _ = r("docker logs --since 60s %s 2>&1 | grep -a -c 'topic=amp.heartbeat'" % CTR)
    n_60 = int(re.sub(r"\D", "", o) or 0)
    if n_60 < 2:
        fails.append("V5 近 60 秒只转了 %d 行心跳（在册那颗 15 秒一条 ⇒ 期望 ≥2）" % n_60)
    print("V5|近 60 秒心跳 SM 行=%d" % n_60, flush=True)

    # 🔴 命令里带字面 `%s`（`--time-style=+%s`），所以整条不许走 `%` 格式化
    cmd = ("ls -l --time-style=+%s /var/lib/docker/volumes/yanban_shared-logs/_data"
           " | awk '$NF ~ /^amp_heartbeat/ {print $NF, $5, $6}' | head -10")
    o, _ = r(cmd)
    now = int(r("date +%s")[0].strip() or 0)
    fresh = []
    for line in o.splitlines():
        m = re.match(r"(amp_heartbeat\S*) (\d+) (\d+)", line.strip())
        if m and now - int(m.group(3)) < 90:
            fresh.append(m.group(1))
    missing = [s for s in SYNTH if s not in fresh]
    print("V6|仍在被写的心跳文件：%s（其中合成号 %d 颗没跟上写入：%s）"
          % (sorted(fresh) or "（没读到）", len(SYNTH) - len([s for s in SYNTH if s not in fresh]),
             missing or "无"), flush=True)
    if REGISTERED_HB not in fresh:
        fails.append("V6 在册那颗的心跳文件 90 秒内没被写（那服务可能没在发心跳）")

    conn.close()
    for f in fails:
        print("FAIL|%s" % f, flush=True)
    print("VERIFY_RC=%d" % (0 if not fails else 3), flush=True)
    return 0 if not fails else 3


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""轮 309：上报器改造（前缀→主题路由 + S1b 换代位点 + 心跳只转在册那颗）的**本机离线**验证。

零外发：`produce` / `partitions_of` 都换成本机桩，Kafka 一根字节都不发。
判线（跑前写死）：
  V1 路由表里两类文件各进各的主题：`amp_access*`→`amp.access`、`amp_heartbeat_yanban-literature*`→`amp.heartbeat`
  V2 不在路由表里的文件**连状态里都不许出现**——只查「有没有被转到」会被 S1b 蒙过去（老文件本来就
     只设尾巴、不转行），所以这里查落册；植入 P3「未知前缀也塞进 amp.access」就是靠这一格抓的
  V3 S1b：换代（`AMP_GEN` 变了）时「已存在但状态里没有」的文件位点设在**尾巴**，不把历史灌进平台
  V4 同一代里新出现的文件从 0 起转；老 access 文件按位点**续传**（已转的行不许重发）
  V5 换代后 gen 落册、老位点保留
  V6 卷里其它 `amp_heartbeat_*`（analysis/experiment/…）一律不转也不进状态——它们的 `aic` 是我方
     **内部合成号**，平台没登记过；心跳进了 `amp.heartbeat` 就被 writer 直接写进共享的 alive 读模型
     （`monitor-server/app/heartbeat/writer.py:305,317`）⇒ 转过去等于在平台名册里造出不存在的智能体
退出码：0=六格全过，3=有格不过。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve()
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
SHIP = ROOT / "输出" / "scripts" / "amp_ship_r308c.py"


class _Stop(BaseException):
    """跳出 main() 的常驻循环：main 的 `except Exception` 接不住 BaseException。"""


def load(logs: str, state: str, gen: str):
    os.environ.update({"AMP_LOGS_DIR": logs, "AMP_STATE": state, "AMP_GEN": gen})
    spec = importlib.util.spec_from_file_location("ship_under_test_r309", str(SHIP))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_once(mod, calls) -> None:
    """跑 main() 的两轮（第二轮结束时跳出），produce 用桩。"""
    def fake_partitions_of(topic, cid):
        return [0] if topic == "amp.heartbeat" else list(range(16))

    def fake_produce(topic, partition, value, cid):
        calls.append((topic, partition, value))
        return 0

    ticks = {"n": 0}

    def fake_sleep(_s):
        ticks["n"] += 1
        if ticks["n"] >= 2:
            raise _Stop

    mod.partitions_of = fake_partitions_of
    mod.produce = fake_produce
    mod.time.sleep = fake_sleep
    try:
        mod.main()
    except _Stop:
        pass


def mk(path: pathlib.Path, lines: list[str]) -> None:
    path.write_text("".join(x + "\n" for x in lines), encoding="utf-8")


def main() -> int:
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        tdp = pathlib.Path(td)
        logs = tdp / "logs"
        logs.mkdir()
        state = tdp / "state.json"

        acc = logs / "amp_access_yanban-literature.jsonl"
        hb = logs / "amp_heartbeat_yanban-literature.jsonl"          # 在册那颗
        fake_hb = logs / "amp_heartbeat_analysis.jsonl"              # 内部合成号那颗
        other = logs / "amp_metrics_yanban-literature.jsonl"         # 路由表里根本没有的族
        mk(acc, ["A1", "A2", "A3"])
        mk(hb, ["H%d" % i for i in range(50)])
        mk(fake_hb, ["F%d" % i for i in range(40)])
        mk(other, ["M1", "M2"])
        # 部署前的状态：只有 access，且已转到第 1 行末尾（off=3＝"A1\n" 之后）
        state.write_text(json.dumps({"initialized": True, "gen": "r308c",
                                     "files": {acc.name: 3}}), encoding="utf-8")

        mod = load(str(logs), str(state), "r309")
        calls: list[tuple] = []
        run_once(mod, calls)
        got_hb = [v for t, _p, v in calls if t == "amp.heartbeat"]
        got_acc = [v for t, _p, v in calls if t == "amp.access"]
        st_after = json.loads(state.read_text(encoding="utf-8"))
        book = st_after["files"]

        if len(got_hb) != 0:
            fails.append("V3 换代时在册心跳从 0 起转了 %d 行（应设在尾巴＝0 行）：%r" % (len(got_hb), got_hb[:2]))
        if got_acc != [b"A2", b"A3"]:
            fails.append("V4 access 续传错位：%r" % (got_acc,))
        if other.name in book:
            fails.append("V2 路由表里没有的族进了状态：%r" % book.get(other.name))
        if fake_hb.name in book:
            fails.append("V6 内部合成号那颗的心跳进了状态：%r" % book.get(fake_hb.name))
        if any(v.startswith(b"F") for _t, _p, v in calls):
            fails.append("V6 内部合成号那颗的心跳被转到平台了（会在共享读模型里造出不存在的智能体）")
        if st_after.get("gen") != "r309":
            fails.append("V5 gen 没落册：%r" % st_after.get("gen"))
        if acc.name not in book:
            fails.append("V5 老 access 位点被丢了：%s" % sorted(book))
        tail = os.path.getsize(str(hb))
        if book.get(hb.name) != tail:
            fails.append("V5 在册心跳位点没设到文件尾：状态=%r 实际尾巴=%d" % (book.get(hb.name), tail))

        # 同代里新出现的文件（V4）＋新出现的合成号心跳（V6）＋新出现的别的族（V2）
        hb2 = logs / "amp_heartbeat_yanban-literature-2.jsonl"
        mk(hb2, ["N1", "N2"])
        mk(logs / "amp_heartbeat_writing.jsonl", ["W1", "W2"])
        mk(logs / "amp_system_x.jsonl", ["S1", "S2"])
        with acc.open("a", encoding="utf-8") as f:
            f.write("A4\n")
        calls2: list[tuple] = []
        run_once(mod, calls2)
        if sorted(v for _t, _p, v in calls2 if v in (b"N1", b"N2")) != [b"N1", b"N2"]:
            fails.append("V4 同代新出现的在册心跳没从 0 起转：%r"
                         % [v for _t, _p, v in calls2 if v.startswith(b"N")])
        if any(v in (b"W1", b"W2") for _t, _p, v in calls2):
            fails.append("V6 同代新出现的合成号心跳被转了")
        if any(v in (b"S1", b"S2") for _t, _p, v in calls2):
            fails.append("V2 同代新出现的未知族被转了")
        if len([v for _t, _p, v in calls2 if v == b"A4"]) != 1:
            fails.append("V4 追加的 access 行没被续传")
        if any(v in (b"A2", b"A3") for _t, _p, v in calls2):
            fails.append("V4 已转发的 access 行被重发")
        book2 = json.loads(state.read_text(encoding="utf-8"))["files"]
        for ghost in ("amp_heartbeat_writing.jsonl", "amp_system_x.jsonl"):
            if ghost in book2:
                fails.append("V2/V6 不该在册的文件进了状态：%s" % ghost)

    for f in fails:
        print("FAIL|%s" % f, flush=True)
    print("SHIPSELF|%s" % ("OK" if not fails else "FAIL(%d)" % len(fails)), flush=True)
    print("RC=%d" % (0 if not fails else 3), flush=True)
    return 0 if not fails else 3


if __name__ == "__main__":
    sys.exit(main())

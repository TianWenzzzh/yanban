"""把 g184 那个"TTFB 中位 22.0s"拆成段：谁吃掉了首字之前的时间（零改动产品、只走 HTTP）。

为什么做：轮 93 实测正文首字 11.9s / 整段 37.0s，轮 179 复测（g184）是 22.01s / 52.9s。
数字有了、**归因没有**——provider 熔断、上下文体量、repair 重采样三者混在一个总时长里。
按既有硬规矩（轮 86/87）：「检索时长在 1.2—13.8s 之间抖动，任何端到端 TTFB 对比都必须
**同时报检索中位数**，否则会把熔断状态的变化读成代码的功劳」。

分段口径不自己发明：SSE 是 `companion/api/router.py:71-101` 发的
`step(read doing/done) → step(search doing/done) → meta → delta* → amend? → done → step(write done)`，
步骤名共用 `event: step`，**必须按 payload 里的 `id`+`status` 分**（首版按事件名分，
三步全落在同一个 `step` 键上，检索段会静默变成 None——由 `--selfcheck` 的手算样例拦住）。

判据与退出码（**跑前写死**，跑完只填数）：
  A0 `--selfcheck` 用手算样例过解析器，不过就 RC=1 拒绝出数。
  A1 每段单独报中位数并给出占 TTFB 的比例；**最大段就是主因**，不许用"总时长变长了"当结论。
  A2 必须同时报检索段中位数（缺这一行本次读数作废）。
  A3 若 `规划到首字`（meta→首个 delta）中位 ≥10s ⇒ 首字仍要等规划把 actions 解完。
     ⚠ 2026-10-01 更正（轮 194 现读代码）：原文写的是"轮 88 杠杆②「把规划挪出去」尚未做"——**错了**。
     `mentor.plan_prefix` 早在 2026-09-22 就上线（流式读、actions 一闭合就收手），所以这一段
     已经是"挪出去之后"的形状；剩下的 ≥10s 是 actions 闭合前的解码时间本身。
     而"检索∥规划并发"按构造不可行：`normalize_plan` 要校验 `1 <= i <= n_papers`，计划必须先有论文。
     ⇒ 命中这条时别再写"把规划挪出阻塞路径"，可动的只剩：缩短规划提示词/少解码 token，
       或改证据编号契约（后者会破角标可追溯，按最高指令 6 不许为快而做）。
  A4 `papers=0` 的样本不进检索段统计，单独计数（轮 96 口径：CLARIFY 按设计不检索，
     0 篇不等于限流；混在一起会把"没检索"读成"检索慢"）。
  A5 有效样本 < 预登记 n(=轮数×3) ⇒ 打印差额并 RC=4，这份不许当预登记那场读数用。
  A6 全部样本连接层失败 ⇒ RC=2（仪器/网络问题，不是产品慢）。
  A7 对照 g184：本场 TTFB 中位 <15s ⇒ 判"上一场的高首字主要来自供给窗口"；
     ≥15s ⇒ 判"慢在链路结构"。两者动法不同，都要同时看检索段。
  RC=0 正常出数。

用法：PYTHONUTF8=1 python 输出/scripts/probe_stream_latency_split.py --selfcheck
      PYTHONUTF8=1 python 输出/scripts/probe_stream_latency_split.py [轮数]
      起跑前先跑 probe_provider_supply.py（活的源 ≥2 才继续）。
"""
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

BASE = "http://47.114.38.125:8041/companion"
CASES = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪",
]
FOLLOW_UP = "目标一年发 SCI，要近两年的英文文献，开放获取优先"

_TEE = os.environ.get("PROBE_TEE") or os.path.join(
    os.environ.get("TEMP", "."), f"probe_out_{os.path.splitext(os.path.basename(__file__))[0]}.txt")
_LINES: list[str] = []


def out(s: str = "") -> None:
    print(s, flush=True)
    _LINES.append(s)


def _dump() -> None:
    try:
        with open(_TEE, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_LINES) + "\n")
    except OSError as exc:  # 边车写不掉只影响取证，不影响读数
        print(f"[warn] 边车写入失败：{exc}", file=sys.stderr)


def parse(timed: list) -> dict:
    """[(时刻偏移秒, SSE 原始行)] → 分段时长。纯函数，`--selfcheck` 直接喂手算样例。"""
    stamp: dict[str, float] = {}
    steps: dict[str, float] = {}
    paper_count = None
    first = last = None
    deltas = chars = 0
    event = None
    done_payload: dict = {}
    for t, raw in timed:
        line = (raw or "").strip()
        if line.startswith("event:"):
            event = line[6:].strip()
            if event not in ("step", "delta"):
                stamp.setdefault(event, t)
        elif line.startswith("data:"):
            payload = line[5:].strip()
            if not payload.startswith("{"):
                continue
            try:
                ev = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if event == "step":
                steps[f"{ev.get('id')}.{ev.get('status')}"] = t
            if ev.get("count") is not None and ev.get("id") == "search":
                paper_count = ev["count"]
            if event == "meta":
                papers = ev.get("papers")
                if paper_count is None:
                    paper_count = len(papers or [])
            if "text" in ev:
                deltas += 1
                chars += len(ev["text"])
                if first is None:
                    first = t
                last = t
            if event == "done":
                done_payload = ev
    meta_at = stamp.get("meta", steps.get("search.done", 0.0))
    return {"prep": steps.get("search.doing", meta_at),
            "search": (steps["search.done"] - steps["search.doing"])
            if "search.done" in steps and "search.doing" in steps else None,
            "to_first": (first - meta_at) if first is not None else None,
            "ttfb": first if first is not None else -1.0,
            "body": (last - first) if first is not None and last is not None else None,
            "tail": (stamp["done"] - last) if last is not None and "done" in stamp else None,
            "total": stamp.get("done", -1.0),
            "deltas": deltas, "chars": chars, "paper_count": paper_count,
            "amend": "amend" in stamp,
            "degraded": bool(done_payload.get("degraded")),
            "search_error": bool(done_payload.get("search_error")),
            # 轮 180 加的闸门台账：部署前这份恒为 None（分不清"没开火"与"这版还没记"，看 extra_keys）
            "gate_fires": (done_payload.get("intent") or {}).get("extra", {}).get("gate_fires"),
            "extra_keys": sorted((done_payload.get("intent") or {}).get("extra", {}) or {})}


SELF_TIMED = [
    (0.0, "event: step"), (0.0, 'data: {"id":"read","status":"doing"}'),
    (1.0, "event: step"), (1.0, 'data: {"id":"read","status":"done"}'),
    (1.2, "event: step"), (1.2, 'data: {"id":"search","status":"doing"}'),
    (4.0, "event: step"), (4.0, 'data: {"id":"search","status":"done","count":6}'),
    (4.1, "event: meta"), (4.1, 'data: {"papers":[1,2,3,4,5,6],"project_id":"p"}'),
    (9.0, "event: delta"), (9.0, 'data: {"text":"你好"}'),
    (9.5, "event: delta"), (9.5, 'data: {"text":"，"}'),
    (12.0, "event: amend"), (12.0, 'data: {"reply":"…"}'),
    (12.1, "event: done"), (12.1, 'data: {"degraded":false,"intent":{"extra":'
                                   '{"gate_fires":{"rounds":2,"by_rule":{"no_quantity":1}}}}}'),
]
SELF_EXPECT = {"prep": 1.2, "search": 2.8, "to_first": 4.9, "ttfb": 9.0,
               "body": 0.5, "tail": 2.6, "total": 12.1, "deltas": 2, "chars": 3,
               "paper_count": 6, "amend": True, "degraded": False, "search_error": False,
               "gate_fires": {"rounds": 2, "by_rule": {"no_quantity": 1}}}


def selfcheck() -> int:
    got = parse(SELF_TIMED)
    bad = {k: (SELF_EXPECT[k], got.get(k)) for k in SELF_EXPECT
           if (round(got.get(k), 2) if isinstance(got.get(k), float) else got.get(k)) != SELF_EXPECT[k]}
    if bad:
        for key, (want, have) in bad.items():
            print(f"SELF-FAIL {key}: 期望 {want} 实得 {have}")
        print("判读：解析器与手算样例不符 ⇒ RC=1，本次不出数（A0）")
        return 1
    print(f"selfcheck：{len(SELF_EXPECT)} 项手算期望逐一对上（含闸门台账的取数路径）")
    return 0


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(r.read().decode("utf-8"))


def stream_split(pid: str, text: str) -> dict:
    req = urllib.request.Request(f"{BASE}/chat/stream",
                                 data=json.dumps({"project_id": pid, "user_text": text}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    timed = []
    with urllib.request.urlopen(req, timeout=240) as r:
        for raw in r:
            timed.append((time.time() - t0, raw.decode("utf-8", "replace")))
    return parse(timed)


def med(vals: list):
    keep = [v for v in vals if v is not None]
    return statistics.median(keep) if keep else float("nan")


def main() -> int:
    args = [a for a in sys.argv[1:]]
    if "--selfcheck" in args:
        return selfcheck()
    rounds = int(args[0]) if args and re.fullmatch(r"\d+", args[0]) else 3
    n_pre = rounds * len(CASES)
    rows = []
    for _ in range(rounds):
        for say in CASES:
            try:
                pid = post("/chat", {"user_text": say})["project_id"]
                row = stream_split(pid, FOLLOW_UP)
            except (urllib.error.URLError, OSError, KeyError, ValueError,
                    TimeoutError) as exc:  # 逐样本隔离：一条挂掉不报废整场（A5/A6 分辨靠它）
                out(f"  样本失败（连接/取数层）：{type(exc).__name__} {str(exc)[:120]}")
                continue
            rows.append(row)
            out(f"  准备 {row['prep']:5.2f}s｜检索 "
                f"{('%5.2f' % row['search']) if row['search'] is not None else '  --  '}s｜"
                f"规划到首字 {('%5.2f' % row['to_first']) if row['to_first'] is not None else '  --  '}s"
                f"‖TTFB {row['ttfb']:5.2f}s｜正文 {(row['body'] or 0):5.2f}s｜"
                f"收尾 {(row['tail'] or 0):5.2f}s‖整段 {row['total']:5.2f}s｜"
                f"{row['chars']}字/{row['deltas']}段｜papers={row['paper_count']}"
                f"｜amend={'是' if row['amend'] else '否'}｜degraded={'是' if row['degraded'] else '否'}"
                f"｜闸门 {(row['gate_fires'] or {}).get('rounds', '未记录')}轮"
                f"{(row['gate_fires'] or {}).get('by_rule') or ''}")
            _dump()   # 逐样本落盘：上一场跑到第 7 条被外力终止，整轮 3 条数据全丢（按轮落盘的代价）
    if not rows:
        out("判读：全部样本连接层失败（RC=2，仪器/网络问题，不是产品慢）")
        return 2
    out(f"\n样本 {len(rows)}/{n_pre}")
    if len(rows) < n_pre:
        out(f"判读：有效样本比预登记少 {n_pre - len(rows)} 条 ⇒ RC=4，不当预登记读数用（A5）")
        return 4

    tt = med([r["ttfb"] for r in rows])
    searched = [r for r in rows if (r["paper_count"] or 0) > 0]
    segs = {"准备(抽取+记忆)": med([r["prep"] for r in rows]),
            "检索(search 段)": med([r["search"] for r in searched]),
            "规划到首字(meta→delta)": med([r["to_first"] for r in rows])}
    out(f"TTFB 中位 {tt:.2f}s｜整段中位 {med([r['total'] for r in rows]):.2f}s"
        f"｜正文中位 {med([r['chars'] for r in rows]):.0f} 字"
        f"｜收尾(amend+落库)中位 {med([r['tail'] for r in rows]):.2f}s")
    for name, val in segs.items():
        share = (val / tt * 100) if tt > 0 and val == val else float("nan")
        out(f"  {name:24s} 中位 {val:5.2f}s｜占 TTFB {share:4.0f}%")
    out(f"A2 检索段中位数 = {segs['检索(search 段)']:.2f}s"
        f"（分母=有检索的 {len(searched)} 条；papers=0 的 {len(rows) - len(searched)} 条已排除，A4）")
    top = max(segs, key=lambda k: segs[k] if segs[k] == segs[k] else -1)
    out(f"A1 主因段 = 「{top}」，中位 {segs[top]:.2f}s")
    line = "A3 命中：首字仍要等 actions 解完（plan_prefix 已上线，这段就是解码时间本身；" \
           "检索∥规划按构造不可行——normalize_plan 要校验 1<=i<=n_papers）⇒ 只能缩规划提示词/少解码 token，" \
           "别去动配额与长度，也别为快破角标契约" \
        if segs["规划到首字(meta→delta)"] >= 10 else \
        "A3 未命中：规划段 <10s，首字时间不主要花在规划解码"
    out(line)
    out(("A7 对照 g184（22.01s）：本场 %.2fs 更低 ⇒ 先比检索段，再判上一场是否主要吃了供给窗口" % tt)
        if tt < 15 else
        ("A7 对照 g184（22.01s）：本场 %.2fs 同档 ⇒ 慢在链路结构，不是这一场运气" % tt))
    out(f"旁证：amend 开火 {sum(1 for r in rows if r['amend'])}/{len(rows)}"
        f"｜degraded {sum(1 for r in rows if r['degraded'])}/{len(rows)}"
        f"｜search_error {sum(1 for r in rows if r['search_error'])}/{len(rows)}"
        f"｜done 里 intent.extra 键 {sorted(set().union(*[set(r['extra_keys']) for r in rows]))}")
    # 闸门台账（轮 180 上线后才会有值）：把"收尾段为什么这么长"落到具体规则上
    recorded = [r for r in rows if r.get("gate_fires")]
    if not recorded:
        out("闸门台账：这条链路上没有 gate_fires ⇒ 部署还没带上轮 180 的 note_gates（或这条路径没走到 repair）")
    else:
        tally: dict[str, int] = {}
        for r in recorded:
            for k, n in r["gate_fires"].get("by_rule", {}).items():
                tally[k] = tally.get(k, 0) + n
        resampled = [r for r in recorded if r["gate_fires"].get("rounds", 0) > 0]
        clean = [r for r in recorded if r["gate_fires"].get("rounds", 0) == 0]
        out(f"闸门台账：有记录 {len(recorded)}/{len(rows)}｜重采样过 {len(resampled)} 条"
            f"｜未开火 {len(clean)} 条｜规则计数 {tally}")
        out(f"  收尾段中位：开过火 {med([r['tail'] for r in resampled]):.2f}s"
            f"（n={len(resampled)}）｜没开火 {med([r['tail'] for r in clean]):.2f}s"
            f"（n={len(clean)}）"
            + ("｜任一分母 <4 ⇒ 只作方向性对照，不据此判代价" if min(len(resampled), len(clean)) < 4 else ""))
    return 0


if __name__ == "__main__":
    ec = main()
    _dump()
    sys.exit(ec)

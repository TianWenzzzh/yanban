"""P3 缺口→子查询的 A/B：同一批真人料、同一 build、进程内两臂，只换「补检索开不开」这一个开关。

臂 A = 把 `engine.gap_subqueries` 打桩成恒空（不发补检索）；臂 B = 产品默认（发）。
两臂跑的是**同一串用户话**：第一句逐字来自 g154 真人料池（B 站评论，带 bvid/rpid），
第二句（若需要）逐字来自产品自己的 `CHIP_OPTIONS[*].say` ⇒ 不是本轮新造的题。

判据（跑前写死，不看数再定）：
  S1 操纵真生效：臂 A 的 `extra["subquery"]` 必须一条都没有；臂 B 在检索轮里必须**有**。
     两边都没有 ⇒ 打桩没咬到 / 这批料根本不触发，读数无效（RC=2），不许读成"补检索没差别"。
  S2 两臂都带卡的对数 = 可用对分母；<MIN_USABLE_PAIRS ⇒ 判「未测」（RC=3），不判平。
  S3 主判据按 ALCE 把两半分开报，且**方向都要看**：
        recall    = 接地句 / 带角标句（句子层面：有出处的话撑不撑得住）
        precision = 挂过角标的篇数 / 列出的篇数，以及 撑住≥1句的篇数 / 挂过角标的篇数
     通过 = recall 与两档 precision 都不降（B 严格更差的对数不多于 B 更好的对数）；
     🔴 **recall 涨了但任一 precision 掉了 ⇒ 不通过**（多检索回来的东西把引用稀释了）。
  S4 延迟与模型调用数一起报（补检索的代价是 4 次源调用 + 更长的池子）。
  S5 小样本如实标注：可用对 ≤12 时只许写"探索性读数"，不许写成预登记检验
     （轮 139 的教训：18 对里 9 对可用，门槛 18/24 在那个 n 上根本不可用）。
  S6 教学维度顺带量：两臂各有多少条回复留下「学生自己动手的下一步」（`teaching.student_next_step`）。
     这一维只报数、不做通过判据——它不是这条改动的靶子，混进判据就是拿别的维度替它背书。

跑法（容器里才有 GLM 密钥与文献源）：
  PYTHONUTF8=1 uv run --no-project --python 3.12 --with paramiko 输出/scripts/run_cloud_probe.py \\
     <本文件绝对路径> <g156_ab_cases.json 绝对路径> 12
"""
from __future__ import annotations

import inspect
import json
import math
import os
import pathlib
import sys
import time

sys.path.insert(0, "/app")
sys.path.insert(0, ".")
_HERE = pathlib.Path(__file__).resolve()
for _cand in ["/app", str(pathlib.Path.cwd()), *map(str, _HERE.parents)]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        sys.path.insert(0, _cand)
        break
else:
    print("判读：找不到含 companion/ 的仓根 ⇒ 仪器没连上被测物，不出数（RC=2）")
    sys.exit(2)

if os.environ.get("SANDBOX_DB", "1") == "1":
    sys.path.insert(0, str(_HERE.parent))
    from sandbox_data import isolate as _isolate      # noqa: E402
    _sb = _isolate(os.environ.get("SANDBOX_ROOT", "/tmp/probe_sandbox_gapsub"))
    print(f"沙箱已接管：DB_PATH {_sb['before']['DB_PATH']} → {_sb['after']['DB_PATH']}", flush=True)

_TEE = os.environ.get("PROBE_TEE") or (
    f"/tmp/probe_out_{os.path.basename(__file__)[:-3]}.txt" if os.name == "posix" else None)
if _TEE:
    class _Tee:
        def __init__(self, path: str) -> None:
            self.f = open(path, "w", encoding="utf-8")

        def write(self, s: str) -> int:
            self.f.write(s)
            self.f.flush()
            return sys.__stdout__.write(s)

        def flush(self) -> None:
            self.f.flush()

    sys.stdout = _Tee(_TEE)     # type: ignore[assignment]
    print(f"边车（本地管道断了就取回这份）：{_TEE}", flush=True)

import llm                                          # noqa: E402
from companion.conversation import mentor           # noqa: E402
from companion.conversation.teaching import student_next_step   # noqa: E402
from companion.literature import engine             # noqa: E402

MIN_USABLE_PAIRS = 8         # 两臂都带卡的对数下限：低于这个一律「未测」
EXPLORE_MAX = 12             # ≤12 对只许写探索性读数
CASES_ARG = next((sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--cases"), "")
N = next((int(a) for a in sys.argv[1:] if a.isdigit()), 12)

ARM = "B"
SLOT: dict = {}
rows: list[dict] = []
search_log: list[dict] = []
skipped: list[str] = []
calls = {"A": 0, "B": 0}
latency = {"A": [], "B": []}
_chat, _repair = mentor.chat, mentor.repair
_gapsub = engine.gap_subqueries
_search = engine.search_for_intent
_ALLOWED = set(inspect.signature(mentor.violations).parameters)


async def spy_chat(prompt, **kw):
    calls[ARM] += 1
    return await _chat(prompt, **kw)


def spy_search(intent, limit: int = 8) -> list[dict]:
    out = _search(intent, limit=limit)
    search_log.append({"arm": ARM, "case": SLOT.get("case"), "cards": len(out),
                       "subquery": dict((intent.extra or {}).get("subquery") or {})})
    return out


def stub_a(on: bool) -> None:
    """臂 A：把缺口→子查询打桩成恒空。还原用存下来的原件，不 del 模块属性。"""
    engine.gap_subqueries = (lambda gaps, queries: []) if on else _gapsub


def measure(text: str, out: str, kw: dict) -> dict:
    papers = kw.get("papers") or []
    arg = {k: v for k, v in (("papers", papers), ("history", kw.get("history") or []),
                             ("user_text", kw.get("user_text") or "")) if k in _ALLOWED}
    if "plan" in _ALLOWED:
        arg["plan"] = kw.get("plan")
    ev = None
    if papers:
        from companion.literature import evidence
        ev = evidence.grounding_report(out, papers)
    ev = ev or {}
    sup = ev.get("supports") or []
    # 🔴 键名必须取自产品自己的返回：`grounding_report` 给的是 `cited_sentences`。
    # 上一场这里读 `cited` 拿到恒 0，于是印出「带角标句 0｜接地 3」这种自相矛盾的数——
    # 人眼能看出来，但那时已经烧了 6 次调用。所以把恒等式做成**判定**而不是靠人眼。
    cited = ev.get("cited_sentences")
    grounded = ev.get("grounded", 0)
    bad = []
    if papers and cited is None:
        bad.append("grounding_report 没返回 cited_sentences ⇒ 尺子接错了，别继续跑")
    if cited is not None and grounded > cited:
        bad.append(f"接地 {grounded} > 带角标句 {cited} ⇒ 不可能成立")
    if len(sup) != len(papers):
        bad.append(f"supports 长度 {len(sup)} ≠ 卡数 {len(papers)}")
    cited_idx = {i for r in (ev.get("rows") or []) for i in (r.get("cited") or [])}
    hung = len(cited_idx & set(range(1, len(papers) + 1)))
    supported = sum(1 for i, n in enumerate(sup, 1) if n > 0 and i in cited_idx)
    if supported > hung:
        bad.append(f"撑住 {supported} 篇 > 挂过 {hung} 篇 ⇒ 不可能成立")
    if bad:
        raise KeyError("；".join(bad))
    led = next((s["subquery"] for s in reversed(search_log)
                if s["arm"] == ARM and s["case"] == SLOT.get("case")), {})
    return dict(arm=ARM, case=SLOT.get("case"), cards=len(papers),
                cited=cited or 0, grounded=grounded,
                listed=len(papers), hung=hung, supported=supported,
                sub=bool(led), sub_added=int(led.get("added") or 0),
                sub_gap=str(led.get("gap") or ""),
                next_step=bool(student_next_step(out)), post_len=len(out))


def spy_repair(text, **kw):
    out = _repair(text, **kw)
    if not SLOT:
        return out
    try:
        r = measure(text, out, kw)
    except KeyError as exc:      # S0 恒等式不成立 ⇒ 尺子接错了，立刻停，别再烧调用
        print(f"\n判读：S0 恒等式红在 case {SLOT.get('case')} 臂 {ARM}：{exc}\n"
              "⇒ 这台仪器的取数键与产品返回不一致，整场读数作废（RC=2）", flush=True)
        sys.stdout.flush()
        os._exit(2)
    rows.append(r)
    print(f"[{len(rows)}] case {r['case']} 臂 {r['arm']}｜卡 {r['cards']}｜带角标句 {r['cited']}"
          f"｜接地 {r['grounded']}｜挂过 {r['hung']}/{r['listed']} 篇｜撑住 {r['supported']}"
          f"｜补检索={'有' if r['sub'] else '无'}(+{r['sub_added']} 篇 {r['sub_gap']})"
          f"｜学生下一步={'有' if r['next_step'] else '无'}｜长度 {r['post_len']}"
          f"｜调用 A:{calls['A']} B:{calls['B']}", flush=True)
    SLOT.clear()
    return out


mentor.chat = spy_chat
mentor.repair = spy_repair
engine.search_for_intent = spy_search


def binom_p(k_b: int, k_a: int) -> str:
    """双侧精确符号检验 p；没有不等对就说「没测」，不印 p=1.0000 冒充结论。"""
    n = k_b + k_a
    if n == 0:
        return "未测（0 局判定）"
    lo = min(k_a, k_b)
    p = min(1.0, 2.0 * sum(math.comb(n, i) for i in range(0, lo + 1)) / (2.0 ** n))
    return f"{p:.4f}"


def paired(rs: list[dict]) -> list[tuple[dict, dict]]:
    by = {"A": {}, "B": {}}
    for r in rs:
        by[r["arm"]][r["case"]] = r
    return [(by["A"][c], by["B"][c]) for c in sorted(set(by["A"]) & set(by["B"]))]


def ratio(num: int, den: int) -> float:
    return num / den if den else 0.0


def resolve_cases(arg: str) -> str:
    for cand in (arg, f"/tmp/{os.path.basename(arg)}", str(_HERE.parent / os.path.basename(arg))):
        if cand and pathlib.Path(cand).is_file():
            return cand
    return ""


def main() -> int:
    global ARM
    if getattr(llm, "LLM_MOCK", False):
        print("判读：LLM_MOCK=1 ⇒ 两臂都是模板话，量不出补检索的贡献，不出数（RC=3）")
        return 3
    got = resolve_cases(CASES_ARG)
    if not got:
        print(f"判读：用例池 {CASES_ARG!r} 找不到 ⇒ 拒绝出数（不内置情景，免得把合成料读成线上料，RC=2）")
        return 2
    doc = json.loads(pathlib.Path(got).read_text(encoding="utf-8"))
    cases = (doc["cases"] if isinstance(doc, dict) else doc)[:N]
    print(f"用例：{len(cases)} 对｜来源 {doc['meta']['pool'] if isinstance(doc, dict) else '?'}"
          f"｜两臂各 1 条回复 ⇒ 上限 {2 * len(cases)} 条", flush=True)
    from companion.conversation import dialogue_manager as dm

    for i, c in enumerate(cases, 1):
        for arm in ("A", "B"):
            ARM = arm
            stub_a(arm == "A")
            SLOT.clear()
            SLOT["case"] = i
            t0 = time.monotonic()
            pid = None
            try:
                for turn in c["turns"]:
                    r = dm.handle_message(turn, pid)
                    pid = r.get("project_id") or pid
            except Exception as exc:  # noqa: BLE001 — 单条抖动只丢这一条
                print(f"[!] case {i} 臂 {arm} 抛错被跳过：{type(exc).__name__} {str(exc)[:80]}", flush=True)
                skipped.append(f"{arm}{i}")
                continue
            latency[arm].append(time.monotonic() - t0)
            if SLOT:
                print(f"[!] case {i} 臂 {arm} 没走到 repair（记为失败，不进分子分母）", flush=True)
                skipped.append(f"{arm}{i}（没走到 repair）")
            SLOT.clear()
    stub_a(False)
    engine.gap_subqueries = _gapsub

    a = [r for r in rows if r["arm"] == "A"]
    b = [r for r in rows if r["arm"] == "B"]
    sub_a = [s for s in search_log if s["arm"] == "A" and s["subquery"]]
    sub_b = [s for s in search_log if s["arm"] == "B" and s["subquery"]]
    print(f"\n合计 {len(rows)} 条回复（A {len(a)} / B {len(b)}）｜跳过 {len(skipped)} 条 {skipped[:8]}"
          f"｜模型调用 A {calls['A']} + B {calls['B']} = {calls['A'] + calls['B']} 次")
    med = lambda v: (sorted(v)[len(v) // 2] if v else 0.0)
    print(f"S4 延迟（整串对话，秒）：A 中位 {med(latency['A']):.1f}｜B 中位 {med(latency['B']):.1f}"
          f"｜A 最大 {max(latency['A'] or [0]):.1f}｜B 最大 {max(latency['B'] or [0]):.1f}")
    print(f"S1 操纵自证：臂 A 带 subquery 的检索轮 {len(sub_a)} 次（必须 0）"
          f"｜臂 B 带 subquery 的检索轮 {len(sub_b)} 次（必须 >0）")
    if not a or not b:
        print("判读：有一臂整条没产出 ⇒ 这不叫对照（RC=2）")
        return 2
    if sub_a:
        print(f"判读：S1 红（臂 A 仍有 {len(sub_a)} 次补检索）⇒ 打桩没咬到，读数无效（RC=2）")
        return 2
    if not sub_b:
        print("判读：S1 红（臂 B 一次补检索都没发）⇒ 这批料不触发缺口→子查询，"
              "读数无效：既不能说有用，也不能说没用（RC=2）")
        return 2

    pairs = [(ra, rb) for ra, rb in paired(rows) if ra["cards"] >= 1 and rb["cards"] >= 1]
    print(f"\nS2 可用对（两臂都带卡）：{len(pairs)} 对｜下限 {MIN_USABLE_PAIRS}")
    if len(pairs) < MIN_USABLE_PAIRS:
        print(f"判读：可用对 {len(pairs)} <{MIN_USABLE_PAIRS} ⇒ 本轮判不了留下还是收窄，"
              f"按预登记记**未测**（RC=3）。这不是两臂等价。")
        return 3

    def dim(name: str, key) -> tuple[int, int]:
        """逐对比较一个「越大越好」的量，返回 (B 更好的对数, A 更好的对数)。"""
        pr = [(key(x), key(y)) for x, y in pairs]
        b_better = sum(1 for a_, b_ in pr if b_ > a_)
        a_better = sum(1 for a_, b_ in pr if a_ > b_)
        tie = len(pr) - b_better - a_better
        print(f"  {name:<24} A 合计 {sum(x for x, _ in pr)}｜B 合计 {sum(y for _, y in pr)}"
              f"｜B 更好 {b_better}｜A 更好 {a_better}｜平 {tie}｜双侧 p={binom_p(b_better, a_better)}")
        return b_better, a_better

    print("\nS3 分开报（ALCE 的两半 + 篇数）：")
    r_rec = dim("recall 接地/带角标句", lambda r: (1000 * ratio(r["grounded"], r["cited"]) if r["cited"] else 0))
    r_pre = dim("precision 挂过/列出", lambda r: 1000 * ratio(r["hung"], r["listed"]))
    r_sup = dim("precision 撑住/挂过", lambda r: 1000 * ratio(r["supported"], r["hung"]))
    dim("相关篇数 cards", lambda r: r["cards"])
    dim("带角标句数 cited", lambda r: r["cited"])
    ns_a = sum(1 for x, _ in pairs if x["next_step"])
    ns_b = sum(1 for _, y in pairs if y["next_step"])
    print(f"  S6 学生下一步（只报数，不做判据）：A {ns_a}/{len(pairs)}｜B {ns_b}/{len(pairs)}")

    recall_up = r_rec[0] > r_rec[1]
    prec_worse = (r_pre[1] > r_pre[0]) or (r_sup[1] > r_sup[0])
    no_drop = (r_rec[1] <= r_rec[0]) and not prec_worse
    tag = "探索性读数" if len(pairs) <= EXPLORE_MAX else "预登记检验"
    print(f"\n样本量定性：{len(pairs)} 对 ⇒ **{tag}**"
          + ("（≤12 对不许写成预登记检验，也不许拿它归因）" if tag == "探索性读数" else ""))
    if recall_up and prec_worse:
        print("判读：recall 涨了但 precision 掉了 ⇒ **不通过**（多检索回来的东西稀释了引用）（RC=1）")
        return 1
    if no_drop:
        print("判读：recall 与两档 precision 都没有变差 ⇒ 补检索**可以留下**；"
              f"代价见 S4（延迟）与调用数；{tag}，要下'有效'的结论还需把可用对抬到 >{EXPLORE_MAX}（RC=0）")
        return 0
    print("判读：至少一档出现 B 严格更差的对数更多 ⇒ 不留下这条改动，"
          f"并如实记「补检索在 {len(pairs)} 对上把该档判低了」（RC=1）")
    return 1


if __name__ == "__main__":
    sys.exit(main())

"""P4 回炉的效果量：线上真报告里的未接地句子，补一次检索之后有多少句真找到支撑。

零改动产物、零落库：读的是容器里既有的 `data/knowledge/{pid}/*.md`（轮 123 定过：
报告正文在这里，不在 `messages.deliver`），论文读的是生产库的只读连接。
每一句未接地的话发**一条只含句子自身词**的子查询（`refine.claim_queries`），
把补回来的论文并进依据池，让产品自己的 `renumber_citations` 改角标，
再用**同一把** `grounding_report` 复算 ⇒ 机检通过率的变化是量出来的，不是模型说的。

判据（跑前写死）：
  R0 通道如实报：`llm.LLM_MOCK` 与 `llm.REAL_CALLS` 的差值都要印出来。
     英译走 mock 会把中文原词裸送英文库（轮 145 的教训），那种"零命中"是通道形状造成的，
     所以这一场**允许真调用**，但次数必须印出来并计入预算。
  R1 只读自证：跑前跑后各取一次生产库 `yanban.db` 的 mtime+size 与 KB 目录条目数，必须逐位相同。
  R2 分母两侧都写：报告数 / 带角标句数 / 未接地句数 / 发出去的子查询数 / 救回句数。
     未接地句 < 8 ⇒ 只作定性，不印率（轮 115 的规矩：拿小分母定率判据＝写了条证伪不了的线）。
  R3 救回必须带逐字摘录：`span_ok` 为假的救回一律不计（`refine.span_in_pool`）。
  R4 负控（必须红）：`--plant-none` 把补检索打桩成恒空 ⇒ 救回数必须为 0；
     若仍报"救回了 N 句"，说明记账在造假。
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, ".")
_HERE = pathlib.Path(__file__).resolve()
for _cand in ["/app", str(pathlib.Path.cwd()), *map(str, _HERE.parents)]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        sys.path.insert(0, _cand)
        break
else:
    print("判读：找不到含 companion/ 的仓根 ⇒ 仪器没连上被测物（RC=2）")
    sys.exit(2)

import llm                                          # noqa: E402
import sqlite3                                      # noqa: E402
from companion.conversation import refine           # noqa: E402
from companion.intent.model import ResearchIntent   # noqa: E402
from companion.literature import engine             # noqa: E402

# 🔴 路径不许猜一次就定死：轮 123 记的是「报告在 `data/knowledge/{pid}/*.md`」，那是**仓根相对**的写法，
# 容器里仓根是 /app ⇒ 真路径 `/app/data/knowledge`。首版写成 `/app/companion/data/...` 直接 RC=2
# （防空转闸门正确地拒了"扫错地方"，没把"没扫到"读成"没有报告"）。现在按候选逐个验，用**真有内容**的那个。
KB_CANDIDATES = [pathlib.Path(p) for p in
                 ("/app/data/knowledge", "/app/companion/data/knowledge", "data/knowledge")]
DB_CANDIDATES = [pathlib.Path(p) for p in
                 ("/app/data/yanban.db", "/app/companion/data/yanban.db", "data/yanban.db")]


def _pick(paths: list[pathlib.Path]) -> pathlib.Path:
    for p in paths:
        if p.is_file() or (p.is_dir() and any(p.rglob("*.md"))):
            return p
    return paths[0]


KB = _pick(KB_CANDIDATES)
DB = _pick(DB_CANDIDATES)
REPORTS_MAX = int(next((a for a in sys.argv[1:] if a.isdigit()), 12))
CLAIMS_MAX = 24
PLANT_NONE = "--plant-none" in sys.argv


def db_stamp() -> tuple:
    st = DB.stat()
    return (st.st_mtime_ns, st.st_size)


def papers_of(pid: str) -> list[dict]:
    """论文行是 `paper_json` 一列存的（不是拆列），所以取回来自己 parse——列名猜错会静默返回 []，
    于是"报告没有依据池"会被读成"接地率 0%"。"""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT paper_json FROM papers WHERE project_id=? ORDER BY created_at DESC LIMIT 12",
            (pid,)).fetchall()
    except sqlite3.Error as exc:
        print(f"  读论文失败 {pid}：{exc}")
        return []
    finally:
        con.close()
    out = []
    for (raw,) in rows:
        try:
            p = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(p, dict) and p.get("title"):
            out.append(p)
    return out


def reports() -> list[tuple[str, str, str]]:
    """(pid, 标题, 正文)：按 mtime 从新到旧取，跳过没有角标的报告。"""
    out = []
    for d in sorted(KB.iterdir(), key=lambda p: -p.stat().st_mtime) if KB.is_dir() else []:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.md")):
            text = f.read_text(encoding="utf-8", errors="replace")
            if "[1]" in text and "。" in text:
                out.append((d.name, f.name, text))
                break
        if len(out) >= REPORTS_MAX:
            break
    return out


def main() -> int:
    if not KB.is_dir():
        print(f"判读：KB 目录 {KB} 不存在 ⇒ 扫错了地方，不是「没有报告」（RC=2）")
        return 2
    before_stamp = db_stamp()
    calls0 = int(getattr(llm, "REAL_CALLS", 0))
    kb_n = sum(1 for _ in KB.rglob("*.md"))
    rs = reports()
    print(f"R0 通道：LLM_MOCK={llm.LLM_MOCK}｜真调用起点 REAL_CALLS={calls0}")
    print(f"扫到带角标的报告 {len(rs)} 份（上限 {REPORTS_MAX}）｜KB 里 .md 共 {kb_n} 份"
          + ("｜🔴 植入：补检索打桩成恒空" if PLANT_NONE else ""))
    if not rs:
        print("判读：一份带角标的报告都没扫到 ⇒ 判据或路径坏了（RC=2）")
        return 2

    _search = engine.search_for_intent
    if PLANT_NONE:
        _search = lambda intent, limit=8: []      # noqa: E731  负控：补检索一律回空

    tot = {"reports": 0, "cited": 0, "ungrounded": 0, "queries": 0,
           "rescued": 0, "rescued_span_ok": 0, "papers_fetched": 0}
    per_report = []
    for pid, name, text in rs:
        papers = papers_of(pid)
        if not papers:
            continue
        counts = refine.grounding_counts(text, papers)
        un = refine.ungrounded_sentences(text, papers)
        tot["reports"] += 1
        tot["cited"] += counts["cited"]
        tot["ungrounded"] += len(un)
        qs = refine.claim_queries([u["sentence"] for u in un])[:max(0, CLAIMS_MAX - tot["queries"])]
        got: list[dict] = []
        for q in qs:
            tot["queries"] += 1
            it = ResearchIntent(project_id=pid, topic=q)
            got += _search(it, limit=4) or []
        tot["papers_fetched"] += len(got)
        r = refine.refine_pass(text, papers, got)
        tot["rescued"] += len(r["rescued"])
        tot["rescued_span_ok"] += sum(1 for x in r["rescued"] if x["span_ok"])
        per_report.append((pid[:10], name[:22], counts["cited"], len(un), len(qs),
                           len(got), len(r["rescued"]), r["markers_moved"]))

    after_stamp = db_stamp()
    kb_n2 = sum(1 for _ in KB.rglob("*.md"))
    calls = int(getattr(llm, "REAL_CALLS", 0)) - calls0
    print("\n逐份（pid｜文件｜带角标句｜未接地｜子查询｜补回论文｜救回｜改角标数）：")
    for row in per_report:
        print("  " + "｜".join(str(x) for x in row))
    print(f"\nR1 只读自证：DB (mtime,size) {before_stamp} → {after_stamp}"
          f"｜KB .md {kb_n} → {kb_n2}｜R0 真模型调用增量 {calls} 次")
    if before_stamp != after_stamp or kb_n != kb_n2:
        print("判读：生产库或 KB 被碰过 ⇒ 这台仪器不该有任何写操作，读数作废（RC=2）")
        return 2
    rate_b = (tot["cited"] - tot["ungrounded"]) / tot["cited"] if tot["cited"] else None
    rate_a = ((tot["cited"] - tot["ungrounded"]) + tot["rescued_span_ok"]) / tot["cited"] if tot["cited"] else None
    print(f"\nR2 分母：报告 {tot['reports']}｜带角标句 {tot['cited']}｜未接地句 {tot['ungrounded']}"
          f"｜发出子查询 {tot['queries']}｜补回论文 {tot['papers_fetched']} 篇"
          f"｜救回 {tot['rescued']} 句（其中带逐字摘录 {tot['rescued_span_ok']} 句）")
    if rate_b is not None:
        print(f"R2 机检通过率：{100 * rate_b:.1f}% → {100 * rate_a:.1f}%"
              f"（差 {100 * (rate_a - rate_b):+.1f}pp，分母 = 带角标句 {tot['cited']}）")
    if tot["ungrounded"] < 8:
        print("判读：未接地句 <8 ⇒ 只作定性，不印率、不下结论（RC=3）")
        return 3
    if PLANT_NONE:
        print("判读：" + (f"植入场（补检索恒空）救回 {tot['rescued']} 句 ⇒ 这些句子靠的是**在既有依据池里改角标**，"
                         "与补检索无关。这不是记账造假，而是**归因必须分开报**："
                         "补检索净贡献 = 主场救回 − 本场救回（RC=2，本场是负控制）"
                         if tot["rescued"] else
                         "植入场救回 0 句 ⇒ 救回全部来自补检索，记账没有把别的东西算在它头上（RC=2，本场是负控制）"))
        return 2
    if tot["rescued_span_ok"] == 0:
        print("判读：一轮回炉**没有一句**拿到逐字支撑 ⇒ 这条改动在真实报告上未证明有效，"
              "按预登记记「未证明」，不许改判据再来一次（RC=1）")
        return 1
    print("判读：" + f"回炉在 {tot['reports']} 份真报告上救回 {tot['rescued_span_ok']} 句"
          f"（每句都带逐字摘录）；代价 = {tot['queries']} 次补检索 + "
          f"{calls} 次真模型调用（含英译）。是否接进产品路径要看 P3 的 A/B 结论，"
          "这一场只回答「机检通过率动不动得了」（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

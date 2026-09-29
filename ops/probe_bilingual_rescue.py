"""H3 · 线上报告里「literal 判没依据、经桥其实可救」的占比（轮 169 决策用，零写库）。

为什么要这个数：轮 165 把跨语言接地桥接到了 `/cite/context` 与 `grounding_report(bilingual=True)`，
但**报告侧的补引用/反证/重写节三条闸门仍用旧尺**（`report.py` 里 5 处 `grounding_report(...)`）。
开桥会把 true_gap 变小、coverage 变大，而这三条闸门以这些数为条件 ⇒
g68 的 7/13、g92 的 77%、g160 的 85.1→92.0 三把旧尺的含义会一起漂。
所以先量"漂多少"，再决定开不开、以及要不要重打基线。

判据（跑前写死）：
  P1 只读取数：`mode=ro` 连库，**不调产品的 get_conn()**（它会 executescript 建表 ⇒ 名义只读实际开写连接）。
     取最近 N 份报告的 markdown（`data/knowledge/{pid}/*.md`）+ 该报告自己的依据池
     （按「## 引用论文」小节顺序重建，编号 n = 该顺序里的第 n 篇；轮 155 的口径）。
  P2 逐句两算：同一句分别用 `bilingual=False` 与 `True` 跑 `grounding_report`，
     按结局分四格：literal=grounded（桥无关）、literal=true_gap && bridged=grounded（**可救**）、
     literal=misnumbered && bridged=grounded（改指对象变了）、两把尺都没依据（真没依据）。
  P3 判别力正对照：把依据池顺序轮转一格再算一遍 literal 接地率，必须塌（<原值的 1/3）；
     不塌说明这把尺此刻不区分"引的是哪一篇"，那本次读数作废（RC=2）。
  P4 结论线：可救占比 ≥ 15% ⇒ 开报告闸门值得，另起一轮重打基线；
     5%—15% ⇒ 只开"补引用"一条（它最贵：白烧一次重写）；< 5% ⇒ 判「不开」并留档。
     两把尺的差 **不许**读成"质量提升了 X%"——那是尺子换了，不是产物变了。
  P5 退出码：0=出数并给出 P4 结论；2=仪器不工作（含 P3 正对照没塌）；3=样本不足（<8 份报告）；
     5=桥取不到（MOCK/通道异常）⇒ 本场无法测，不是"占比为 0"。

跑法（容器里才有 GLM 密钥与线上库；只读，不建项目、不写库）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/run_cloud_probe.py \\
     E:/AIC智能体迁移包/输出/scripts/probe_bilingual_rescue.py 12
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sqlite3
import sys

sys.path.insert(0, "/app")
_HERE = pathlib.Path(__file__).resolve()
for _cand in ["/app", str(pathlib.Path.cwd()), *map(str, _HERE.parents)]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        ROOT = pathlib.Path(_cand)
        sys.path.insert(0, _cand)
        break
else:
    print("判读：找不到含 companion/ 的仓根 ⇒ RC=2")
    sys.exit(2)

TEE = os.environ.get("PROBE_TEE") or f"/tmp/probe_out_{_HERE.stem}.txt"
_LINES: list[str] = []


def out(msg: str = "") -> None:
    _LINES.append(str(msg))
    print(msg, flush=True)
    try:
        pathlib.Path(TEE).write_text("\n".join(_LINES) + "\n", encoding="utf-8")
    except OSError:
        pass


def ro_conn() -> sqlite3.Connection:
    """只读连接。产品自己的 `db.get_conn()` 会 executescript 建表 ⇒ 名义只读、实际开写连接。"""
    uri = f"file:{(ROOT / 'data' / 'yanban.db').as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def report_bodies(limit: int) -> list[tuple[str, str]]:
    """最近 limit 份综述报告正文（markdown 文件，不在 messages 表里——轮 117 的实测事实）。"""
    vault = ROOT / "data" / "knowledge"
    files = sorted(vault.glob("*/*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    got = []
    for p in files:
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "## 引用论文" not in text and "## 参考文献" not in text:
            continue
        got.append((p.parent.name, text))
        if len(got) >= limit:
            break
    return got


def pool_for(conn: sqlite3.Connection, pid: str, body: str) -> list[dict]:
    """依据池必须按报告自己的「## 引用论文」顺序重建：编号 n = 生成当时 citable_papers 的位置。"""
    head = re.split(r"##\s*(?:引用论文|参考文献)", body, maxsplit=1)
    if len(head) < 2:
        return []
    titles = [re.sub(r"^[\s\-*\[\]0-9.、]+", "", ln).strip()
              for ln in head[1].splitlines() if ln.strip()]
    titles = [t for t in titles if len(t) >= 8][:12]
    rows = conn.execute("SELECT paper_json FROM papers WHERE project_id=?", (pid,)).fetchall()
    by_title = {}
    for r in rows:
        try:
            p = json.loads(r["paper_json"])
        except (ValueError, TypeError):
            continue
        by_title[re.sub(r"\s+", " ", str(p.get("title") or "")).strip().lower()] = p
    out_pool = []
    for t in titles:
        key = re.sub(r"\s+", " ", re.sub(r"[《》\[\]0-9.、\-*\s]+", " ", t)).strip().lower()[:60]
        hit = next((p for k, p in by_title.items() if key[:40] and (key[:40] in k or k[:40] in key)), None)
        out_pool.append(hit or {"title": t})       # 找不到也占位：编号不许因为缺记录而整体前移
    return out_pool


def main() -> int:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 12
    from companion.literature import evidence

    out(f"=== H3 线上报告「经桥可救」占比｜计划 {limit} 份｜只读 mode=ro ===")
    conn = ro_conn()
    reports = report_bodies(limit)
    out(f"取到报告 {len(reports)} 份（vault 里带「## 引用论文」的 markdown）")
    if len(reports) < 8:
        out("判读：样本 <8 份 ⇒ RC=3（未测），不报占比")
        return 3

    cells = {"both_grounded": 0, "rescued": 0, "renumber_target_changed": 0, "still_gap": 0,
             "cited": 0, "reports": 0, "empty_pool": 0}
    sample_gap: list[str] = []
    rot_before, rot_after = [], []
    for pid, body in reports:
        pool = pool_for(conn, pid, body)
        if not pool:
            cells["empty_pool"] += 1
            continue
        plain = evidence.grounding_report(body, pool)
        bridged = evidence.grounding_report(body, pool, bilingual=True)
        if not bridged.get("bilingual"):
            out("判读：桥一个字都没取到（MOCK 或通道异常）⇒ 本场测不了，RC=5（不许读成占比 0）")
            return 5
        rows = {r["sentence"]: r["status"] for r in plain["rows"]}
        cells["cited"] += plain["cited_sentences"]
        cells["reports"] += 1
        for r in bridged["rows"]:
            before = rows.get(r["sentence"])
            if before is None:
                continue
            if before == "grounded":
                cells["both_grounded"] += 1
            elif r["status"] == "grounded":
                cells["rescued"] += 1
                if len(sample_gap) < 5:
                    sample_gap.append(r["sentence"][:70])
            elif before == "misnumbered":
                cells["renumber_target_changed"] += 1
            else:
                cells["still_gap"] += 1
        # P3 正对照：同一批正文，池子顺序轮转一格，literal 接地率必须塌
        rot = pool[1:] + pool[:1]
        rot_before.append(plain["coverage"] or 0.0)
        rot_after.append(evidence.grounding_report(body, rot)["coverage"] or 0.0)

    judged = cells["both_grounded"] + cells["rescued"] + cells["renumber_target_changed"] + cells["still_gap"]
    if not judged:
        out("判读：一句可比的带角标句都没有 ⇒ RC=3")
        return 3
    rate = 100.0 * cells["rescued"] / judged
    ob = sum(rot_before) / len(rot_before)
    oa = sum(rot_after) / len(rot_after)
    out(f"逐句四格（{cells['reports']} 份报告／{cells['cited']} 带角标句）：")
    out(f"  两把尺都接地 {cells['both_grounded']}｜经桥才救回 {cells['rescued']}｜"
        f"改指对象变了 {cells['renumber_target_changed']}｜两把尺都没依据 {cells['still_gap']}｜"
        f"无池报告 {cells['empty_pool']}")
    out(f"可救占比 = {rate:.1f}%")
    out(f"P3 正对照：原池 literal 覆盖率均值 {ob:.3f} → 池序轮转后 {oa:.3f}"
        f"（要求塌到 <{ob / 3:.3f}）")
    for s in sample_gap:
        out(f"  救回例句：{s}")
    if ob > 0.02 and oa > ob / 3.0:
        out("判读：正对照没塌 ⇒ 这把尺此刻不区分『引的是哪一篇』，本次读数作废（RC=2）")
        return 2
    if rate >= 15.0:
        verdict = "开报告闸门（另起一轮重打基线，旧读数只作历史）"
        rc = 0
    elif rate >= 5.0:
        verdict = "只开『补引用』那一条闸门（它最容易白烧一次重写），反证与重写节仍用旧尺"
        rc = 0
    else:
        verdict = "不开：可救占比 <5%，不值得让三把已发布读数换含义"
        rc = 0
    out(f"判读：RC={rc}｜{verdict}")
    out("注意：两把尺的差不许读成『质量提升 X%』——那是尺子换了，不是产物变了。")
    return rc


if __name__ == "__main__":
    sys.exit(main())

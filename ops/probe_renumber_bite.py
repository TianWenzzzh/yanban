"""轮 174 的开桥**到底有没有在真产物上咬人**（g183，只读、零报告生成）。

为什么要这一支：轮 174 把 `bilingual=True` 接进机械改指（`clean_report_with_ledger`），
离线用例证明的是"函数会照做"，**没有**证明"线上那批中文报告因此会多改指几处"。
本仓库反复栽在"改了但没咬到"（轮 166 的 plan、轮 165/172 的桥空转都是同一族），
所以开完桥必须拿真产物量一次。

判据（跑前写死）：
  N1 取数与依据池**复用 H3 那一份实现**（`probe_bilingual_rescue.report_bodies / pool_for`），
     不在这里抄第二份池子口径——抄了就会漂，两把尺对不上账时没人能判哪把对。
  N2 同一份正文跑两次 `evidence.renumber_citations`：`bilingual=False` 与 `True`，
     报 Σ字面、Σ经桥，以及**改指决策变了**的份数（分方向：经桥少几份、经桥多几份）。
     🔴 首版把开火线写成"至少一份经桥**多**改 ≥1 处"，那是对机制的单边想象：
     开桥同样会让某句被证明"本来就引对了"从而**不改**。少改与多改都是同一处机制在动，
     所以判线是"变了 ≥1 份"，两个方向分开列、不合并成一个"净收益"。
     全为 0 ⇒ 判"改了没咬到"，写进未修（不是"改动无效"，是"这批产物上看不见"）。
  N3 安全性对照（这条最重要）：把依据池换成**另一个项目的论文集**（跨项目错配）。
     🔴 首版要求"经桥改指必须恒 0"，那是**我写错的对照**：同一产品里的报告主题本来就相近
     （钓鱼检测 ↔ 图神经网络），错配池里也可能真的有一篇撑得住某句话——那种改指不是桥造的，
     字面尺碰上同样的重合一样会改。恒 0 把"桥造依据"与"主题本来就近"混成一件事，
     第一次跑就"失败"在 5 份报告上（g183 首跑），那量的是我的对照，不是机制。
     正确的对照是**同池两侧比**：同一份错配池上 `bilingual=False` 与 `True` 各跑一次，
     判线改成 `Σ经桥 ≤ Σ字面`（开桥不许在"与本报告无关的论文集"上**多**改指）。
     仍不满足 ⇒ RC=2（桥在制造依据，轮 174 的开桥要撤）。
  N4 退出码：0=出数；2=N3 不成立或桥全程没启用（空转）；3=可用报告 <5 份。

跑法（容器里才有 GLM 密钥与线上库；只读）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/run_cloud_probe.py \\
     E:/AIC智能体迁移包/输出/scripts/probe_renumber_bite.py \\
     E:/AIC智能体迁移包/输出/scripts/probe_bilingual_rescue.py 8
"""
from __future__ import annotations

import os
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, "/app")
sys.path.insert(0, str(_HERE.parent))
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


def main() -> int:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8
    try:
        import probe_bilingual_rescue as rescue        # N1：池子口径只有一份
    except Exception as exc:  # noqa: BLE001
        out(f"判读：取不到 H3 那份实现（{type(exc).__name__}: {exc}）⇒ 不抄第二份，RC=2")
        return 2
    from companion.literature import evidence

    out(f"=== 轮 174 开桥的咬合检查（g183）｜最多 {limit} 份｜只读 ===")
    conn = rescue.ro_conn()
    reports = rescue.report_bodies(limit * 3)
    usable = []
    for pid, body in reports:
        pool = rescue.pool_for(conn, pid, body)
        if len(pool) >= 2 and evidence.renumber_citations(body, pool)[1] is not None:
            usable.append((pid, body, pool))
        if len(usable) >= limit:
            break
    out(f"可用报告 {len(usable)} 份（池子 ≥2 篇）")
    if len(usable) < 5:
        out("判读：可用 <5 份 ⇒ RC=3，不出结论")
        return 3

    lit_sum = brd_sum = 0
    changed = less = more = 0
    bridge_on = 0
    for pid, body, pool in usable:
        _t1, lit = evidence.renumber_citations(body, pool)
        _t2, brd = evidence.renumber_citations(body, pool, bilingual=True)
        lit_sum += lit
        brd_sum += brd
        changed += int(brd != lit)
        less += int(brd < lit)
        more += int(brd > lit)
        bridge_on += int(evidence.needs_gloss(body))
        out(f"  {pid}：字面改指 {lit}｜经桥改指 {brd}｜差 {brd - lit:+d}｜该起桥={'是' if evidence.needs_gloss(body) else '否'}")

    # N3 安全性对照：跨项目错配池上，字面与经桥**两侧都跑**，判"开桥不许多改指"
    lit_f = brd_f = 0
    worse = []
    for i, (pid, body, _pool) in enumerate(usable):
        other = usable[(i + 1) % len(usable)][2]
        _t, fl = evidence.renumber_citations(body, other)
        _t, fb = evidence.renumber_citations(body, other, bilingual=True)
        lit_f += fl
        brd_f += fb
        if fb > fl:
            worse.append((pid, fl, fb))
    out(f"N3 跨项目错配池：Σ字面 {lit_f}｜Σ经桥 {brd_f}｜经桥更多的份数 {len(worse)}/{len(usable)} {worse}")
    if bridge_on == 0:
        out("判读：没有一份报告真的起桥（通道异常或 needs_gloss 判假）⇒ RC=2，不许读成'改了没咬到'")
        return 2
    if brd_f > lit_f:
        out(f"判读：错配池上开桥**多**改了角标（{brd_f} > {lit_f}）⇒ 桥在制造依据，轮 174 的开桥要撤（RC=2）")
        return 2
    out(f"汇总：Σ字面 {lit_sum}｜Σ经桥 {brd_sum}｜改指决策变了的 {changed} 份"
        f"（经桥少 {less}／经桥多 {more}）")
    if changed == 0:
        out("判读：RC=0｜这批产物上**没咬到**（每份的改指结果与开桥前逐字相同）⇒ 记进未修，别写'已生效'")
    else:
        out("判读：RC=0｜开桥**咬到了**（改指决策变了 " + str(changed) + " 份）。方向照实读："
            "少改 ≠ 桥失灵，而是那句经桥被证明**本来就引对了**、程序不该再动它；"
            "多改 = 字面尺漏掉的错引被翻出来。两种是同一处机制在动，按份数列出不合并。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

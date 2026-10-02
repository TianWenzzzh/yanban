r"""轮 244 Step 2：把「台账说第二轮不薄、盘上交付正文却零痕迹」这条矛盾逐条排除或坐实。

现场（`输出/_logs/r244_zero_mark_mechanism.log` 的 F 段，线上只读量到）：
  id=2679 pid=9c7b901d83f8 stamp=2026-10-02T12:44：gate_fires={rounds=2, by_rule={multi_question:1,
  no_citation:1, no_quantity:1}}，`clean_deletions` 是**空字典**，而该行正文（宽尺与闸门窄尺都）零痕迹。
两条被测侧读数打架：闸门说"第二轮量到时它带痕迹"，库里那一版说"没有"。本探针用本地纯函数（零模型调用）
排掉两条候选，剩下的那一条指向已登记的未决 25。

判据（跑之前按现读源码写死；出处都在这份文件里，不凭记忆）
  N1 `evidence.renumber_citations` 只改号**不删号**：越界 `[9]` 原样留（`companion/literature/evidence.py:477-485`
     两处 `return m.group(0)`，注释自己写着「超范围的交给 strip_dangling_citations 处理」）⇒ 它不是"改完不记账的删除通道"。
  N2 真删号那一步**在账上**：`strip_chain` 的 `if text != before: drops[...] = ...`（`mentor.py:422-425`）
     覆盖 `strip_dangling_citations`，且 `note_deletions` 连空字典都写（`mentor.py:437` 的 docstring 明写）
     ⇒ 线上那个空字典读成「链跑了、一条没删」，不是「这条路没记」。这一条关掉"被删掉了"候选。
  N3 《篇名》在 renumber 的处理面之外（`fix()` 第一行 `\[\d{1,2}\]` 不命中就原样返回）⇒ 整链也不动它。
  N4 分辨力：同一条越界号文本，renumber 之后 `[9]` 仍在、整链之后 `[9]` 已删 ⇒ 两腿必须不同，
     相同就是空跑（尺子没量到东西）。
  N5 正向对照必须闭嘴：范围内且撑得住的 `[1]` 走完两条腿都不动、账为空。
  🔴 papers 必须 ≥2：`evidence.py:457-459` 在 `len(ps) < 2` 时直接原样返回 ⇒ 单篇会让 N1/N2 全都"不动"，
     看着像"通道被证伪"其实是空跑（这条是现读源码救回来的，不是猜）。

退出码：0＝N1—N5 全成立（两条候选被关掉）；2＝有断言不成立或 N4 没分开（此时不给任何结论）；
4＝产品函数 import 不到＝仪器没连上被测物。
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

REPO = Path("E:/AIC智能体迁移包/code/yanban")
sys.path.insert(0, str(REPO))
LOG = Path("E:/AIC智能体迁移包/输出/_logs/r244_renumber_eats_marks.log")
PAPERS = [
    {"title": "Multi-Robot Coverage Path Planning with Deep Reinforcement Learning",
     "abstract": "coverage path planning improves area coverage"},
    {"title": "Survey of Marine Debris Detection Using Computer Vision",
     "abstract": "marine debris detection with vision models"},
]
OUT_OF_RANGE = "这篇讲多机器人覆盖路径规划 [9]。另一篇做海洋垃圾检测，思路完全不同，值得一读。"
SUPPORTED = "这篇讲多机器人覆盖路径规划 [1]。另一篇做海洋垃圾检测，思路完全不同，值得一读。"
BOOK_FORM = "《Survey of Marine Debris Detection Using Computer Vision》给出视觉检测路线。另一篇走强化学习。"
lines: list[str] = []


def sh(s: str) -> None:
    print(s, flush=True)
    lines.append(s)


def main() -> int:
    sh("=== 轮 244 Step 2：renumber 删不删号 & 删除链记不记账（本地纯函数、零模型调用）===")
    try:
        from companion.conversation import mentor
        from companion.literature import evidence
    except Exception as ex:
        sh(f"🔴 产品函数 import 不到：{ex!r} ⇒ RC=4（仪器没连上被测物，不是产品结论）")
        return 4
    sh(f"  现读：papers={len(PAPERS)} 篇（<2 时 renumber 直接原样返回）｜mentor.REPAIR_ROUNDS={mentor.REPAIR_ROUNDS}")

    def legs(text: str) -> dict:
        rn, changed = evidence.renumber_citations(text, PAPERS)
        intent = types.SimpleNamespace(extra={}, project_id="r244-local-fixture")
        final = mentor.strip_chain(text, intent=intent, papers=PAPERS, user_text="讲讲这两篇")
        return dict(rn=rn, changed=changed, final=final,
                    dels=dict(intent.extra.get("clean_deletions") or {}),
                    key_in_rn="[9]" in rn, key_in_final="[9]" in final,
                    wrote_key="clean_deletions" in intent.extra)

    a = legs(OUT_OF_RANGE)
    b = legs(SUPPORTED)
    c = legs(BOOK_FORM)
    sh(f"  越界号那格：renumber 后 [9] 在={a['key_in_rn']}（改动数={a['changed']}）｜整链后 [9] 在={a['key_in_final']}"
       f"｜删过的章={a['dels'] or '空'}｜clean_deletions 这个键写过={a['wrote_key']}")
    sh(f"  正向对照（撑得住的 [1]）：整链改写字节={b['final'] != SUPPORTED}｜删过的章={b['dels'] or '空'}")
    sh(f"  《》那格：renumber 改写字节={c['rn'] != BOOK_FORM}｜整链改写字节={c['final'] != BOOK_FORM}"
       f"｜删过的章={c['dels'] or '空'}")
    dangling_only = mentor.strip_dangling_citations(OUT_OF_RANGE, PAPERS)
    checks = [
        ("N1 renumber 不删号（越界 [9] 走完 renumber 仍在、改动数为 0）",
         a["key_in_rn"] and a["changed"] == 0),
        ("N2 删号那一步在账上（整链把 [9] 删了，且 clean_deletions 记了 strip_dangling_citations）",
         (not a["key_in_final"]) and list(a["dels"]) == ["strip_dangling_citations"]),
        ("N2b note_deletions 连没删都写（正向对照那格键在、值为空字典）",
         b["wrote_key"] and not b["dels"]),
        ("N3 renumber 与整链都不动《》（这条通道不解释《》的消失）",
         c["rn"] == BOOK_FORM and c["final"] == BOOK_FORM),
        ("N4 分辨力：同一格文本 renumber 留着 / 整链删掉 ⇒ 两腿量的不是同一件事",
         a["key_in_rn"] and not a["key_in_final"]),
        ("N5 正向对照闭嘴：撑得住的 [1] 整链不动字节", b["final"] == SUPPORTED),
        ("N6 单把 strip_dangling_citations 拿出来也删 [9]（不依赖整链，防'账是别人记的'式误读）",
         "[9]" not in dangling_only),
    ]
    for label, v in checks:
        sh("  " + ("✓ " if v else "🔴 ") + label)
    rc = 0 if all(v for _, v in checks) else 2
    sh("判读：" + ("『被删除链悄悄吃掉』与『renumber 悄悄改没』两条候选都被关掉——真删会记账、renumber 不删，"
                  "所以线上那条空字典读成『这一轮一条没删』。剩下的解释：`repair()` 是「先量、违规才重采样」，"
                  f"预算（REPAIR_ROUNDS={mentor.REPAIR_ROUNDS}）用尽时交回的最后一版从未进过 violations"
                  "＝轮 235 已证的第 3 型（未决 25），本轮给它补上可追溯轴的第一例（n=1）"
                  if rc == 0 else "有断言不成立 ⇒ 两条候选都不下结论，先修仪器")
       + f"｜RC={rc}")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())

"""轮 238 · 未决 21 欠的第二格：疑似漂的行号引用里，哪些是**现役引用**、哪些只是**历史叙事**（只读、零网络）。

为什么还要量这一格：未决 21 的两条修法（改成符号名 / 加「符号名→行号」对账门）都写着"要先量受影响种群"，
而轮 235 那份只量到「疑似漂 15 条」为止。真正决定改动面的是这一刀：
本仓自己的口径是「**历史叙事里的行号（轮 X 当时读到）不动**」（写在 RUNTIME_STATE 轮 216 那段与未决 21 正文里），
所以漂的 15 条不必都得改。

复用什么（不另造第二把尺）：判"漂"完全交给轮 235 那支 `probe_r235_doc_line_refs.py::classify`
（同一份符号识别、同一个 ±2 行"附近仍含该符号"的界），本文件只对它已经判成「疑似漂」的那些条目再分一刀。

判线（跑前写死）：
  K1 现役＝该引用所在**段落**（从上一个 `## ` 标题到下一个 `## ` 标题）里**不含** `轮 \\d+`；
  K2 历史＝同段含 `轮 \\d+`（含本行自己写着「轮 X 当时读到」那类）⇒ 按本仓口径不动它；
  K3 拿不准＝该 `文件:行号` 串在文档里出现 ≠1 次 ⇒ 定位不到是哪一处，单独计数、两边都不算；
  K4 尺子自证：三格夹具（含轮号的段／不含轮号的段／同名串出现两次）必须各判对，不过 ⇒ RC=2（分布作废）；
  K5 疑似漂种群 < 5 ⇒ RC=3（这份分布不充当读数，既不读成"改不动几条"也不读成"要改一大片"）。

退出码：0 分布成立｜3 种群不足｜2 仪器没连上或自证不过。
读数落 `输出/_logs/r238_line_ref_class.log`——**不动**轮 235 那份（`docs/UNDERMIND_BORROW.md` 的未决 21 那行引用着它）。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import probe_r235_doc_line_refs as base      # 复用同一把尺：CITE / resolve / define_lines / classify

OUT = HERE.parents[1] / "输出" / "_logs" / "r238_line_ref_class.log"
DOCS = [base.ROOT / "docs" / n for n in
        ("RUNTIME_STATE.md", "UNDERMIND_BORROW.md", "ITERATION_LOG.md", "TOOLS.md",
         "YANBAN2_V2_UPGRADE_REPORT.md", "YANBAN_2_FINAL_REPORT.md")]
ROUND_IN_SECTION = re.compile(r"轮\s*\d+")


def section_of(lines: list[str], idx: int) -> str:
    """该行的"段"＝上一处 `## ` 标题到下一处 `## ` 标题之间的全部文本（含标题自身）。"""
    start = 0
    for i in range(idx, -1, -1):
        if lines[i].startswith("## "):
            start = i
            break
    end = len(lines)
    for j in range(idx + 1, len(lines)):
        if lines[j].startswith("## "):
            end = j
            break
    return "\n".join(lines[start:end])


def split_drift(text: str, drift: list[str]) -> tuple[list[str], list[str], list[str]]:
    live: list[str] = []
    history: list[str] = []
    unsure: list[str] = []
    lines = text.splitlines()
    for item in drift:
        m = re.match(r"([\w./\-]+\.py):(\d+) 符号 `([^`]+)`", item)
        if not m:
            unsure.append(item + "（清单行形状不认识 ⇒ 不判）")
            continue
        needle = f"{m.group(1)}:{m.group(2)}"
        hits = [i for i, ln in enumerate(lines) if needle in ln]
        if len(hits) != 1:
            unsure.append(f"{needle} 在该文档里出现 {len(hits)} 次 ⇒ 定位不到是哪一处（K3 不判）")
        elif ROUND_IN_SECTION.search(section_of(lines, hits[0])):
            history.append(needle)
        else:
            live.append(needle)
    return live, history, unsure


def selfcheck() -> tuple[bool, str]:
    text = ("## 轮 216 追加\n- 当时读到 `mentor.py:1010` 就是那行\n\n"
            "## 现役工具表\n- 现在在 `mentor.py:2030`\n\n"
            "## 别的\n- 重复串 `mentor.py:2031` 一处\n- 又一处 `mentor.py:2031`\n")
    drift = [f"mentor.py:1010 符号 `x` 定义在 :1，且该行附近不含这个名字",
             "mentor.py:2030 符号 `x` 定义在 :1，且该行附近不含这个名字",
             "mentor.py:2031 符号 `x` 定义在 :1，且该行附近不含这个名字"]
    live, hist, unsure = split_drift(text, drift)
    if live != ["mentor.py:2030"] or hist != ["mentor.py:1010"] or len(unsure) != 1:
        return False, f"夹具应判 现役1/历史1/拿不准1，实得 现役{live} 历史{hist} 拿不准{len(unsure)}"
    if base.selfcheck()[0] is not True:
        return False, f"复用的那把尺自证不过：{base.selfcheck()[1]}"
    return True, (f"三格各判对（段内含轮号⇒历史、段内无轮号⇒现役、串出现两次⇒拿不准），"
                  f"且轮 235 那把尺的自证仍通过：{base.selfcheck()[1]}")


def main() -> int:
    ok, why = selfcheck()
    if not ok:
        print(f"尺子自证失败 ⇒ 判读作废（RC=2，既不读成「要改一大片」也不读成「没几条」）：{why}")
        return 2
    print(f"自证：{why}")
    total_live: list[str] = []
    total_hist: list[str] = []
    total_unsure: list[str] = []
    for p in DOCS:
        if not p.is_file():
            print(f"仪器没连上被测物：{p} 不在盘上 ⇒ RC=2")
            return 2
        text = p.read_text(encoding="utf-8", errors="replace")
        (_same, _near, n_drift, _unk), drift = base.classify(text, base.ROOT)
        if n_drift != len(drift):
            print(f"{p.name}：分类条数 {len(drift)} 与计数 {n_drift} 不符 ⇒ 复用的那把尺形状变了，判读作废")
            return 2
        live, hist, unsure = split_drift(text, drift)
        total_live += [f"{p.name} {x}" for x in live]
        total_hist += [f"{p.name} {x}" for x in hist]
        total_unsure += [f"{p.name} {x}" for x in unsure]
        print(f"{p.name}\t疑似漂={n_drift}\t现役={len(live)}\t历史={len(hist)}\t拿不准={len(unsure)}")
    n = len(total_live) + len(total_hist) + len(total_unsure)
    if n < 5:
        print(f"判读：疑似漂种群只有 {n} 条（地板 5）⇒ 这份分布不充当读数，RC=3")
        return 3
    print(f"合计：疑似漂 {n} 条 ⇒ 现役 {len(total_live)}／历史 {len(total_hist)}／拿不准 {len(total_unsure)}")
    for x in total_live:
        print(f"    现役：{x}")
    for x in total_unsure:
        print(f"    拿不准：{x}")
    print("判读：分布成立（现役那几条才是两条修法共同的受影响面；历史那部分按本仓口径不动）RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

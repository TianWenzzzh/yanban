"""轮 242 Step 2b：**换版角标尺**回放那 8 份原始应答（零模型调用）——旧尺读成"无角标"的那些样本里，
呈现面其实长了角标，只是形态不是我枚举的那一种。

起因（现读 `输出/_logs/r242_search_round_live.log` 样本 2，pid=2dfb7ab18fbf）：正文里有
「找到至少3篇相关文献 [1, 2, 3]」，而 P2a 那把算术尺印出来是 `角标=无`。尺子只认
`[n]`／`【n】`／`#paper-n` 三种**单号**形态 ⇒ 合并形态 `[1, 2, 3]` 整个掉出分子。
这与轮 236 那条同族：**尺子的分子必须按呈现面能长成的样子枚举，不是按我写代码时想的写法**。

🔴 这是修分辨力，不是放宽判据：P2a 的语义原样不动（"标号 ⊆ 1..len(papers)"），只是把
"什么算一颗角标"补全。旧尺/新尺两个计数**同屏并列、不合并**（轮 240 口径：换版不合并）。

顺带查产品侧四处解析器（`no_citation` 的认角标尺／报告改指尺／产物数角标并出链／气泡出可点锚点）
是不是也只认单号 —— 不靠读源码文本猜，而是**把每处真正的 pattern 取出来现编现试**。

预登记（跑前写死）：
  FIX 尺子自证（任一不过 ⇒ RC=2，两把尺的计数作废、什么都不读）：
    F1 新旧必须分得开：`文献 [1, 2, 3]` ⇒ 新尺 = [1,2,3]，旧尺 = []（证明差别是真的）
    F2 千分位不得当角标：`27,875 个节点和 1,679 个类别`（不带括号）⇒ 新尺 = []
       🔴 这条不是摆设：这批正文里就有这两个数，宽尺一旦漏了方括号约束就会把它们数进来。
    F3 宽尺必须有牙：papers=3、正文 `见 [2, 5]。` ⇒ 新尺越界 = {5} 且 旧尺越界 = {}
       （证明换版给 P2a 补上的是"能抓到"，不是"多念几个数"）
    F4 等价对照：单号形态两把尺逐字相同：`见[2]与【5】，另见#paper-9 与 [12]`
    F5 取 pattern 那台仪器本身要分得开：喂一条**已加宽**的 pattern 必须报「认得合并形态」，
       喂一条单号 pattern 必须报「不认」——否则 J4 那格"四处都只认单号"可能是恒真。
  判读（只读，不新增任何模型调用）：
    J1 逐样本印 papers 数、旧尺号集、新尺号集、两把尺各自的越界集。
    J2 「盲区样本数」＝旧尺读成 0 颗而新尺读到 ≥1 颗的样本数（本轮主读数）。
    J3 「新尺越界样本数」＝按 P2a 原语义在宽尺下重跑的那格。
    J4 四处产品解析器：各自 pattern 现编现试，印「认单号 / 认合并形态」两格布尔。
       任何一处取不到 pattern ⇒ RC=2（不许凭记忆写"四处都只认单号"）。
  N：原始应答必须正好 8 份；不足 8 ⇒ RC=2（批量没跑满预登记的 n，本探针不判）。
退出码：0 = 尺子自证全过且新尺越界 0 例｜3 = 新尺抓到 ≥1 例越界（逐例印 pid）｜
       2 = 自证不过／原始应答不足／某处产品解析器取不到 pattern。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
RAW_DIR = ROOT / "输出" / "_scratch" / "tmp_r242_live"
LOG = ROOT / "输出" / "_logs" / "r242_mark_forms.log"
NB = 8
YANBAN = ROOT / "code" / "yanban"

MERGED = "这句话的依据 [1, 2, 3]。"
SINGLE = "这句话的依据 [2]。"

# 旧尺：与 probe_r242_search_round_live.py:70-74 逐字同形（刻意复制而不是 import，
# 是为了让"上一批印出来的那格"和"这里回放用的那格"是同一把尺，不是我的转述）。
NARROW = re.compile(r"\[(\d{1,3})\]|【(\d{1,3})】|#paper-(\d{1,3})")
# 新尺：多号合并形态。方括号仍是必须的（F2 就靠它挡千分位）。
SEQ = r"\d{1,3}(?:\s*[,，、]\s*\d{1,3})*"
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(" + SEQ + r")】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")


def marks_narrow(text: str) -> list[int]:
    return [int(next(g for g in groups if g)) for groups in NARROW.findall(text)]


def marks_wide(text: str) -> list[int]:
    out = []
    for a, b, c in WIDE.findall(text):
        for part in SEP.split(a or b or c):
            if part.strip():
                out.append(int(part.strip()))
    return out


def dangling(marks: list[int], n_papers: int) -> list[int]:
    return sorted({m for m in marks if not (1 <= m <= n_papers)})


def sh(line: str) -> None:
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def recognises(pat_text: str) -> tuple[bool, bool]:
    """把 pattern 源码文本现编现试：返回（认单号, 认合并形态）。"""
    p = re.compile(pat_text)
    return bool(p.search(SINGLE)), bool(p.search(MERGED))


def extract_py_pattern(path: Path, name: str) -> str | None:
    """取 `NAME = re.compile(r"...")` 里那个原始模式串。"""
    src = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(re.escape(name) + r"\s*=\s*re\.compile\(\s*r?[\"'](.*?)[\"']\s*\)", src, re.S)
    return m.group(1) if m else None


def extract_inline_pattern(path: Path, anchor: str) -> str | None:
    """取 anchor 那一行里第一个 `re.search(r"...")` 的模式串（改指尺用的是行内字面量）。"""
    src = path.read_text(encoding="utf-8", errors="replace")
    i = src.find(anchor)
    if i < 0:
        return None
    m = re.search(r"re\.search\(\s*r?[\"'](.*?)[\"']", src[i:], re.S)
    return m.group(1) if m else None


def extract_ts_pattern(path: Path, name: str) -> str | None:
    """取 `const NAME = ... replace(/PATTERN/flags, ...)` 里那个正则字面量。"""
    src = path.read_text(encoding="utf-8", errors="replace")
    i = src.find(name)
    if i < 0:
        return None
    line = src[i:src.index("\n", i)] if "\n" in src[i:] else src[i:]
    m = re.search(r"replace\(/(.+?)/[a-z]*,", line)
    return m.group(1) if m else None


def product_parsers() -> tuple[bool, list[str]]:
    targets = [
        ("mentor._CITE_TRACE（no_citation 认角标尺）",
         lambda: extract_py_pattern(YANBAN / "companion" / "conversation" / "mentor.py", "_CITE_TRACE")),
        ("artifact._CITE（产物数角标 + 出链）",
         lambda: extract_py_pattern(YANBAN / "companion" / "artifact.py", "_CITE")),
        ("evidence.renumber_citations（改指尺的行内判据）",
         lambda: extract_inline_pattern(YANBAN / "companion" / "literature" / "evidence.py",
                                        "def fix(raw: str)")),
        ("webui linkifyCitations（气泡可点锚点）",
         lambda: extract_ts_pattern(YANBAN / "webui" / "src" / "pages" / "Companion.tsx",
                                    "const linkifyCitations")),
    ]
    notes, ok = [], True
    for name, get in targets:
        pat = get()
        if not pat:
            notes.append(f"{name} 🔴 取不到 pattern（那一处变了形）⇒ 未决措辞作废")
            ok = False
            continue
        s, m = recognises(pat)
        notes.append(f"{name}｜pattern={pat!r}｜认单号={s}｜认合并={m}")
    return ok, notes


def fixtures() -> tuple[bool, list[str]]:
    t2 = "包含27,875个节点和1,679个类别，测试集由143个节点组成。"
    f1 = marks_wide(MERGED) == [1, 2, 3] and marks_narrow(MERGED) == []
    f2 = marks_wide(t2) == [] and marks_narrow(t2) == []
    f3 = (dangling(marks_wide("见 [2, 5]。"), 3) == [5]
          and dangling(marks_narrow("见 [2, 5]。"), 3) == [])
    t4 = "见[2]与【5】，另见#paper-9 与 [12]"
    f4 = marks_wide(t4) == marks_narrow(t4) == [2, 5, 9, 12]
    # F5：这台"取 pattern 现编现试"的仪器本身要分得开——已加宽的必须报"认合并"。
    wide_pat = r"\[(\d{1,3}(?:,\s*\d{1,3})*)\]"
    s5, m5 = recognises(wide_pat)
    s6, m6 = recognises(r"\[(\d{1,2})\]")
    f5 = (s5 and m5) and (s6 and not m6)
    notes = [
        f"F1 新旧分得开：新={marks_wide(MERGED)} 旧={marks_narrow(MERGED)} ⇒ {f1}",
        f"F2 千分位不当角标：新={marks_wide(t2)} 旧={marks_narrow(t2)} ⇒ {f2}",
        f"F3 宽尺有牙（papers=3）：新越界={dangling(marks_wide('见 [2, 5]。'), 3)}"
        f" 旧越界={dangling(marks_narrow('见 [2, 5]。'), 3)} ⇒ {f3}",
        f"F4 等价对照：新={marks_wide(t4)} 旧={marks_narrow(t4)} ⇒ {f4}",
        f"F5 取 pattern 仪器分得开：加宽版 认单号={s5} 认合并={m5}；单号版 认单号={s6} 认合并={m6} ⇒ {f5}",
    ]
    return f1 and f2 and f3 and f4 and f5, notes


def main() -> int:
    files = sorted(RAW_DIR.glob("r242_s*.json"),
                   key=lambda x: int(re.search(r"_s(\d+)\.json", x.name).group(1)))
    if len(files) != NB:
        print(f"🔴 原始应答 {len(files)} 份（预登记 n={NB}）⇒ RC=2（批量没跑满，本探针不判）")
        return 2
    ok, notes = fixtures()
    for n in notes:
        sh("  " + n)
    sh("=== 轮 242 换版角标尺回放 n=8（零模型调用；P2a 语义不动，只补『什么算一颗角标』）===")
    if not ok:
        sh("判读：尺子自证不过 ⇒ RC=2，两把尺的计数作废")
        return 2
    pok, pnotes = product_parsers()
    for n in pnotes:
        sh("  " + n)
    if not pok:
        sh("判读：产品解析器 pattern 取不全 ⇒ RC=2（未决那条主张没有证据）")
        return 2

    blind, hits, limit_hit = 0, [], 0
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        reply, ps = d.get("reply") or "", d.get("papers") or []
        pid = (d.get("project_id") or "")[:12]
        if len(ps) == 8:
            limit_hit += 1
        mo, mw = marks_narrow(reply), marks_wide(reply)
        do, dw = dangling(mo, len(ps)), dangling(mw, len(ps))
        is_blind = (not mo) and bool(mw)
        blind += int(is_blind)
        sh(f"〔{f.stem}〕pid={pid} papers={len(ps)}｜旧尺={mo or '无'} 新尺={mw or '无'}"
           f"{' ←旧尺盲区' if is_blind else ''}｜旧越界={do or '无'} 新越界={dw or '无'}")
        if dw:
            hits.append(f"{f.stem} pid={pid} 新越界={dw}")
    sh(f"J2 旧尺读成 0 颗而新尺读到 ≥1 颗：{blind}/{NB}")
    sh(f"J3 宽尺下 P2a 越界：{len(hits)}/{NB}" + ("｜" + "；".join(hits) if hits else ""))
    sh(f"J4 撞检索上限（papers==8）：{limit_hit}/{NB}（只报不判：命中数触顶 ⇒ "
       f"任何『零命中/命中数』类读数不可信）")
    if hits:
        sh("判读：尺子自证 5/5 过，但宽尺抓到悬空角标 ⇒ RC=3（逐例见上）")
        return 3
    sh(f"判读：尺子自证 5/5 过、宽尺下 P2a 越界 0 例 ⇒ RC=0；"
       f"旧尺盲区 {blind}/{NB}（那一格读数是尺子的形状，不是产品的形状）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

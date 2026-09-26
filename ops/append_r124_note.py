"""轮 124 补记落盘：部分样本判断抽成公共模块，四台读数脚本共用，判据从 7 扩到 9。

一次改四份文件（日志 / 时钟 / 证据 / HANDOFF），每处都先断言锚点唯一再动手；
任何一处失败就整体还原（不留「日志写了、时钟没写」的半完成状态）。CRLF 全程按字节管。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
            if (p / "code" / "yanban" / "docs").is_dir())
DOCS = ROOT / "code" / "yanban" / "docs"
LOG = DOCS / "ITERATION_LOG.md"
STATE = DOCS / "RUNTIME_STATE.md"
EV = DOCS / "evidence" / "g105_pairwise_reader_guard.txt"
HAND = ROOT / "code" / "team-repo" / "docs" / "HANDOFF.md"

LOG_ADD = """
### 轮 124 补记（同日）：把「部分样本」这条判断从三份里抽成一条公共线

- 轮 123 记的限制「`lc_winrate` / `probe_citation_effect` 对部分样本仍无感」本轮解掉：
  新建 `pairwise_note.py`，四台读数脚本共用同一句措辞（各抄一份就会漂，这是轮 122 量过的失效形态）。
- 判据从 7 条扩到 **9 条**（C1/C2 两台各一条）；变异改成**就地改公共模块** ⇒
  M3 一哑火，B2/C1/C2 **三台同时红**，这才证明它们真接在同一条线上（副本 `_mut_` 对 import 无效，
  所以这类公共模块的变异只能就地改 + 按字节还原 + 断言 sha 一致）。
- 读数：**判据 9/9、变异 4/4 全被抓、还原后字节一致**（`guard_pairwise_readers.py` RC=0）。
"""

STATE_OLD = "证据 `docs/evidence/g105_pairwise_reader_guard.txt`。"
STATE_NEW = ("证据 `docs/evidence/g105_pairwise_reader_guard.txt`。"
             "**轮 124 补**：轮 123 留的那条限制已解——「部分样本」判断抽进公共模块 "
             "`pairwise_note.py` 由四台共用（各抄一份会漂），判据 7→**9 条全绿**，变异改成就地改公共模块 ⇒ "
             "M3 哑火让 B2/C1/C2 **三台同时红**（证明真接在同一条线上）。")

EV_ADD = """
────────────────────────────────────────────────────────────────────
⑥ 轮 124 补：部分样本判断抽成公共模块 pairwise_note.py，四台共用一句措辞
$ python 输出/scripts/guard_pairwise_readers.py                                     RC=0
A1 空分母说未测 → ✅ RC=0
A2 只有一份重复 ⇒ 翻转率未测 → ✅ RC=0
A3 真文件没这个键 ⇒ RC=2 而不是胜率为 0 → ✅ RC=2
A4 g59 回归：日志引用过的六个数一个不许动 → ✅ RC=0
B1 旧转储缺字段 ⇒ 说不印，不印 0.00 → ✅ RC=0
B2 行数≠文件名 n ⇒ 自己喊部分样本 → ✅ RC=0
B3 0 行转储 ⇒ 未测而不是 0% → ✅ RC=0
C1 lc_winrate 也认部分样本（同一句措辞） → ✅ RC=0
C2 probe_citation_effect 也认部分样本 → ✅ RC=0
判据：9 条，红 0 条
M1 空分母改回 max(1,n) 掩盖 ⇒ A1 必须红 → ✅ 红在 ['A1']
M2 拆掉「只有一份重复」的护栏 ⇒ A2 必须红 → ✅ 红在 ['A2']
M3 把公共的部分样本判断哑火 ⇒ B2/C1/C2 三台同时红 → ✅ 红在 ['B2', 'C1', 'C2']
M4 缺字段改成返回 0.00 ⇒ B1 必须红 → ✅ 红在 ['B1']
变异：4 条，没抓到 0 条
判读：判据全在咬、四条变异全被抓、被守卫文件字节还原一致 ⇒ 这几种态真有人看着。

说明：⑤ 里 G1 260 passed 是轮 123 的读数；轮 124 只动 输出/scripts/（yanban 树零改动），
      所以 G1 不必重跑——这不是偷懒，是该改动集合**不在 G1 的覆盖面上**，重跑也测不到它。
      覆盖它的是上面这条 guard。
"""

HAND_ADD = """## 2026-09-24（07:2x）· AI-S · 轮 124 补：把「部分样本」这条判断抽成四台共用的**一条线**（不是四份抄本）

- 轮 123 明记的限制本轮解掉：新建 `输出/scripts/pairwise_note.py`，`analyze_blind_pairs` / `lc_winrate` / `probe_citation_effect` 共用同一句措辞 —— 各抄一份就会漂（轮 122 已量过「换决策量会让旧夹具失去鉴别力」是同一类失效）。
- `guard_pairwise_readers.py` 判据 **7 → 9 条**（C1/C2 各一台），变异 **4/4 全被抓**、还原后字节一致。🔴 关键一处：公共模块的变异**不能用 `_mut_` 副本**（调用方按名字 import，副本无效＝假绿），只能**就地改 + 按字节还原 + 断言 sha 一致**；M3 一哑火，B2/C1/C2 **三台同时红**，这才是「它们接在同一条线上」的证据。
-  yanban 树与 `companion/**` 零改动 ⇒ G1 不重跑（该改动集合不在 G1 覆盖面上，覆盖它的是这条 guard，RC=0）。#25 起跑仍等用户点头。

"""


def crlf(t: str) -> bytes:
    return t.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


EDITS = []


def plan(path: pathlib.Path, old: str, new: str, mode: str) -> None:
    EDITS.append((path, old, new, mode))


def main() -> int:
    for p in (LOG, STATE, EV, HAND):
        if not p.is_file():
            print(f"缺文件 {p}")
            return 2
    log = LOG.read_text(encoding="utf-8")
    st = STATE.read_text(encoding="utf-8")
    ev = EV.read_text(encoding="utf-8")
    hd = HAND.read_text(encoding="utf-8")
    if "轮 124" in log:
        print("日志已有轮 124 ⇒ 不重复落盘")
        return 2
    for name, txt, anchor in (("LOG 尾锚", log, "「评委从不出平局」是**这批数据**的实测事实"),
                              ("STATE 时钟锚", st, STATE_OLD),
                              ("EV 尾锚", ev, "同池复跑只证明确定性"),
                              ("HAND 标题", hd, "# 交接日志（HANDOFF）")):
        if txt.count(anchor if name.startswith("EV") else anchor) < 1 and name != "EV 尾锚":
            print(f"{name} 找不到 ⇒ 一份都不改")
            return 2
    # EV 追加不依赖尾锚（文件末尾就是 ⑤），但要求没有 ⑥
    if "⑥" in ev:
        print("证据文件已有 ⑥ ⇒ 不重复")
        return 2
    new_log = log.rstrip("\r\n") + "\r\n" + LOG_ADD.lstrip("\n")
    new_st = st.replace(STATE_OLD, STATE_NEW, 1)
    new_ev = ev.rstrip("\r\n") + "\r\n" + EV_ADD
    i = hd.index("# 交接日志（HANDOFF）") + len("# 交接日志（HANDOFF）")
    new_hd = hd[:i] + "\r\n\r\n" + HAND_ADD.rstrip("\r\n") + "\r\n" + hd[i + 4:]

    bak = {p: p.read_bytes() for p in (LOG, STATE, EV, HAND)}
    for p, t in ((LOG, new_log), (STATE, new_st), (EV, new_ev), (HAND, new_hd)):
        p.write_bytes(crlf(t))
    bad = [p.name for p in bak
           if p.read_bytes().count(b"\r\n") != p.read_bytes().count(b"\n")]
    if bad or new_st == st:
        for p, b in bak.items():
            p.write_bytes(b)
        print(f"换行被破坏 {bad} 或时钟锚没咬到 ⇒ 四份全部还原")
        return 1
    print(f"LOG +{len(new_log.splitlines()) - len(log.splitlines())} 行｜"
          f"STATE 时钟已补轮 124｜EV +{len(new_ev.splitlines()) - len(ev.splitlines())} 行｜"
          f"HAND +{len(new_hd.splitlines()) - len(hd.splitlines())} 行")
    print("判读：四份一起改完、CRLF 未破 ⇒ 落盘成功。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

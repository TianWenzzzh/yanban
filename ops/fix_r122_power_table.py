"""更正轮 122 的功效表：它第一次被算成了「每档都要 100% 同向」——那是我自己函数的 bug。

错在哪：`need()` 取了**第一个**让 p<0.05 的少数侧 k，而 k=0（一边倒）永远显著，
所以每次都返回"要 m 对全同向"。正确口径是取**最大的合格 k**，门槛 = m-k。
本脚本用修好的函数重打那 6 行，并在表下面留一句更正（不抹掉曾经写错这件事）。
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prereg_r122_plan_ab_v2 import MS, need, p_at  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOG = ROOT / "code" / "yanban" / "docs" / "ITERATION_LOG.md"
ROW = re.compile(r"^\s+(\d+) 对不等 ⇒ 至少要\s*(\d+) 对同向（(\d+)%）")
NOTE = ("> 🔴 更正（写完整段之后当场发现）：上面这张表第一次生成时**每行都答成 100%**——"
        "`need()` 取的是第一个让 p<0.05 的少数侧 k，而 k=0（一边倒）永远显著。"
        "门槛应是**最大的合格 k**（需要 m-k 对同向）。已按修正后的函数重打这 6 行；"
        "正文里「12 对→10/12」「24 对→17/24」从头就是按修正口径写的，没受影响。")


def main() -> int:
    old = LOG.read_bytes()
    text = old.decode("utf-8")
    lines = text.split("\r\n")
    idx = [i for i, ln in enumerate(lines) if ROW.match(ln)]
    if len(idx) != len(MS) or idx != list(range(idx[0], idx[0] + len(MS))):
        print(f"表行定位异常（找到 {len(idx)} 行、不连续）⇒ 不猜，停手")
        return 2
    wrong = [int(ROW.match(lines[i]).group(3)) for i in idx]
    if not all(w == 100 for w in wrong):
        print(f"这些行不全是 100%（{wrong}）⇒ 说明表已经是对的或另有内容，不重复改")
        return 2
    good = [f"  {m:>2} 对不等 ⇒ 至少要 {need(m):>2} 对同向（{100 * need(m) / m:.0f}%）"
            f"才 p<0.05（该点 p={p_at(m, need(m)):.4f}）" for m in MS]
    for m in MS:
        assert need(m) < m, f"m={m} 门槛还是 {need(m)}/{m}，函数没修好"
    print("修正后的表：\n" + "\n".join(good))
    end = idx[-1] + 1                      # 表后紧跟一行 ```
    if lines[end].strip() != "```":
        print(f"表后不是收尾围栏而是 {lines[end][:30]!r} ⇒ 结构变了，停手")
        return 2
    new_lines = lines[:end + 1] + [""] + NOTE.splitlines() + lines[end + 1:]
    for i, j in enumerate(range(idx[0], idx[0] + len(MS))):
        new_lines[j] = good[i]
    new = "\r\n".join(new_lines).encode("utf-8")
    assert b"\r\r\n" not in new and new.count(b"\n") == new.count(b"\r\n"), "换行被改坏"
    assert new[:400] == old[:400], "文件头被动过"
    LOG.write_bytes(new)
    print(f"已重打 {len(MS)} 行并加更正一句（{len(old)} → {len(new)} 字节）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

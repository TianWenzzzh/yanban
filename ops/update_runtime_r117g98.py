"""轮 117：把 g98 的实测读数写进 RUNTIME_STATE 的 clock 行与 G1 行。

规矩：精准替换（每个 old 必须恰好出现 1 次，否则停）；CR==LF 不破；改完重读一遍确认。
"""
import pathlib
import sys

DOC = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")

NEW_CLOCK = (
    "clock: 轮 1-117 收口（2026-09-24 04:1x，🆕 **g98 的读数回来了，机器判读原话："
    "「Q2/Q3 至少一档停在『未测』或『只作个案』⇒ 本轮判不了留下还是收窄（这不是通过，也不是『没有代价』）」**："
    "实质档（前置 ≥200 字）36 条、`no_citation` 开火 **5/36 = 14%**（5 < 8 ⇒ 只作个案、不判显著）；"
    "过场句档 **0 条** ⇒ 「闸门在过场句误伤」这一风险本轮**无从发作**（是计数上界，不等于不会误伤）；"
    "`口径核对：卡>0、计数尺读到 0 句、闸门却没开火 ⇒ 1/76 条` ⇒ Q3 **不许据「带角标句 0 条」判收窄**；"
    "131 次调用 / 76 条 = **1.72 次每回复**、长度中位 600 字、闸门后仍带违规 6/76，"
    "七道闸门**无一条变差**（最显眼 `no_quantity 20/76=26% → 2/76=3%`）。"
    "🔴 **首判被自家 Q5 拒判（RC=2）**：它把「过场档一条都没有」读成「这一档没比对过」——"
    "空档必须与探针自印的「这一档一条都没有」配对才算「两边都空」。修完判分器 + 两份离线测试"
    "（`test_judge_g98_offline.py` 14/14、`test_parse_tier_offline.py` 5/5）后"
    "**同轮第 2 次重冻 `measure-20260924i`**，理由记在 ITERATION_LOG 轮 117 补记七："
    "首冻那份字节没产出过任何被采信的读数。"
    "旧一轮 01:5x：**轮 117 把 g97 欠的两列补上了"
)
OLD_CLOCK = "clock: 轮 1-117 收口（2026-09-24 01:5x，🆕 **轮 117 把 g97 欠的两列补上了"

PAIRS = [
    (OLD_CLOCK, NEW_CLOCK),
    ("G1 pytest=260 passed / 5 deselected ✅（61.71s，2026-09-24 01:5x 复跑",
     "G1 pytest=260 passed / 5 deselected ✅（61.53s，2026-09-24 04:1x 复跑"),
    ("上一份同口径读数 63.41s，23:2x；", "上一份同口径读数 61.71s，01:5x；"),
]


def main() -> int:
    raw = DOC.read_bytes()
    text = raw.decode("utf-8")
    if NEW_CLOCK in text:
        print("clock 已写过，不重复改")
        return 2
    for old, new in PAIRS:
        n = text.count(old)
        if n != 1:
            print(f"目标串出现 {n} 次（要求恰好 1 次），停：{old[:40]}…")
            return 1
        text = text.replace(old, new, 1)
    DOC.write_bytes(text.encode("utf-8"))
    chk = DOC.read_bytes().decode("utf-8")
    ok = chk.count("\r") == chk.count("\n") and "\r\r\n" not in chk
    print(f"{'OK' if ok else 'FAIL'}｜CR {chk.count(chr(13))} LF {chk.count(chr(10))}｜"
          f"字节 {len(raw)} → {len(chk.encode('utf-8'))}")
    for probe in ("本轮判不了留下还是收窄", "同轮第 2 次重冻", "61.53s，2026-09-24 04:1x",
                  "上一份同口径读数 61.71s"):
        print(f"  {'✓' if probe in chk else '✗ 缺'} {probe}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

"""把 RUNTIME_STATE 里三处**当下已失效**的陈述改成现状（g96 读数还没回来，这里一个字都不写它）。

写这个脚本而不是手敲 Edit：这份文件是 CRLF，且三处都要"恰好命中一次"，
`str.replace` 不带 count 会把同名字符串在所有出现处一起改掉。
"""
import pathlib
import sys

P = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/RUNTIME_STATE.md")

REPL = [
    ("clock: 轮 1-114 收口（2026-09-23 14:1x，",
     "clock: 轮 1-115 收口（2026-09-23 17:0x，🆕 **轮 115 开了一条新闸门 `no_citation`**"
     "（手里有论文卡、整条回复却一处来源都不挂 → 重采样一次）。开闸的依据是机械基线："
     "g92 夹具重放里「有卡却零引用」占有卡回复 2/6 = 33%，且抽出来看的两条都是"
     "「手里 8 篇却让学生自己去读文献」——`SYSTEM` 第 4 条本来就要求写 [n] 角标，三成不听，"
     "所以缺的是 enforcement 不是再多一句提示词。**判据跑前写死**（见 ITERATION_LOG 轮 115 的 M1 与 R1—R4），"
     "g96 的两台读数尚未回来，这份文件不预支结论。\n旧一轮：14:1x，"),

    ("线上 build：**轮 114 已部署**（`sync_cloud.py` RC=0、探活 200、项目数 483→483），\n"
     "`check_cloud_drift.py` 从 `RC=3`（g94d）翻成 **`RC=0`**——容器 Python 与本地工作树逐文件一致，\n"
     "轮 112 那半处 `_limitation_hits` 门槛从这一刻起才真在线上。",
     "线上 build：**轮 115 已部署**（`329ff71`；`sync_cloud.py` RC=0、探活 200、项目数 496→496），\n"
     "`check_cloud_drift.py` 又一次从 `RC=3` 翻成 **`RC=0`**：部署前它只点名 1 个差异文件"
     "（`companion/conversation/mentor.py`，就是这条新闸门），部署后逐文件一致——"
     "**「线上跑的是哪一份」这件事现在是巡检回答的，不是我 remember 的**。"),

    ("G1 pytest=253 passed / 5 deselected ✅（67.60s，2026-09-23 14:1x 复跑，退出码判定；",
     "G1 pytest=258 passed / 5 deselected ✅（63.14s，2026-09-23 16:2x 复跑，退出码判定；"
     "轮 115 +5 条：空卡不开火（负测）、[n]/【n】/《》三种形态都算挂上、与 `no_substance` 不互吞、"
     "两条**方向相反**的 repair 接线（该重采样的真重采样、不该重采样的一次调用都不烧）；"),
]


def main() -> int:
    raw = P.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n") > 0, "这份文件预期是纯 CRLF"
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in REPL:
        assert s.count(old) == 1, f"锚点命中 {s.count(old)} 次（要求恰好 1）：{old[:40]}…"
        s = s.replace(old, new, 1)
    P.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    back = P.read_bytes().decode("utf-8")
    for _, new in REPL:
        assert new.replace("\r\n", "\n")[:60] in back.replace("\r\n", "\n"), "回读没找到写入的内容"
    print("CR=%d LF=%d 字节=%d" % (back.count("\r"), back.count("\n"), len(P.read_bytes())))
    print("253 残留：", back.count("253 passed"), "| 轮 114 已部署 残留：", back.count("轮 114 已部署"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

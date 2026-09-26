"""RUNTIME_STATE：把轮 115 的 g96 读数写进去，并撤掉那句已经过时的"读数尚未回来"。"""
import pathlib
import sys

P = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/RUNTIME_STATE.md")

REPL = [
    ("g96 的两台读数尚未回来，这份文件不预支结论。\n旧一轮：14:1x，",
     "g96 两台读数回来了：**M1 有卡回复零引用 33%（2/6）→ 7%（2/30）**（线 ≤10%，分母 30≥6）；"
     "反弹护栏 R1 `too_long` 0/48、R2 有卡回复中位 +6.0%、R3 `fake_title` 15%→0% 与 `no_substance` 0%→0%、"
     "R4 平均 **2.00** 次调用（g90b 是 2.10）⇒ 按预登记**闸门留下**。\n"
     "🔴 但**护栏测了个空**：`no_citation` 在 g96b 那 48 条里 **0 次开火**（那台探针的情景多数当轮没有卡，"
     "arXiv 406 / S2 429 全程熔断，供给只剩 OpenAlex）——所以 R1/R3/R4 是在闸门没出手的池子上量的，"
     "**它的线上代价仍未测过**；能证明它开火的只有 5 条单元测试。\n"
     "🔴 而且**这个降幅判不出显著**：2/6 vs 2/30 Fisher 双侧 p=0.121。达标是按预登记的率判的；"
     "教训是「**拿 n=6 的基线定一条 ≤10% 的率判据，这种判据永远证伪不了**」→ 新规矩：率判据两侧都要预登记最小分母。\n"
     "🆕 同批量到引用句接地率 12/12=100% → **48/62=77%**（p=0.107 同样判不出，且两轮各自重新检索）："
     "**只是这一维第一次有大 n 地板读数，不能记成闸门的功或过**。\n"
     "旧一轮：14:1x，"),

    ("G1 pytest=258 passed / 5 deselected ✅（63.14s，2026-09-23 16:2x 复跑，退出码判定；",
     "G1 pytest=259 passed / 5 deselected ✅（65.06s，2026-09-23 19:2x 复跑，退出码判定；"
     "第 15 号欠账已收：新增一条钉住「`too_long` 两轮用完仍超长 ⇒ 照发、不截断」；"),

    ("线上 build：**轮 115 已部署**（`329ff71`；`sync_cloud.py` RC=0、探活 200、项目数 496→496），",
     "线上 build：**轮 115 已部署**（`329ff71`；`sync_cloud.py` RC=0、探活 200、项目数 496→496；"
     "此后本地又落了两个提交：证据 `f5fe118`、测试 `54a87dc`——**测试与证据不需要同步上线**，"
     "但 `companion/**` 一旦再动就要重新走一遍部署＋drift），"),
]


def main() -> int:
    raw = P.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n") > 0, "这份文件预期是纯 CRLF"
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in REPL:
        assert s.count(old) == 1, f"锚点命中 {s.count(old)} 次（要求恰好 1）：{old[:36]}…"
        s = s.replace(old, new, 1)
    P.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    back = P.read_bytes()
    assert back.count(b"\r") == back.count(b"\n")
    t = back.decode("utf-8")
    for probe in ("7%（2/30）", "259 passed", "0 次开火", "读数尚未回来"):
        print(f"  {probe!r} 出现 {t.count(probe)} 次")
    print("CR=LF=", back.count(b"\r"), "| 258 残留：", t.count("258 passed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

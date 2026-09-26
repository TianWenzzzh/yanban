"""轮 117：更新 docs/RUNTIME_STATE.md 的时钟行与 G1 行（锚点必须各命中一次）。

🔴 这个文件是 CRLF：必须 read_bytes / write_bytes，`read_text()` 会把 CRLF 折成 LF，
   那样锚点里的 \\r\\n 永远命中不了（轮 117 的同类脚本第一次就栽在这儿）。
"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")

OLD_CLOCK = "clock: 轮 1-116 收口（2026-09-24 00:4x，"
NEW_CLOCK = (
    "clock: 轮 1-117 收口（2026-09-24 01:5x，"
    "🆕 **轮 117 把 g97 欠的两列补上了，顺带撞见「自检自己也会假绿」**："
    "`measure-20260923h` 的逐样本行现在带「（前置 N）」与「｜接地 g/c」，代价汇总拆成"
    "**实质回复（前置 ≥200 字）／过场句（<200 字）**两档（g98 靶子池 31 条里 11 条是过场句，"
    "混在一档会把两种相反的东西加总），`--cases` 能吃 #19 那份线上池子，"
    "**文件找不到就 RC=2、绝不静默退回内置 5 情景**。`main()` 在 `LLM_MOCK=1` 下直接退出 ⇒ "
    "那段汇总打印平时一次都不执行，所以补了 `--selfcheck`（八项手算样例，8/8 过）。"
    "🔴 **第一版自检是假绿的**：把两档切分线 200 改成 0，前四项样例照样全绿——样例全在 ≥200 字那一侧。"
    "现在「改坏必须红」固化成 `mutate_tier_selfcheck.py`（M1—M6，逐条断言红在该抓的那一项，6/6 抓到）；"
    "还原器 `parse_gate_yield_lines.py` 换命名字段并与探针自印的「代价·」汇总**对账**"
    "（对不上 ⇒ 非 0 退出、整份作废；离线测试 `test_parse_tier_offline.py` 4/4，含旧格式只降级不崩）。"
    "g98 的判据 Q0—Q6 **已跑前写死**在 ITERATION_LOG 轮 117，两侧分母都给了最小值（<8 记「未测」）。"
    "旧一轮：00:4x，")

OLD_G1 = "G1 pytest=260 passed / 5 deselected ✅（63.41s，2026-09-23 23:2x 复跑，退出码判定；"
NEW_G1 = ("G1 pytest=260 passed / 5 deselected ✅（61.71s，2026-09-24 01:5x 复跑，退出码判定。"
          "轮 117 只动 `输出/scripts` 的测量仪器，仓内测试数**不变**——"
          "但 `test_every_snapshot_on_disk_is_pinned` 这轮真的挡了一次事：h 目录已落盘、"
          "PINNED 还没登记的那几分钟里全量跑当场 1 failed，登记后才 3 passed，"
          "所以「冻结了但没钉」这条老路现在有机器看着了。上一份同口径读数 63.41s，23:2x；")

REPL = [(OLD_CLOCK, NEW_CLOCK), (OLD_G1, NEW_G1)]


def main() -> int:
    s = PATH.read_bytes().decode("utf-8")
    for old, new in REPL:
        n = s.count(old)
        assert n == 1, f"锚点命中 {n} 次，不动文件：{old[:40]}…"
        s = s.replace(old, new)
    assert s.count("\r") == s.count("\n") and "\r\r\n" not in s, "换行被写坏了"
    PATH.write_bytes(s.encode("utf-8"))
    print(f"RUNTIME_STATE 已更新：轮 117 时钟条目 + G1 复跑行；CR {s.count(chr(13))} == LF {s.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

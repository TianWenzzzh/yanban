"""轮 117 交接节插到 team-repo/docs/HANDOFF.md 顶部（标题之后），旧节原样保留。

插入而不是改写：HANDOFF 是流水账，历史节里的读数是当时那台仪器印的，动不得。
锚点必须命中恰好一次，写完复跑断言"上一轮的标题仍在"。
"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\team-repo\docs\HANDOFF.md")
HEAD = "# 交接日志（HANDOFF）\n"
KEEP = "## 2026-09-24（00:4x）· AI-S · 轮 116"

SECTION = """## 2026-09-24（01:5x）· AI-S · 轮 117：**自检自己也会假绿**——所以「改坏必须红」也成了一条命令

**这轮仍然没动产品代码**（`companion/**` 一字未改，线上仍 `329ff71`），G1 复跑 **260 passed / 5 deselected / RC=0**（61.71s）。
做的是把轮 116 欠的那笔账还上：g97 的 N2/N3 判据之所以是空的，因为仪器既不印前置长度也不跑接地判定。

**这一代（yanban `tools/snapshots/measure-20260923h`）**：① 逐样本行加「（前置 N）」与「｜接地 g/c」；
② 代价汇总拆两档 —— **实质回复（前置 ≥200 字）** 与 **过场句（<200 字）**；
③ `--cases <池子.json>` 能吃轮 116 从线上库捞的靶子池（31 行 → 去重 19 个提问），
**文件找不到就 RC=2，绝不静默退回内置情景**（那会印出一份"看着像池子读数其实不是"的数）。

🔴 **本轮真正的教训**：`main()` 在 `LLM_MOCK=1` 下直接退出 ⇒ 那段汇总打印**平时一次都不会被执行**，
所以补了 `--selfcheck`（八项手算样例）。但**第一版自检是假绿的** —— 把两档切分线 200 改成 0，
四条样例照样全绿，因为样例全在 ≥200 字那一侧。现在"改坏必须红"固化成一条命令：
`输出/scripts/mutate_tier_selfcheck.py`（M1—M6，逐条断言**红在该抓的那一项**，6/6 抓到、RC=0）。
还原器 `parse_gate_yield_lines.py` 也换命名字段，并把两档还原值与探针自印的「代价·」汇总**对账**，
对不上 ⇒ 非 0 退出、整份作废（离线测试 `test_parse_tier_offline.py` 4/4，含"汇总少算一条必须作废"）。

**g98 的判据 Q0—Q6 已在跑前写死**（yanban `docs/ITERATION_LOG.md` 轮 117），要点：
两侧分母都预登记（<8 记「未测」）、过场句档是**误伤候选**（那一档本来无话可引），
实质档的线仍是"开火后长度下降不超 15%"。

**接手的人要知道的三件事**：
1. 起 g98 之前**必须先跑三条离线命令**（全绿才许烧模型）：`probe_gate_yield_v2.py --selfcheck`、
   `mutate_tier_selfcheck.py`、`test_parse_tier_offline.py`；再加一次只读体检 `check_cloud_drift.py` 必须 0。
2. 靶子池是从线上会话库 harvest 的，**里面混着追问短句**（"不太会调参"5 字）：
   当作首轮提问喂进去会走 CLARIFY，那正是"过场句档"该抓的东西，**不是脏数据**，别急着清洗。
3. `输出/scripts/` 整个目录**不在任何 git 仓里**（迁移包的根目录不是工作树）；
   仪器能跨机活下来的唯一办法是快照进仓（`tools/snapshots/measure-*`，由 `tests2/test_measure_snapshot.py` 钉 sha256）。
   两台离线守卫**故意不复制进快照目录**（进去之后它会去找错那份探针），只在 README 里记 sha。

**下一步**：g98 出数后判"闸门留下 / 收窄到 ≥200 字 / 回退"；P2 净贡献的 A/B（任务 #14）仍等部署窗口。
"""


def main() -> int:
    s = PATH.read_bytes().decode("utf-8")
    crlf = "\r\n" in s
    head = HEAD.replace("\n", "\r\n") if crlf else HEAD
    keep = KEEP.replace("\n", "\r\n") if crlf else KEEP
    assert s.count(head) == 1, f"标题命中 {s.count(head)} 次，不动"
    assert s.count(keep) == 1, "轮 116 那节不在，先确认文件没被人重排"
    if "轮 117：" in s:
        print("轮 117 交接节已在，不重复插")
        return 0
    body = head + SECTION.replace("\n", "\r\n" if crlf else "\n") + s[len(head):]
    assert body.count(keep) == 1 and body.startswith(head), "插入把结构弄坏了"
    assert (body.count("\r") == body.count("\n")) if crlf else body.count("\r") == 0
    PATH.write_bytes(body.encode("utf-8"))
    print(f"HANDOFF 顶部已插轮 117 节（{'CRLF' if crlf else 'LF'}），轮 116 节仍在第 2 节")
    return 0


if __name__ == "__main__":
    sys.exit(main())

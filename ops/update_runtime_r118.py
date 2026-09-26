"""轮 118：把 g99 那份 0-对象读数写进 RUNTIME_STATE 的 clock 行与 G1 行（精准替换）。"""
import pathlib
import sys

DOC = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")

OLD_CLOCK = "clock: 轮 1-117 收口（2026-09-24 04:1x，🆕 **g98 的读数回来了"
NEW_CLOCK = (
    "clock: 轮 1-118 收口（2026-09-24 04:3x，🆕 **#23 量完了：两把尺的口径差在线上一分未发作 ⇒ 不改**："
    "新仪器 `probe_trace_vs_count.py`（快照 `measure-20260924j`，零模型调用）扫线上 vault ——"
    "**52 份历史报告 / 258 节 / 带角标句 596**（负控制过线），"
    "`痕有 && 计数 0 ⇒ 0/258 = 0%`、报告级 `0/52` ⇒ `_cite_missing_sections` 那条"
    "「一节只用【1】就被判没挂、白烧一次重写」的路径**没有对象**（机制成立、真实数据未发作，"
    "按轮 113 的规矩不能记成缺陷，也就不能顺手去『修』）。"
    "🔴 这台仪器第一次跑**扫错了库**：按轮 116 的经验猜 `messages.deliver`，"
    "线上 459 条里 **447 条一个 `## ` 都没有** ⇒ 是自家 T3 负控制把整判拒成 RC=2（没印任何率），"
    "才没写出假结论；报告正文其实在 `data/knowledge/{pid}/*.md`（`knowledge.py:29-38`）。"
    "第二次跑之前自检又抓我一处：归因两类（只有【n】／痕迹在 <8 字短句）在 `细节见【1】。` 上**同时成立** "
    "⇒ 换成机械判据（把【n】写成 [n] 再数一遍，数得到=形态差、数不到=分句门槛），"
    "现在 **19/19** 项夹具 + `mutate_trace_selfcheck.py` **7 条变异全被抓**。"
    "边界：这否证的是「过去白烧过」，不是「永远不会出现」 ⇒ 正确用法是当**只读巡检**（部署后跑一次，"
    "gap>0 再谈改判据）。旧一轮 04:1x：**g98 的读数回来了")

PAIRS = [
    (OLD_CLOCK, NEW_CLOCK),
    ("G1 pytest=260 passed / 5 deselected ✅（61.53s，2026-09-24 04:1x 复跑",
     "G1 pytest=260 passed / 5 deselected ✅（61.44s，2026-09-24 04:3x 复跑"),
    ("上一份同口径读数 61.71s，01:5x；",
     "上一份同口径读数 61.53s，04:1x；轮 118 只加量具与快照（`measure-20260924j` 两件 .py 已 pin），"
     "仓内测试数**不变**；"),
]


def main() -> int:
    raw = DOC.read_bytes()
    text = raw.decode("utf-8")
    if "轮 1-118 收口" in text:
        print("clock 已写过，不重复改")
        return 2
    for old, new in PAIRS:
        n = text.count(old)
        if n != 1:
            print(f"目标串出现 {n} 次（要求恰好 1 次），停：{old[:44]}…")
            return 1
        text = text.replace(old, new, 1)
    DOC.write_bytes(text.encode("utf-8"))
    chk = DOC.read_bytes().decode("utf-8")
    ok = chk.count("\r") == chk.count("\n") and "\r\r\n" not in chk
    print(f"{'OK' if ok else 'FAIL'}｜CR {chk.count(chr(13))} LF {chk.count(chr(10))}｜"
          f"字节 {len(raw)} → {len(chk.encode('utf-8'))}")
    for probe in ("轮 1-118 收口", "0/258 = 0%", "measure-20260924j", "61.44s",
                  "旧一轮 04:1x", "447 条一个"):
        print(f"  {'✓' if probe in chk else '✗ 缺'} {probe}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

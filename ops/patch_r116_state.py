"""轮 116：把 RUNTIME_STATE 顶部三处易变数改到现状（逐处断言只命中一次，否则整体不写）。

本文件是 CRLF + 「机器可读优先」：所以每次替换都断言 `count(old) == 1`，
并先把新文本的换行归一到 \\r\\n，避免把 LF 混进 CRLF 文件。
"""
from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")

R116 = ("clock: 轮 1-116 收口（2026-09-23 23:3x，🆕 **轮 116 只动量具、产品代码零改动**："
        "轮 115 那条「护栏测了个空」是本轮唯一的活——`no_citation` 在 g96b 的 48 条里 0 次开火，"
        "而那台探针**印不出论文卡数**，所以 0 分不清「这批本来就没卡」与「闸门坏了」。"
        "新一代 `measure-20260923g/probe_gate_yield_v2.py` 逐样本多印 `｜卡 N｜`、情景加第 5 条"
        "（光伏那条 g96a 量到 10/10 带 8 张卡）、汇总自报带卡分母且 **带卡 <8 时只许印「读不出代价」**。"
        "🆕 同时**事后补钉** `measure-20260923f`：轮 115 真正跑过的那两台仪器从容器 `/tmp` 取回"
        "（工作副本跑完之后又各自改过，复制工作副本等于钉一份从没跑过的代码——同一个形状"
        "轮 114 已在 `measure-20260923d` 记过一次，这次是第二次发生，差别只这回来得及救）。"
        "🆕 新测试 `test_every_snapshot_on_disk_is_pinned` 挡住「冻结脚本建了目录、人忘了登记哈希」："
        "原来两条测试都只遍历 PINNED，那种半完成状态**不会让任何测试变红**。"
        "g97 的判据（N0—N5）**已跑前写死**在 ITERATION_LOG 轮 116，含一条本轮新规矩："
        "**每个率两侧都要写明分母**，n<8 的率只作定性、不写「达标」。"
        "线上 build 未动（`companion/**` 一字未改，`329ff71` 仍是现役）。"
        "旧一轮：17:0x，🆕 **轮 115")

PAIRS = [
    ("clock: 轮 1-115 收口（2026-09-23 17:0x，🆕 **轮 115", R116),
    ("G1 **253 passed / 5 deselected / RC=0**（67.60s，快照测试覆盖 `measure-20260923` 至 `e` 共**五**个日期目录"
     "（这句轮 114 写的是「三个」，当场就少算了两个）；",
     "G1 **253 passed**（这是轮 114 当时的读数，现行 G1 以本文件下方 `G1 pytest=` 那一行为准）"
     " / 5 deselected / RC=0（67.60s，快照测试覆盖 `measure-20260923` 至 `g` 共**七**个日期目录"
     "（这句轮 114 写的是「三个」，轮 115 改「五个」，现在七个——每次改都少算，所以它改成了由"
     "`test_every_snapshot_on_disk_is_pinned` 扫磁盘而不是由人数目录）；"),
    ("G1 pytest=259 passed / 5 deselected ✅（65.06s，2026-09-23 19:2x 复跑，退出码判定；",
     "G1 pytest=260 passed / 5 deselected ✅（63.41s，2026-09-23 23:2x 复跑，退出码判定；"
     "轮 116 +1 条 = `test_every_snapshot_on_disk_is_pinned`（防「建了快照目录却忘登记哈希」）；"
     "它的两条负测当场跑过：造未登记目录 ⇒ 红在 `missing_dirs`、塞未钉 `.py` ⇒ 红在 `untracked`，"
     "清理后 3 passed 复原；"),
]


def main() -> int:
    raw = PATH.read_bytes()
    text = raw.decode("utf-8")
    assert "\r\r\n" not in text, "文件里已有 \\r\\r\\n，先修"
    for old, new in PAIRS:
        n = text.count(old)
        assert n == 1, f"锚点命中 {n} 次（要求恰好 1 次），整体不落盘：{old[:40]}…"
    for old, new in PAIRS:
        text = text.replace(old, new, 1)
    out = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    probe = out.decode("utf-8")
    assert probe.count("\r") == probe.count("\n"), "换行归一失败"
    assert "\r\r\n" not in probe, "出现 \\r\\r\\n"
    PATH.write_bytes(out)
    print(f"三处已改：{len(raw)} → {len(out)} 字节；CR==LF 已断言；每处锚点命中恰 1 次")
    return 0


if __name__ == "__main__":
    sys.exit(main())

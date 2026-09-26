"""轮 116 追加：靶子池找到了（harvest 在线上库跑出 31 条）——证据入库 + 日志 + 状态一行。"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
POOL = ROOT / "输出" / "_scratch" / "cite_pool.json"
EVID = ROOT / "code" / "yanban" / "docs" / "evidence" / "g98_cite_pool.json"
LOG = ROOT / "code" / "yanban" / "docs" / "ITERATION_LOG.md"
STATE = ROOT / "code" / "yanban" / "docs" / "RUNTIME_STATE.md"

LOG_SECTION = """

### 追加（同日 01:0x）：代价的靶子池找到了——顺手还看到这条闸门**会咬错地方**

任务 #19 的 harvest 在**线上库**跑通（只读 `mode=ro`，不写不建项目，探针 RC=0）：
`/app/data/yanban.db` 里 `kind=deliver` 的回复 **412 条**，mock **0 条**（线上没有测试回复），
无卡 12 条 ⇒ 带卡真回复 400 条，其中**正文零引用 31 条 = 7.8%**，落在 **19 种不同的学生提问**上。
靶子池存 `docs/evidence/g98_cite_pool.json`（31 条，含 `user_text` / `paper_count` / 原回复字数）。
这条路是轮 115/116 两次"合成情景量不到代价"之后第一次拿到**真样本**：
g98 的情景表不必再编，直接从这份池子取。

⚠️ 但池子本身先泼了一盆冷水，两件事必须分开：
1. **31 条里有 11 条正文 < 200 字**（最短 57 字），看形状就是"信息够了，我先按…给你第一轮文献"
   这类**过场句**——它没有事实论断，本来就没东西可挂角标。
2. ⇒ 于是这 7.8% 里有多少是"该引未引"、多少是"无话可引"，**现在还不知道**。
   而 `no_citation` 的判据是"有卡就必须有引用痕迹"，**它对过场句同样开火**——
   这是本轮新看到的**过度开火面**（与"测不到代价"是相反方向的毛病：一个是没咬着，一个是咬错了地方）。

下一步（轮 117，顺序已定）：先做 #20（逐样本补"前置长度 + 接地率"两列，并给过场句单独一档），
再用这份池子起 g98。**g98 的判据要按池子的真实构成写**：分母至少拆成
"≥200 字的实质回复"与"<200 字的过场句"两档，各自报开火率与代价——
不然又会写出一条两侧都没有分母的率判据。
"""

STATE_ANCHOR = "线上 build 未动（`companion/**` 一字未改，`329ff71` 仍是现役）。"
STATE_ADD = ("🆕 同日追加：**代价的靶子池找到了**——线上库 412 条 deliver 里"
             "「有卡却零引用」**31 条 = 7.8%（19 种提问）**，池子存 `docs/evidence/g98_cite_pool.json`；"
             "⚠️ 其中 **11 条正文 <200 字**（"
             "「我这就去查」式过场句，本来无话可引）⇒ 这闸门还有**咬错地方**的一面，"
             "g98 的判据要按「≥200 字实质回复」与「过场句」两档分别报。")


def main() -> int:
    raw = POOL.read_bytes()
    data = raw.decode("utf-8")
    assert data.lstrip().startswith("[") and data.rstrip().endswith("]"), "拿到的不是完整 JSON 数组"
    EVID.write_bytes(data.replace("\r\n", "\n").encode("utf-8"))
    print(f"靶子池入库：{EVID.name}（{len(raw)} 字节，LF）")

    ob = LOG.read_bytes()
    old = ob.decode("utf-8")
    assert "\r\r\n" not in old and old.count("\r") == old.count("\n")
    body = old.rstrip("\r\n") + "\r\n" + LOG_SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")) and "\r\r\n" not in body
    assert body.count("\r") == body.count("\n")
    LOG.write_bytes(body.encode("utf-8"))
    print(f"日志纯 append：行数 {old.count(chr(10))} → {body.count(chr(10))}")

    sb = STATE.read_bytes()
    s = sb.decode("utf-8")
    assert s.count(STATE_ANCHOR) == 1, f"状态锚点命中 {s.count(STATE_ANCHOR)} 次"
    s = s.replace(STATE_ANCHOR, STATE_ANCHOR + STATE_ADD, 1)
    out = s.replace("\r\n", "\n").replace("\n", "\r\n")
    assert out.count("\r") == out.count("\n") and "\r\r\n" not in out
    STATE.write_bytes(out.encode("utf-8"))
    print("RUNTIME_STATE 加了一行靶子池事实（锚点命中恰 1 次）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

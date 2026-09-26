"""轮 116 交接节：插到 team-repo/docs/HANDOFF.md 最新一节之前（该文件是 CRLF， newest-first）。"""
from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\team-repo\docs\HANDOFF.md")

SECTION = """## 2026-09-24（00:4x）· AI-S · 轮 116：**分母补上了，闸门第一次在带卡池上开火**——但我的两条判据写空了

**这轮没有动产品代码**（`companion/**` 一字未改，线上仍 `329ff71`）。做的是量具：
轮 115 的结论「护栏测了个空」——`no_citation` 在 48 条里 0 次开火，而那台探针印不出论文卡数，
所以"0"分不清「这批本来没卡」与「闸门坏了」。补上分母之后才有本轮这份读数。

**g97 实测**（判据跑前写死在 yanban `docs/ITERATION_LOG.md` 轮 116，一字未改）：
带论文卡的回复 **20/50**（≥8 ⇒ 代价第一次可读）；`no_citation` 在带卡池上**开火 2/20 = 10%**
（占全量 2/50 = 4%），两条闸门后都归零 ⇒ **没有反例**——但 n=2 不叫「有效」，按新规矩分开写；
平均 **2.00 次调用/回复**（线 ≤2.3）；`too_long` 0/50、`fake_title` 6%→0%、`false_memory` 10%→0%。
⇒ 预登记的"任一超标即回退"没有一条触发，**闸门留下**。

🔴 **我写的 N2（带卡样本长度代价）与 N3（接地率 ≥72%）判据是空的**：这台仪器逐样本只印**闸门后**的
最终长度、也不跑 `grounding_report`，那两个数**算不出来** ⇒ 记「未测」，既不当安全证据也不当有害证据。
教训在轮 115 那条之上再进一格：**预登记的每条判据必须绑定同一台仪器真会打印的字段**；
g98 之前给逐样本行补两列（开火样本的前置长度 / 接地率）。

**接手的人要知道的三件事**：
1. **仪器字节的来历已经可核**：`measure-20260923g`（跑 g97 的那两份）与容器内
   `sha256sum /tmp/probe_gate_yield_v2.py` 当场比过全等；轮 115 那两台真正跑过的仪器**事后**从容器
   `/tmp` 取回补钉成 `measure-20260923f`（工作副本跑完之后又改过，复制工作副本＝钉一份没跑过的代码，
   同一个形状这是**第二次**发生）。新测试 `test_every_snapshot_on_disk_is_pinned` 挡住
   「建了快照目录却忘登记哈希」——原两条测试只遍历 `PINNED`，那种半完成以前**整套照绿**。
2. **漂移巡检的范围变了，读数口径要跟着改**：`check_cloud_drift.py` 的比对集合现在**派生自
   `sync_cloud.py` 的 `tf.add` 清单**，本地从 41 → **42 个 .py**（多的是 `sources.py`——它一直上线，
   却从没被比过，会被"只在容器＝镜像脚手架"那行顺手放过）。前端也进来了：本地 68 份产物逐份核 sha。
   ⚠️ 别拿"文件数相等"判前端——`docker cp .../dist/.` 是**合并**，线上 dist 有 1704 份（历次构建的
   旧哈希件不会删），判据只能是「本地 ⊆ 线上且同内容」。
3. **代价这笔账还没还完**：合成情景里带卡回复的零引用率太低（10% 开火、绝对数 2 条），
   量不出"开火时会不会把话砍短/挂错角标"。任务 #19：从线上对话库 `kind=deliver` 行的
   `paper_count` 捞真实靶子池（🔴 必须剔 `[MOCK-LLM]` 前缀——meta 里 `llm=True` 不能当 mock 判据，
   本地 6 条 deliver 有 5 条是 mock，不剔会读出「100% 违规」的假读数；`输出/scripts/probe_cite_pool_harvest.py`
   已写好，靶子 <8 自己印 RC=2「测不了」）。

**G1 = 260 passed / 5 deselected / RC=0**；yanban HEAD 见仓内 `docs/RUNTIME_STATE.md`；
线上 `check_cloud_drift` **RC=0**（42 个 .py + 前端逐份）；探针本轮在生产库新建 50 个项目，
按既有决定不清理、只登记为已知污染。

"""


def main() -> int:
    raw = PATH.read_bytes()
    assert b"\r\n" in raw, "本文件应是 CRLF，别按 LF 插"
    text = raw.decode("utf-8")
    head, sep, rest = text.partition("\r\n")
    assert sep and head.startswith("# 交接日志"), f"顶部结构不认识：{head[:30]!r}"
    body = rest.lstrip("\r\n")
    marker = "## 2026-09-23（20:2x）· AI-S · 轮 115"
    assert body.startswith(marker[:24]), f"最新一节不是预期的轮 115，而是 {body[:40]!r}"
    new = head + sep + "\r\n" + SECTION.replace("\n", "\r\n") + body
    assert new.endswith(body) and body in new, "插完把旧内容弄丢了，停"
    PATH.write_bytes(new.encode("utf-8"))
    print(f"交接节已插到最前：{len(raw)} → {len(new.encode('utf-8'))} 字节；"
          f"轮 115 那节以下原文逐字保留")
    return 0


if __name__ == "__main__":
    sys.exit(main())

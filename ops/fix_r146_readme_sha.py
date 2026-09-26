"""补两处轮 146 落盘的缺口：① 25i 的 README sha 表；② 把「这次缺口是 G1 抓的」记进迭代日志。

为什么会缺：另外两台走 `freeze_instruments.py`（自带 sha 表），这台是我在 `land_r146_docs.py`
里手写 README 的——`test_snapshot_dir_also_carries_a_readme_naming_the_hashes` 当场红了（1 failed）。
sha 由磁盘上的冻结字节现算，不手抄；日志有幂等守卫（已有那句话就跳过）。
"""
from __future__ import annotations

import hashlib
import pathlib

SNAP = pathlib.Path("E:/AIC智能体迁移包/code/yanban/tools/snapshots/measure-20260925i")
NAME = "explain_topic_reject_local.py"
LOG = pathlib.Path("E:/AIC智能体迁移包/code/yanban/docs/ITERATION_LOG.md")
NOTE = ("🔴 落档工装自己也红过一次：`measure-20260925i` 的 README 是我手写的那份，漏了 sha 表，"
        "G1 当场 1 failed（`test_snapshot_dir_also_carries_a_readme_naming_the_hashes` 正是为"
        "「PINNED 与 README 两处分开」设的）。另两台走 `freeze_instruments.py` 自带这张表——"
        "**手写落盘的地方就是没有工具保护的地方**。\n")

readme = SNAP / "README.md"
digest = hashlib.sha256((SNAP / NAME).read_bytes()).hexdigest()
text = readme.read_text(encoding="utf-8")
if digest in text:
    print("README 已有 sha，跳过")
else:
    readme.write_bytes(readme.read_bytes() + f"\n| 文件 | sha256 |\n| --- | --- |\n| `{NAME}` | `{digest}` |\n".encode("utf-8"))
    print(f"README 已补 sha 表｜{digest[:16]}…｜与文件一致={hashlib.sha256((SNAP / NAME).read_bytes()).hexdigest() == digest}")

raw = LOG.read_bytes()
if NOTE.encode("utf-8") in raw or NOTE.replace("\n", "\r\n").encode("utf-8") in raw:
    print("日志已记，跳过")
else:
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    LOG.write_bytes(raw.rstrip(b"\r\n") + nl * 2 + NOTE.replace("\n", nl.decode()).encode("utf-8"))
    print("迭代日志已补这条工装自红记录")

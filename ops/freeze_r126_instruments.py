"""轮 126 冻结：把产出 g109 读数的两台仪器按字节冻进仓并打印 sha。

同一条规矩（轮 114 起立的）：产出读数的仪器必须按日期冻结，否则 `g109…` 里
「12/12 走到计数分支」这类读数将来无法复现，也无法判断是哪一份代码产出的。
冻的是**跑过 g109 的那份工作副本字节**（此后要改就新建下一日期目录）。
"""
from __future__ import annotations

import hashlib
import pathlib
import shutil
import sys

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
            if (p / "code" / "yanban" / "tools").is_dir())
SRC = ROOT / "输出" / "scripts"
DST = ROOT / "code" / "yanban" / "tools" / "snapshots" / "measure-20260924m"

FILES = ["probe_artifact_online.py", "render_artifact_demo.py"]

README = """# measure-20260924m —— 轮 126：产物端点的线上验收仪器

产出证据：`docs/evidence/g109_artifact_checkability_online.txt`
（12/12 样本走到「可核对性」计数分支、C3 无死锚点、C4 无脚本、C5 上限截断、C7 未测不印百分比）。

- `probe_artifact_online.py`：C6 是**正对照**——只出「未测」的池子不许算这一维过了；
  零开火 ⇒ RC=4 而不是报喜（轮 115 的老账，这台仪器第一次跑就靠它挡下一次恒真判读）。
- `render_artifact_demo.py`：本地侧那台"不出图就退出 2"的渲染器。它本轮给出的是一条**负结果**：
  本地 259 个 vault 目录里 report 笔记 0 篇、带角标 0 篇 ⇒ 「可核对性」在本地没有对象，
  图与读数只能来自线上。冻它是为了下次有人以为"本地能复现"时能重跑同一判据。
"""


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    if DST.exists():
        print(f"{DST.name} 已存在 ⇒ 冻结是一次性的，不改已冻的字节；要改请新建下一日期目录")
        return 2
    DST.mkdir(parents=True)
    rows = []
    for name in FILES:
        src, dst = SRC / name, DST / name
        shutil.copy2(src, dst)
        if src.read_bytes() != dst.read_bytes():
            print(f"{name} 拷贝后字节不一致 ⇒ 作废")
            return 2
        rows.append((name, sha(dst)))
    body = README + "\n| 文件 | sha256 |\n| --- | --- |\n"
    body += "".join(f"| `{n}` | `{h}` |\n" for n, h in rows)
    (DST / "README.md").write_bytes(body.encode("utf-8"))
    for n, h in rows:
        print(f"{n}  {h}")
    print(f"已冻结 {len(rows)} 个文件 → {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

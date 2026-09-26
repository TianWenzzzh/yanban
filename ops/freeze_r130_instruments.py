"""轮 130 落盘：证据入仓 + 把产出读数的仪器冻结成新快照（并断言冻的字节 == 跑过的那份）。

为什么冻的是工作副本而不是"重新写一份"：这台仪器跑完之后我没有再改它，
所以工作副本就是产出 g113 读数的字节；脚本用 sha 双向核对，避免"钉了一份从没跑过的代码"。
"""
from __future__ import annotations

import hashlib
import pathlib
import shutil

ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
OUT = pathlib.Path("E:/AIC智能体迁移包/输出")
EVID = ROOT / "docs" / "evidence"
SNAP = ROOT / "tools" / "snapshots" / "measure-20260924n"
WORKING = OUT / "scripts" / "probe_artifact_online.py"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    raw = pathlib.Path("C:/Users/Public/g113_online.txt").read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    (EVID / "g113_trail_online.txt").write_bytes(raw)

    for name in ("g113_trail.html", "g113_trail.png", "g113_trail_open.png", "g113_trail_collapsed.png"):
        src = OUT / name
        if not src.is_file():
            print(f"缺文件 {src} ⇒ 中止（不写半份证据）")
            return 2
        shutil.copyfile(src, EVID / name)

    probe_bytes = WORKING.read_bytes()
    SNAP.mkdir(parents=True, exist_ok=True)
    (SNAP / WORKING.name).write_bytes(probe_bytes)
    assert sha((SNAP / WORKING.name).read_bytes()) == sha(probe_bytes), "冻结件与工作副本不一致"

    readme = (
        "# measure-20260924n —— 轮 130：产物「逐句依据台账」的线上验收仪器\n\n"
        "产出证据：`docs/evidence/g113_trail_online.txt`（12/12 样本走到计数分支；"
        "C8 台账与 headline 对账 ✅；选定对象 a3e3f3dbe496 台账 12/21 行、给出依据 10、明说查无 2）。\n"
        "看图证据：`g113_trail_collapsed.png`（默认折叠后的真实状态）与 `g113_trail_open.png`"
        "（把外层台账强制展开，只为看内部排版；产品字节里没有任何 open）。\n\n"
        "这一代新增的是 **C8**：逐句台账必须与汇总数对得上账——台账行数 == min(带出处句数, 产品常量 "
        "_TRAIL_MAX)，且「给出依据的行 + 明说找不到的行」== 台账行数；封顶取自线上那份产品的常量，"
        "读不到就 RC=2 不猜。加它的理由：台账与汇总若各算各的，产物会印出「18/21 接地」却只列得出 15 句，"
        "而两边都不会让任何测试变红。\n\n"
        "| 文件 | sha256 |\n| --- | --- |\n"
        f"| `{WORKING.name}` | `{sha(probe_bytes)}` |\n"
    )
    (SNAP / "README.md").write_bytes(readme.encode("utf-8"))
    print("frozen:", WORKING.name, sha(probe_bytes))
    print("evidence:", sorted(p.name for p in EVID.glob("g113*")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

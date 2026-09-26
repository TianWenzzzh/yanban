"""轮 132 落盘：把产出「true_gap 分桶归因」读数的仪器从**容器里**取回冻结（不是复制工作副本）。

理由与轮 131 同源（同一形状已犯过三次）：钉一份从没产过读数的代码 = 假证据。
取回容器里真跑过的那份字节，并与工作副本做双向 sha 对账，不一致就以容器份为准并写进 README。
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"
ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
SNAP = ROOT / "tools" / "snapshots" / "measure-20260924p"
WORKING = pathlib.Path("E:/AIC智能体迁移包/输出/scripts/probe_gap_attribution.py")
NAME = "probe_gap_attribution.py"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def pull(path: str) -> bytes:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=25)
    try:
        _, out, err = c.exec_command(f"docker exec {CONTAINER} cat /tmp/{path}", timeout=120)
        data = out.read()
        e = err.read().decode("utf-8", "replace").strip()
        if not data:
            raise SystemExit(f"判读：容器里 /tmp/{path} 取不到字节（{e or '空'}）⇒ 不冻结、不猜")
        return data
    finally:
        c.close()


def main() -> int:
    remote = pull(NAME)
    local = WORKING.read_bytes()
    SNAP.mkdir(parents=True, exist_ok=True)
    (SNAP / NAME).write_bytes(remote)
    assert sha((SNAP / NAME).read_bytes()) == sha(remote), "冻结件与容器份不一致 ⇒ 落盘本身坏了"
    same = sha(remote) == sha(local)
    print(f"容器份 sha={sha(remote)}")
    print(f"工作副本 sha={sha(local)}｜两份一致={same}")
    diff = "" if same else ("\n⚠️ 容器份与工作副本**不一致**：钉的是容器那份（它才是产出 g116 的字节）。\n")
    readme = (
        "# measure-20260924p —— 轮 132：FAIR-RAG 单句二次检索的立项体检\n"
        + diff + "\n"
        "产出证据：`docs/evidence/g116_gap_attribution_online.txt`。探针自己的判读行原话：\n"
        "「判读：非空池 true_gap = 11.6% ≥ 10%，且放大池后仍查无依据的占 11.6%（≥ 判线）⇒ 判 G1："
        "真缺口稳定存在，FAIR-RAG 式「只为缺口句发子查询」有病人，下一轮给它做 A/B（本轮不下效果结论）」\n\n"
        "读数要点（全部由探针自己打印，未事后重算）：线上 754 个项目里 49 份带角标报告、596 句带角标；"
        "接地 497｜挂错编号 30｜true_gap 69。**空池桶 0 句**（每份被采到的报告当轮都有卡）"
        "⇒ 轮 115 那次「多数当轮没有论文卡」的怀疑在这个池子上不成立；"
        "把池子放大到同项目全部有标题的卡，69 句里 0 句能找到依据 ⇒ 也不是 `citable_papers` 截断造成的假缺口。\n"
        "另两条地板：角标越界 0 处；「。[n]」这种脱落写法 0 处（附着式 185 处）"
        "⇒ 断句只认「。！？」这一条性质在真报告上没咬到。\n\n"
        "判线来源：g92 预登记的「no_evidence / 带角标句 ≥ 10% 才立项」，本轮沿用未改；"
        "两侧最小分母按轮 115 的规矩写死（非空池桶 ≥ 60 句、空池桶 ≥ 20 句），实得 596 句达标。\n\n"
        "| 文件 | sha256 |\n| --- | --- |\n"
        f"| `{NAME}` | `{sha(remote)}` |\n"
    )
    (SNAP / "README.md").write_bytes(readme.encode("utf-8"))
    print("冻结目录:", SNAP.name, "｜文件:", sorted(p.name for p in SNAP.iterdir()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

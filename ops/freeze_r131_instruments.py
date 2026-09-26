"""轮 131 落盘：把产出 #25 读数的仪器从**容器里**取回冻结（不是复制工作副本）。

为什么必须从容器取：同一个形状已犯过三次（measure-20260923d/f/k）——工作副本在跑完之后
还会被改，复制它就等于钉一份从没跑过任何读数的代码。这里取回容器里那份真跑过的字节，
并和工作副本做双向 sha 对账：一致才说明"这份字节确实产出了 g115"，不一致就以容器份为准
并在 README 里写明差异。
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"
ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
SNAP = ROOT / "tools" / "snapshots" / "measure-20260924o"
WORKING = pathlib.Path("E:/AIC智能体迁移包/输出/scripts/probe_plan_ab.py")
NAME = "probe_plan_ab.py"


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
    back = (SNAP / NAME).read_bytes()
    assert sha(back) == sha(remote), "冻结件与容器份不一致 ⇒ 落盘本身坏了"
    same = sha(remote) == sha(local)
    print(f"容器份 sha={sha(remote)}")
    print(f"工作副本 sha={sha(local)}｜两份一致={same}")
    diff = "" if same else ("\n⚠️ 容器份与工作副本**不一致**：钉的是容器那份（它才是产出 g115 的字节）。\n")
    readme = (
        "# measure-20260924o —— 轮 131：#25 规划层 A/B（24 对）的仪器\n"
        + diff + "\n"
        "产出证据：`docs/evidence/g115_plan_ab_online.txt`。探针自己的判读行原话：\n"
        "「判读：可用对 8 <16 ⇒ **未测**——带卡子集太小不等于「规划层没用」，是这台仪器在这批料上看不见（RC=3）」\n\n"
        "读数要点（全部由探针自己打印，未事后重算）：48 条上限里实得 46 条回复（B20/A23 没走到 repair），\n"
        "模型调用 A 49 + B 44 = 93 次，长度中位 A 431 / B 438，**带卡条数 A 8/23、B 8/23**\n"
        "⇒ 两臂都带卡的对只剩 8 对，低于预登记下限 16。\n\n"
        "🔴 这一轮量到的结构性事实：g100 体检出的「两臂都带卡」通过率 9/12 = 75% 是**非沙箱**数据面的读数；\n"
        "沙箱是空库（轮 121 的隔离钩子），本轮同一通过率掉到 8/23 = 35%，正是它把 24 对压到判不了。\n"
        "所以「未测」的原因不是规划层无效，而是**分母被数据面砍掉**——要判必须按实测通过率放大 n，\n"
        "而不是把下限 16 改小（改下限就是让判据跟着读数走）。\n\n"
        "用例池：`docs/evidence/g114_question_pool.json`（24 条，取自线上库去重提问，\n"
        "溯源全量 70 条在 `g114_question_pool_full70.json`；盘点原始输出 `g114_pool_inventory.txt`）。\n\n"
        "| 文件 | sha256 |\n| --- | --- |\n"
        f"| `{NAME}` | `{sha(remote)}` |\n"
    )
    (SNAP / "README.md").write_bytes(readme.encode("utf-8"))
    print("冻结目录:", SNAP.name, "｜文件:", sorted(p.name for p in SNAP.iterdir()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

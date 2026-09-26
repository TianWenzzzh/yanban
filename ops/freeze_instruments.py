"""通用「仪器回冻」：把容器里**真跑过那份读数**的探针字节取回，冻进 tools/snapshots/<snap>/。

为什么要有它（第三次）：轮 114 记过「复制工作副本 = 钉一份从没跑过任何读数的代码」，此后轮 131、132
又各写了一份只服务单一探针的冻结脚本——同一件事抄三遍，就会有三份各自漂的 sha 打印逻辑。
现在只留这一台：--name 是容器 /tmp 与工作副本共用的文件名，--notes 是 README 正文（不含 sha 表）。

口令与 run_blind_eval 同源（环境变量 DEPLOY_PW 优先，否则就地从任务书读）：不打印、不落盘。
用法：PYTHONUTF8=1 uv run --no-project --with paramiko <本文件> --name probe_x.py \
        --snap measure-YYYYMMDDz --evidence docs/evidence/gNNN_*.txt --notes <正文文件>
退出码：0=冻结且自证通过｜2=容器取不到字节／落盘字节不一致
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import sys

ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
WORK_DIR = pathlib.Path("E:/AIC智能体迁移包/输出/scripts")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="探针文件名（容器 /tmp 与工作副本同名）")
    ap.add_argument("--snap", required=True, help="tools/snapshots/ 下的目录名")
    ap.add_argument("--evidence", required=True, help="该读数的证据文件路径（相对仓根，写进 README）")
    ap.add_argument("--notes", required=True, help="README 正文所在文件（不含 sha 表）")
    ap.add_argument("--local", action="store_true",
                    help="这台仪器在本机跑（普查/抓取/截图类）：容器里没有它的字节，"
                         "钉工作副本并在 README 写明取的是本机份（轮 120 那条"
                         "「本机工具没冻进来」的欠账用这个口子收）")
    a = ap.parse_args()

    snap = ROOT / "tools" / "snapshots" / a.snap
    working = WORK_DIR / a.name
    if not working.is_file():
        print(f"判读：工作副本 {working} 不存在 ⇒ 先确认文件名（RC=2）")
        return 2

    if a.local:
        remote = working.read_bytes()
        print(f"--local：取本机工作副本字节（这台仪器不在容器里跑）{working}")
    else:
        import paramiko

        from run_blind_eval import HOST, password
        CONTAINER = "yanban-leader-1"
        c = paramiko.SSHClient()
        c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        c.connect(HOST, username="root", password=password(), timeout=25)
        try:
            _, out, err = c.exec_command(f"docker exec {CONTAINER} cat /tmp/{a.name}", timeout=120)
            remote = out.read()
            e = err.read().decode("utf-8", "replace").strip()
        finally:
            c.close()
        if not remote:
            print(f"判读：容器里 /tmp/{a.name} 取不到字节（{e or '空'}）⇒ 不冻结、不猜（RC=2）")
            return 2

    local = working.read_bytes()
    snap.mkdir(parents=True, exist_ok=True)
    (snap / a.name).write_bytes(remote)
    if sha((snap / a.name).read_bytes()) != sha(remote):
        print("判读：落盘字节与容器份不一致 ⇒ 冻结本身坏了，不登记 sha（RC=2）")
        return 2
    same = sha(remote) == sha(local)
    print(f"取回份（{'本机工作副本' if a.local else '容器 /tmp'}）sha={sha(remote)}")
    print(f"工作副本 sha={sha(local)}｜两份一致={same}")
    warn = "" if same else "\n⚠️ 容器份与工作副本**不一致**：钉的是容器那份（它才是产出这份读数的字节）。\n"
    body = pathlib.Path(a.notes).read_text(encoding="utf-8").rstrip()
    # sha 表按目录里现有的 .py 重建：只写 --name 那一行，会把同一快照目录里
    # 前一份的哈希行抹掉（`test_measure_snapshot` 的 README 判据正是查这个）。
    rows = "\n".join(f"| `{p.name}` | `{sha(p.read_bytes())}` |"
                     for p in sorted(snap.glob("*.py")))
    readme = body + warn + f"\n\n| 文件 | sha256 |\n| --- | --- |\n{rows}\n"
    (snap / "README.md").write_bytes(readme.encode("utf-8"))
    print(f"冻结目录: {snap.name}｜文件: {sorted(p.name for p in snap.iterdir())}｜证据: {a.evidence}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

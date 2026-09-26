"""把云端容器里"真的跑过"的两份探针取回本地，并与容器自报的 sha256 双向核对。

为什么要从容器取而不是复制工作副本：工作副本在跑完之后又被改过
（`probe_citation_gap.py` 加了边跑边存夹具、`probe_gate_yield_v2.py` 加了卡数字段），
「现在这一份」已经不等于「产出 g96a/g96b 那两个数的那一份」。照惯例复制工作副本进快照目录，
钉住的就是一份从没跑过的代码——measure-20260923d 的 README 记的就是同一次事故。

只做读和落地到指定目录，不改容器里的任何东西（`docker cp` 的目标是宿主机 /root 的临时中转，
与 run_cloud_probe 上传用的同一块地）。核对不上就以 RC=2 退出，不写文件。
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"
# 默认这一份是轮 116 那次事故的现场（容器里 sha256sum 先报，本地再复算核对）。
# 换一轮就得换一对，所以命令行可覆盖：`fetch_frozen_instruments.py <目录> 名字=sha256 …`。
# 为什么必须能从外面传：把基准 sha 写死在脚本里 = 下一轮要么改源码要么取错文件，
# 而"取错文件还落地成功"正是这里唯一要防的事。
EXPECTED = {
    "probe_citation_gap.py": "859c404913bc6989e07a7a822054cf6da177f405de9b30dd1f445e7bf0cf4777",
    "probe_gate_yield_v2.py": "0354cb048e92b4e61738b7a9dbe93c6e00d68e6ba6e786a743e007bfcb2e9387",
}


def main() -> int:
    args = [a for a in sys.argv[1:] if not re.fullmatch(r"[^=]+=[0-9a-f]{64}", a)]
    pairs = dict(a.split("=", 1) for a in sys.argv[1:] if re.fullmatch(r"[^=]+=[0-9a-f]{64}", a))
    out_dir = pathlib.Path(args[0]).resolve() if args else None
    if out_dir is None or not out_dir.is_dir():
        print("用法：python fetch_frozen_instruments.py <已存在的目标目录> [名字=sha256 …]", file=sys.stderr)
        return 2
    expected = pairs or EXPECTED
    print(f"取回 {len(expected)} 份：{'、'.join(sorted(expected))}（基准 {'命令行' if pairs else '脚本内登记'}）", flush=True)
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=25)
    for name, want in expected.items():
        cp = f"docker cp {CONTAINER}:/tmp/{name} /root/{name}"
        _, out, err = c.exec_command(cp, timeout=120)
        out.channel.recv_exit_status()
        e = err.read().decode("utf-8", "replace").strip()
        if e:
            print(f"❌ {name} 从容器取出失败：{e[:300]}", file=sys.stderr)
            c.close()
            return 2
        dst = out_dir / name
        c.open_sftp().get(f"/root/{name}", str(dst))
        got = hashlib.sha256(dst.read_bytes()).hexdigest()
        status = "✅" if got == want else "❌"
        print(f"{status} {name}  {dst.stat().st_size} 字节\n   容器 {want}\n   本地 {got}", flush=True)
        if got != want:
            print("两份字节不一致（传输被改写了换行或编码？），不落地这一份", file=sys.stderr)
            dst.unlink()
            c.close()
            return 2
    c.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""轮 189d：把「梧桐调用量」的读数冻一份到本地（§6 那条线要的前后对照）。

口径不在这里重写——`wutong_call_volume.py` 自己数，这里只做三件事：
1. 先跑它的 `--selfcheck`（分错一类就会把自家流量数成"受欢迎程度"，本仓犯过同型错），
   **自检不过就不出线上读数**（RC=2），因为那时那份数不可信；
2. 把读数器 `docker cp` 进容器再在容器里跑（它的默认目录 /app/logs 只在容器里存在）；
3. 每个服务的原始输出落到 `输出/_scratch/r189d_volume_<svc>.log`，文档只指路径、不抄数字。
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paramiko                                        # noqa: E402
from run_blind_eval import HOST, password            # noqa: E402

READER = HERE / "wutong_call_volume.py"
SCRATCH = HERE.parent / "_scratch"
SERVICES = ["literature", "review", "analysis", "experiment", "writing"]


def main() -> int:
    if not READER.exists():
        print(f"🔴 找不到读数器 {READER.name} ⇒ RC=2")
        return 2
    sc = subprocess.run([sys.executable, str(READER), "--selfcheck"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(sc.stdout.strip() or sc.stderr.strip())
    if sc.returncode != 0:
        print(f"🔴 自检 RC={sc.returncode} ⇒ 分类器不可信，拒绝出线上读数（不写任何快照）")
        return 2
    (SCRATCH / "r189d_volume_selfcheck.log").write_text(sc.stdout + sc.stderr, encoding="utf-8")

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)
    rc_all = 0
    try:
        sftp = c.open_sftp()
        sftp.put(str(READER), "/tmp/wutong_call_volume.py")
        sftp.close()
        for svc in SERVICES:
            cname = f"yanban-{svc}-1"
            _i, out, err = c.exec_command(
                f"docker cp /tmp/wutong_call_volume.py {cname}:/tmp/vol.py && "
                f"docker exec {cname} python /tmp/vol.py; echo RC=$?", timeout=240)
            o = out.read().decode("utf-8", "replace")
            e = err.read().decode("utf-8", "replace")
            (SCRATCH / f"r189d_volume_{svc}.log").write_text(o + ("\n[stderr] " + e if e.strip() else ""),
                                                            encoding="utf-8")
            rcs = [ln for ln in o.splitlines() if ln.startswith("RC=")]
            print(f"—— {svc}: {rcs[-1] if rcs else '(没打印 RC)'}｜全文见 r189d_volume_{svc}.log")
            if not rcs or rcs[-1] != "RC=0":
                rc_all = 3 if rcs and rcs[-1] == "RC=3" else 2
    finally:
        c.close()
    print("判读：selfcheck 通过；各服务读数已落盘（RC 语义按读数器自己的定义："
          "0=数出来了，3=一条记录都没有，2=目录/取数问题）。"
          f"本次整体返回 RC={rc_all}（0=每个服务都数出记录）")
    return rc_all


if __name__ == "__main__":
    sys.exit(main())

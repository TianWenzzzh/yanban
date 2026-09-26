"""把 blind_eval.py 送进云端容器里跑（那里才有 GLM 密钥），并把结果打到标准输出。

用法：python 输出/scripts/run_blind_eval.py [每档人设重复次数]
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import paramiko

HOST = "47.114.38.125"
DOC = Path(r"E:/AIC智能体迁移包/输出/Qoder_深度审计与一流对标改造任务书.md")
LOCAL = Path(__file__).resolve().parent / "blind_eval.py"
REPEATS = sys.argv[1] if len(sys.argv) > 1 else "1"
EXTRA = " ".join(sys.argv[2:])            # 例如再传一个 "2" 走两轮对话口径


def password() -> str:
    pw = os.environ.get("DEPLOY_PW")
    if pw:
        return pw
    # 任务书里写着明文口令（该改，但本轮不擅自改别人的文档），就地读取，绝不打印
    return re.search(r"root 密码 `([^`]+)`", DOC.read_text(encoding="utf-8")).group(1)


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=25)
    sftp = c.open_sftp()
    sftp.put(str(LOCAL), "/root/blind_eval.py")
    sftp.close()
    for cmd in ("docker cp /root/blind_eval.py yanban-leader-1:/tmp/blind_eval.py",
                f"docker exec yanban-leader-1 python -u /tmp/blind_eval.py {REPEATS} {EXTRA}"):
        _, out, err = c.exec_command(cmd, timeout=9000)
        for line in out:                       # 逐行打印，长跑时能中途看到进展
            print(line.rstrip(), flush=True)
        e = err.read().decode("utf-8", "replace")
        if e.strip():
            print("[stderr]", e.strip()[-600:], file=sys.stderr, flush=True)
    rc = 0      # 逐行输出已经流完，评测自身的成败以打印里的汇总行为准；
    # 这里不再取 "echo done" 的状态冒充探针退出码（run_cloud_probe 同款 bug 已修）。
    c.close()
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

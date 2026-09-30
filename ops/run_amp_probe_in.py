"""把 probe_amp_access_path.py 送进 yanban-literature-1 里跑（只读体检 + 一次本地 /rpc 调用）。

run_cloud_probe.py 的容器是写死的 yanban-leader-1，而这次要看的是注册在梧桐上的那个智能体所在的
literature 容器，所以单独一条路：sftp 上传 → docker cp → docker exec python。全程不写任何业务数据。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

PROBE = Path("E:/AIC智能体迁移包/输出/scripts/probe_amp_access_path.py")
CONTAINER = sys.argv[1] if len(sys.argv) > 1 else "yanban-literature-1"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=password(), timeout=30)
sftp = c.open_sftp()
sftp.put(str(PROBE), "/tmp/probe_amp_access_path.py")
sftp.close()
for cmd in (f"docker cp /tmp/probe_amp_access_path.py {CONTAINER}:/tmp/probe.py",
            f"docker exec {CONTAINER} python /tmp/probe.py"):
    _in, out, err = c.exec_command(cmd, timeout=180)
    txt = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    print(f"\n$ {cmd}")
    print(txt[-3000:] or "(无 stdout)")
    if e.strip():
        print("stderr:", e[-600:])
c.close()

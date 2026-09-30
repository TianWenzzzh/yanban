"""重建前的只读勘察：compose 工程目录、每个伙伴容器的镜像、db 备份、调用量基线怎么分的。

只做读操作与一份服务器侧备份（docker cp 到 /root，不碰容器内任何东西）。
判据（跑前写死）：
  C1 每个目标服务都要能拿到 compose working-dir 与 image id；拿不到就在报告里写"未知"，不猜路径。
  C2 备份必须尝试 yanban.db 与 -wal / -shm 三个文件，打印字节数与 sha256 前 12 位。
  C3 调用量基线：逐文件行数 + 按 caller / 按日期 / 按 method 分组
     （现存那 45 条到底是"外部智能体调用"还是自测，这一步就要分清，不能留给下一步）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

SERVICES = ["yanban-literature-1", "yanban-review-1", "yanban-analysis-1",
            "yanban-experiment-1", "yanban-writing-1", "yanban-mcp-gateway-1", "yanban-leader-1"]
V = "/var/lib/docker/volumes/yanban_shared-logs/_data"
ANALYZE = r"""
import json, collections, glob, sys
cal, day, meth, callee = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
n = 0
for p in glob.glob('/app/logs/amp_access_*.jsonl'):
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line:
            continue
        n += 1
        try:
            d = json.loads(line)
        except Exception:
            continue
        b = d.get('body') or {}
        cal[((b.get('caller') or {}).get('aic')) or '?'] += 1
        callee[((b.get('callee') or {}).get('serviceName')) or '?'] += 1
        day[(d.get('timestamp') or '?')[:10]] += 1
        meth[((b.get('request') or {}).get('method')) or '?'] += 1
print('总条数', n)
print('按 caller:')
for k, v in cal.most_common(8):
    print('   ', k, v)
print('按被调方:')
for k, v in callee.most_common(8):
    print('   ', k, v)
print('按日期:')
for k, v in sorted(day.items()):
    print('   ', k, v)
print('按 method:')
for k, v in meth.most_common(5):
    print('   ', k, v)
"""

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=password(), timeout=30)
sftp = c.open_sftp()
sftp.putfo(__import__("io").BytesIO(ANALYZE.encode("utf-8")), "/tmp/amp_analyze.py")
sftp.close()


def sh(cmd, limit=2600):
    _in, out, err = c.exec_command(cmd, timeout=240)
    txt = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    if e.strip():
        txt += "\n[stderr] " + e[-300:]
    return txt[:limit]


print("=== C1 compose 工程与镜像 ===")
for s in SERVICES:
    line = sh("docker inspect " + s +
              " --format '{{json .Config.Labels}}' | python3 -c \"import json,sys;"
              "d=json.load(sys.stdin);"
              "print(d.get('com.docker.compose.project.working_dir') or '未知-dir',"
              "d.get('com.docker.compose.project.config_files') or '未知-cfg',"
              "(d.get('com.docker.compose.image') or '未知-img')[-12:])\"")
    print(f"  {s:24s} {line.strip()}")

print("\n=== 构建上下文（重建会不会拿到新代码）===")
print(sh("ls -d /root/yanban* /opt/yanban* /srv/yanban* /repos/yanban 2>/dev/null; "
         "find / -maxdepth 4 -name 'docker-compose*.y*' -not -path '*/overlay2/*' 2>/dev/null | head -8"))

print("=== C2 备份 yanban.db（含 wal/shm）===")
print(sh("mkdir -p /root/backup_r181c; "
         "for f in yanban.db yanban.db-wal yanban.db-shm; do docker cp yanban-leader-1:/app/data/$f /root/backup_r181c/ 2>&1 | tail -1; done; "
         "ls -la /root/backup_r181c | tail -4; sha256sum /root/backup_r181c/yanban.db* 2>/dev/null | cut -c1-20"))

print("=== C3 逐文件行数 ===")
print(sh("cd " + V + " && wc -l amp_access_*.jsonl | sort -k1 -n | tail -9"))
print("=== C3 分组（在 leader 容器里跑，日志卷就挂在 /app/logs）===")
print(sh("docker cp /tmp/amp_analyze.py yanban-leader-1:/tmp/amp_analyze.py && "
         "docker exec yanban-leader-1 python /tmp/amp_analyze.py 2>&1 | tail -28"))
c.close()

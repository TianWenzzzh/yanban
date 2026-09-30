"""重建前的第二道勘察：①今天这 8 条 access 记录是谁打的；②服务器源码树与本地是否同源。

② 是硬前置：`/opt/yanban/yanban` 里的 partner_base.py 如果和我们仓库 HEAD 不一致，
直接覆盖会把服务器上别人改过的东西冲掉（也可能把旧代码带进新镜像）。先 diff，再决定怎么放。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

TODAY = r"""
import json, glob
rows = []
for p in glob.glob('/app/logs/amp_access_*.jsonl'):
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if not (d.get('timestamp') or '').startswith('2026-09-30'):
            continue
        b = d.get('body') or {}
        rows.append((d.get('timestamp'), p.split('/')[-1],
                     (b.get('caller') or {}).get('aic'), (b.get('callee') or {}).get('aic'),
                     (b.get('request') or {}).get('route'), (b.get('response') or {}).get('statusCode'),
                     (b.get('request') or {}).get('bodySizeBytes')))
print('2026-09-30 的记录', len(rows), '条')
for r in sorted(rows):
    print('  ', r[0][:19], r[1].replace('amp_access_', '').replace('.jsonl', ''),
          '| caller=', str(r[2])[:34], '| callee=', str(r[3])[:34], '| route', r[4], 'code', r[5], 'bytes', r[6])
"""

LOCAL = ["partner_base.py", "literature_partner.py", "identity_mode.py"]

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=password(), timeout=30)
sftp = c.open_sftp()
sftp.putfo(__import__("io").BytesIO(TODAY.encode("utf-8")), "/tmp/amp_today.py")
sftp.close()


def sh(cmd, limit=2500):
    _i, out, err = c.exec_command(cmd, timeout=240)
    txt = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    return txt[:limit] + (("\n[stderr] " + e[-300:]) if e.strip() else "")


print("=== ① 今天的 access 记录 ===")
print(sh("docker cp /tmp/amp_today.py yanban-leader-1:/tmp/amp_today.py && "
         "docker exec yanban-leader-1 python /tmp/amp_today.py 2>&1 | tail -20"))

print("=== ② 服务器源码树：在哪、是不是 git 仓、与本地差多少 ===")
print(sh("cd /opt/yanban/yanban && ls -d .git 2>/dev/null && git log --oneline -1 | cat; "
         "for f in partner_base.py literature_partner.py identity_mode.py; do "
         "p=$(find /opt/yanban/yanban -maxdepth 3 -name $f | head -1); "
         "echo \"$f -> ${p:-未找到} $( [ -n \"$p\" ] && md5sum $p | cut -c1-10 )\"; done"))
print("Dockerfile.partner 的 COPY 行：")
print(sh("find /opt/yanban/yanban -maxdepth 2 -name 'Dockerfile*' | head -5 | "
         "xargs -I{} sh -c 'echo \"[{}]\"; grep -n \"^COPY\\|^FROM\\|^CMD\\|add_aip_rpc_router\" {} | head -6'"))

# 把服务器那份拷回本地比对（只读）
sftp = c.open_sftp()
Path("E:/AIC智能体迁移包/输出/_scratch/server_src").mkdir(exist_ok=True, parents=True)
for f in LOCAL:
    r = sh(f"p=$(find /opt/yanban/yanban -maxdepth 3 -name {f} | head -1); echo \"$p\"").strip().splitlines()
    remote = r[0].strip() if r else ""
    if remote and "未找到" not in remote:
        try:
            sftp.get(remote, f"E:/AIC智能体迁移包/输出/_scratch/server_src/{f}")
            print(f"取回 {f} 自 {remote}")
        except Exception as exc:
            print(f"取回 {f} 失败：{type(exc).__name__} {exc}")
sftp.close()
c.close()

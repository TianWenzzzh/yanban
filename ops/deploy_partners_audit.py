"""把"会计数的 /rpc"部署到伙伴容器：上传 → 校验 → 重建 → 容器内验证（RC 决定成败）。

前置事实（都实测过，不是猜的）：
  · 服务器源码树 /opt/yanban/yanban 里的 partner_base.py / literature_partner.py 与我们**改动之前**的
    本地版本逐字节相同（recon_server_src_r182.py 取回后 diff 过）⇒ 覆盖不会冲掉别人的修改。
  · 伙伴容器只有 logs 是卷，代码 COPY 进镜像（Dockerfile.partner:13 `COPY ${APP_DIR}/ /app/`）
    ⇒ 不重建就永远拿不到修复。
  · 重建前 yanban.db 已备份到 /root/backup_r181c（12,394,496 B，sha 前缀 9a0da101142f）。

判据：
  D1 上传后远端 md5 必须与本地一致，否则不重建（RC=2）。
  D2 重建后跑 verify_rpc_audit_live.py，它的 RC 就是本步 RC（0 才算成功；3=没落记录，4=归属没修对）。
  D3 全程打印旧/新镜像与容器状态；失败时打印回滚命令（还原 .bak_r182 + 用旧镜像重建），不自动回滚。
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

LOCAL_DIR = Path("E:/AIC智能体迁移包/code/yanban")
OUT_DIR = Path("E:/AIC智能体迁移包/输出/scripts")
FILES = ["partner_base.py", "literature_partner.py"]
REMOTE_DIR = "/opt/yanban/yanban"


def main() -> int:
    svc = sys.argv[1] if len(sys.argv) > 1 else "literature"
    cname = f"yanban-{svc}-1"
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)

    def sh(cmd, timeout=1500):
        _i, out, err = c.exec_command(cmd, timeout=timeout)
        o = out.read().decode("utf-8", "replace")
        e = err.read().decode("utf-8", "replace")
        return o, e

    sftp = c.open_sftp()
    print(f"=== D1 上传 {len(FILES)} 个文件（目标服务：{svc}）===")
    for f in FILES:
        data = (LOCAL_DIR / f).read_bytes()
        sh(f"cp -f {REMOTE_DIR}/{f} {REMOTE_DIR}/{f}.bak_r182")
        with sftp.open(f"{REMOTE_DIR}/{f}", "wb") as fh:
            fh.write(data)
        o, _e = sh(f"md5sum {REMOTE_DIR}/{f} | cut -d' ' -f1")
        remote = o.strip()
        local = hashlib.md5(data).hexdigest()
        print(f"  {f}: 本地 {local[:12]}｜远端 {remote[:12]}｜{'一致' if remote == local else '🔴 不一致'}")
        if remote != local:
            print("判读：上传校验不一致 ⇒ RC=2，不重建（原文件在 .bak_r182）")
            c.close()
            return 2
    sftp.put(str(OUT_DIR / "verify_rpc_audit_live.py"), "/tmp/verify_rpc_audit_live.py")
    sftp.close()

    old_img, _ = sh(f"docker inspect {cname} --format '{{{{.Image}}}}'")
    print(f"\n=== D3 旧镜像 {old_img.strip()[-16:]} ⇒ build（可能要几分钟）===")
    o, e = sh(f"cd {REMOTE_DIR} && docker compose build {svc} 2>&1 | tail -10", timeout=1800)
    print(o[-1000:] or "(build 无 stdout)")
    if e.strip():
        print("[stderr]", e[-400:])
    o, _e = sh(f"cd {REMOTE_DIR} && docker compose up -d {svc} 2>&1 | tail -4", timeout=600)
    print(o.strip()[-400:])
    new_img, _ = sh(f"docker inspect {cname} --format '{{{{.Image}}}}'")
    st, _ = sh(f"docker ps --filter name={cname} --format '{{{{.Status}}}}'")
    print(f"新镜像 {new_img.strip()[-16:]}｜状态 {st.strip()}")

    print("\n=== D2 容器内验证（自打一次 /rpc，看记录与 caller）===")
    # 先等就绪：上一次跑这里时容器才起 3 秒，端口没听 ⇒ verify 报 RC=2（时序，不是产品结论）
    o, _e = sh("for i in $(seq 1 40); do "
               f"docker exec {cname} python -c \"import urllib.request;"
               "print(urllib.request.urlopen('http://127.0.0.1:8031/health',timeout=3).read()[:60].decode())\" "
               "2>/dev/null && break; sleep 3; done", timeout=200)
    print("就绪探测:", o.strip()[-160:] or "(40 次都没起来)")
    sh(f"docker cp /tmp/verify_rpc_audit_live.py {cname}:/tmp/verify.py")
    o, e = sh(f"docker exec {cname} python /tmp/verify.py; echo RC=$?", timeout=300)
    print(o[-1600:])
    if e.strip():
        print("[stderr]", e[-300:])
    rc_line = [ln for ln in o.splitlines() if ln.startswith("RC=")]
    rc = int(rc_line[-1].split("=")[1]) if rc_line else 2
    print(f"\n判读：验证 RC={rc}")
    if rc != 0:
        print(f"回滚命令（不自动执行）：\n  cd {REMOTE_DIR} && for f in " +
              " ".join(FILES) + f"; do mv $f.bak_r182 $f; done && docker compose build {svc} && docker compose up -d {svc}")
    c.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())

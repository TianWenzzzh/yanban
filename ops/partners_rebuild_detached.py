# -*- coding: utf-8 -*-
"""轮 189c：把伙伴容器的 build 放在**服务器上脱离会话跑**，本地只起一次、之后短查。

为什么不再用 deploy_partners_audit.py 那条长连接：它把 `docker compose build` 挂在同一个
paramiko exec 通道里等（timeout=1800）。一次 build 实测要 25 分钟以上，通道一超时或被
服务器掐掉，远端进程跟着没了——§6 这条线前面两次"SSH 不回 banner / 读超时"就是这个形状。
剩下还有 review/analysis/experiment/writing/mcp-gateway 五个服务，每个都要 build，
所以把长活交给 `setsid nohup`，本地只做两件事：**起**（一次 exec，秒级返回）和**查**（短 exec）。

用法：
  起：      python partners_rebuild_detached.py start <svc>
  查：      python partners_rebuild_detached.py status <svc>
  收尾：    python partners_rebuild_detached.py finish <svc>     # build 完了才做 up/health/verify
全程只在 /tmp 落地自己的脚本与日志，不碰 /etc、不 reload、不动数据库文件。
退出码（status/finish 各自打印）：0=验证通过；2=仪器/时序问题；3=没落记录；4=归属没修对；
                              5=build 还在跑（没结论，别读成失败）；6=远端脚本自己判失败。
"""
from __future__ import annotations

import base64
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paramiko                                     # noqa: E402
from run_blind_eval import HOST, password           # noqa: E402（沿用现场那台取密码的方式，不打印值）

LOCAL_DIR = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
REMOTE_DIR = "/opt/yanban/yanban"     # 抄自 deploy_partners_audit.py（上一版我写死成 /opt/yanban，被 compose 当场拒绝）
VERIFY = pathlib.Path(__file__).resolve().parent / "verify_rpc_audit_live.py"


def module_of(svc: str) -> str:
    return svc.replace("-", "_") + "_partner"


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)
    return c


def sh(c: paramiko.SSHClient, cmd: str, timeout: int = 60) -> tuple[str, str, int]:
    """短命令。构建这种长活**不许**走这里——那是本脚本要解决的问题。"""
    _in, out, err = c.exec_command(cmd, timeout=timeout)
    return out.read().decode("utf-8", "replace"), err.read().decode("utf-8", "replace"), out.channel.recv_exit_status()


def remote_script(svc: str) -> str:
    """服务器上那份一次性脚本：build → up → 等就绪 → 跑 verify，全程写自己的日志。

    🔴 端口不写死：从容器里那个 partner 模块现取 `PORT`（我在本地猜 8032—8036 就是给没测过的
    东西编数）。取不到就标 port_fail 退出，让 status 报 RC=2（仪器问题），不报产品结论。
    每条状态行以 `#| ` 开头，status 一行 grep 就能读出"跑到哪步 + 那步 rc"。
    """
    mod = module_of(svc)
    return f"""#!/bin/sh
LOG=/tmp/r189c_{svc}.log
mark() {{ echo "#| $1 rc=$2 $(date +%H:%M:%S)" >> $LOG; }}
: > $LOG
mark start 0
cd {REMOTE_DIR} || {{ mark cd_fail 1; exit 1; }}
docker compose build {svc} >> $LOG 2>&1
BRC=$?
mark build $BRC
if [ $BRC -ne 0 ]; then mark done 6; exit 6; fi
docker compose up -d {svc} >> $LOG 2>&1
mark up $?
CNAME=$(docker ps --filter name={svc} --format '{{{{.Names}}}}' | head -1)
echo "容器 ${{CNAME:-空}}" >> $LOG
[ -n "$CNAME" ] || {{ mark no_container 1; exit 6; }}
PORT=$(docker exec "$CNAME" python -c "import {mod};print({mod}.PORT)" 2>>$LOG)
case "$PORT" in
  ''|*[!0-9]*) mark port_fail 1; exit 2 ;;
esac
echo "端口取自 $mod.PORT = $PORT" >> $LOG
i=0
while [ $i -lt 60 ]; do
  docker exec "$CNAME" python -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:'+'$PORT'+'/health',timeout=3).status)" >/dev/null 2>&1 && break
  i=$((i+1)); sleep 3
done
mark health $i
docker cp /tmp/verify_rpc_audit_live.py "$CNAME":/tmp/verify.py >> $LOG 2>&1
mark cpverify $?
docker exec "$CNAME" python /tmp/verify.py >> $LOG 2>&1
VRC=$?
echo "VERIFY_RC=$VRC" >> $LOG
mark done $VRC
"""


def start(svc: str) -> int:
    c = connect()
    try:
        script = remote_script(svc)
        # base64 落地：避免中文/引号穿过两层 shell（本机 GBK 的老坑）
        blob = base64.b64encode(script.encode("utf-8")).decode("ascii")
        _o, e, rc = sh(c, f"echo {blob} | base64 -d > /tmp/r189c_{svc}.sh && "
                          f"printf %s $(cat /tmp/r189c_{svc}.sh) > /dev/null && echo WROTE_OK")
        if "WROTE_OK" not in _o:
            print(f"🔴 远端脚本没写成：{e[:200]}")
            return 2
        sftp = c.open_sftp()
        sftp.put(str(VERIFY), "/tmp/verify_rpc_audit_live.py")
        sftp.close()
        _o2, _e2, _rc2 = sh(c, f"setsid nohup sh /tmp/r189c_{svc}.sh > /dev/null 2>&1 < /dev/null & echo LAUNCHED; sleep 1; "
                            f"pgrep -f 'r189c_{svc}.sh' | head -3")
        print(f"start {svc}: {_o2.strip()}")
        if "LAUNCHED" not in _o2 or not _o2.strip().splitlines()[-1].strip():
            print("🔴 没看到后台进程 ⇒ 起失败（不是产品结论）")
            return 2
        return 0
    finally:
        c.close()


def status(svc: str) -> int:
    c = connect()
    try:
        o, _e, _rc = sh(c, f"grep '^#|' /tmp/r189c_{svc}.log 2>/dev/null | tail -8; "
                           f"echo '---尾部---'; tail -4 /tmp/r189c_{svc}.log 2>/dev/null")
        print(o or "(远端日志还不存在)")
        import re
        m = re.search(r"#\| done rc=(\d+)", o)
        if m:
            rc = int(m.group(1))
            print(f"判读：远端跑完，验证 RC={rc}")
            return rc
        if re.search(r"#\| (no_container|port_fail)", o):
            print("判读：仪器连不上被测容器（容器名/模块/端口取不到）⇒ RC=2，不是产品结论")
            return 2
        if re.search(r"#\| build rc=[1-9]", o):
            print("判读：远端 build 自己判失败 ⇒ RC=6，全文见 /tmp/r189c_%s.log" % svc)
            return 6
        print("判读：还没跑完（RC=5）——既不是成功也不是失败，别读成结论")
        return 5
    finally:
        c.close()


def recon(svc: str) -> int:
    """只读勘察：远端有没有在 build、最新镜像是哪一颗、容器现在跑的是哪个镜像。

    存在的理由：那条**阻塞版**命令读不到结论时，我需要知道"远端还在不在跑"，
    而不是凭本地日志 0 增长就判它挂了（本会话两次把"跑完整份才打印"读成死掉）。
    这里只读 `ps`/`docker images`/`docker inspect`/日志尾部，不碰容器、不发业务调用。
    """
    c = connect()
    try:
        cmd = ("ps -eo pid,etime,args | grep -c '[d]ocker compose build' ; "
               "ps -eo pid,etime,args | grep '[d]ocker compose build' | head -4 ; "
               f"docker images --format '{{{{.Repository}}}} {{{{.ID}}}} {{{{.CreatedSince}}}}' | grep -i {svc} | head -3 ; "
               f"docker ps --filter name={svc} --format '{{{{.Names}}}} {{{{.Image}}}} {{{{.Status}}}}' ; "
               f"tail -3 /tmp/r189c_{svc}.log 2>/dev/null || echo '(没有脱离会话的日志)'").strip()
        o, e, rc = sh(c, cmd, timeout=90)
        print(o or f"🔴 远端勘察没有任何输出（rc={rc}）：{e[:200]}")
        return 0 if o else 2
    finally:
        c.close()


def resume(svc: str) -> int:
    """镜像已经 build 好、只差起容器 + 验证时走这条短命令（不再等那条挂死的长通道）。

    为什么需要：本轮实测——远端新镜像 11 分钟前就产出了、`docker compose build` 进程也不在了，
    但阻塞版那条 exec 通道仍然没返回（远端进程退了、通道没关）。**"通道没返回"不等于"远端没做完"**，
    这一步就是把这个区别变成可执行的：只做 up → 等 /health → cp verify → exec verify，
    每步都是秒级到分钟级的短 exec，不再挂 30 分钟。
    """
    c = connect()
    try:
        old, _e, _ = sh(c, f"docker inspect yanban-{svc}-1 --format '{{{{.Image}}}}' | cut -c8-19")
        o, _e, _ = sh(c, f"cd {REMOTE_DIR} && docker compose up -d {svc} 2>&1 | tail -3", timeout=600)
        print("up:", o.strip()[-200:])
        new, _e, _ = sh(c, f"docker inspect yanban-{svc}-1 --format '{{{{.Image}}}}' | cut -c8-19")
        st, _e, _ = sh(c, f"docker ps --filter name=yanban-{svc}-1 --format '{{{{.Status}}}}'")
        print(f"镜像 {old.strip()} → {new.strip()}｜状态 {st.strip()}")
        # 🔴 不再自己猜端口：verify_rpc_audit_live.py 自己扫候选端口（8031—8060），
        #    它报 RC=2 = 还没在听（时序），就隔 6s 再试，最多 8 次；连试不出才认 RC=2。
        sftp = c.open_sftp()
        sftp.put(str(VERIFY), "/tmp/verify_rpc_audit_live.py")
        sftp.close()
        sh(c, f"docker cp /tmp/verify_rpc_audit_live.py yanban-{svc}-1:/tmp/verify.py")
        rc = 2
        for attempt in range(1, 9):
            o, e, _ = sh(c, f"docker exec yanban-{svc}-1 python /tmp/verify.py; echo RC=$?", timeout=300)
            rc_line = [ln for ln in o.splitlines() if ln.startswith("RC=")]
            rc = int(rc_line[-1].split("=")[1]) if rc_line else 2
            print(f"—— 第 {attempt} 次 verify RC={rc}")
            print(o[-1600:])
            if e.strip():
                print("[stderr]", e[-300:])
            if rc != 2:
                break
            import time
            time.sleep(6)
        print(f"判读：验证 RC={rc}（0=记录+1 且 caller 是真实 senderId；3=没落记录；2=端口/时序，不算产品结论；4=归属仍写死）")
        return rc
    finally:
        c.close()


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("start", "status", "recon", "resume"):
        print(__doc__)
        sys.exit(2)
    action = sys.argv[1]
    if action == "start":
        sys.exit(start(sys.argv[2]))
    if action == "recon":
        sys.exit(recon(sys.argv[2]))
    sys.exit(resume(sys.argv[2]) if action == "resume" else status(sys.argv[2]))

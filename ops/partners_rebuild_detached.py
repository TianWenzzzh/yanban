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


def preflight(svc: str) -> int:
    """起跑前的只读核对（不上传、不 build）：远端 `partner_base.py` 是否就是本地那份字节。

    为什么要有这一步：`start` 只跑 `docker compose build`，它吃的是 `/opt/yanban/yanban` 里**现有的**字节。
    如果那份 `partner_base.py` 是旧的，build 会照样绿、verify 却是在验一条没有审计路由的镜像——
    这就是假绿。审计路由的挂载点在 `partner_base.py:188`（除 literature 自己 import 之外都走这里），
    所以这五个服务不需要改各自的 `*_partner.py`，只需要确认基座文件对得上。
    行尾/编码判据：md5 不一致时再算一次"剥掉非 ASCII 后"的哈希，用来分清
    "对端把中文注释弄丢了（内容仍等价）"和"内容真的不是同一份（别 build）"。
    """
    import hashlib
    local = (LOCAL_DIR / "partner_base.py").read_bytes()
    raw = hashlib.md5(local).hexdigest()
    norm = hashlib.md5(bytes(b for b in local if b < 0x80)).hexdigest()
    c = connect()
    try:
        o, e, rc = sh(c, f"md5sum {REMOTE_DIR}/partner_base.py 2>&1; "
                         f"python3 -c \"import hashlib;d=open('{REMOTE_DIR}/partner_base.py','rb').read();"
                         f"print(hashlib.md5(bytes(b for b in d if b<0x80)).hexdigest())\" 2>&1; "
                         f"ls {REMOTE_DIR}/{module_of(svc)}.py 2>&1")
        print(o or f"🔴 读不到远端哈希：{e[:200]}")
        lines = o.splitlines()
        # 整条命令的 rc 会因为它**不关心**的 `ls review_partner.py` 而变 2（本会话第一次跑就是这样），
        # 所以判定只看前两行哈希读数的形状，不看合并 rc。
        import re as _re
        if len(lines) < 2 or not _re.fullmatch(r"[0-9a-f]{32}", lines[0].split()[0]):
            print("🔴 没读到远端哈希两行（文件不存在或命令没输出）⇒ RC=2，不是产品结论")
            return 2
        r_raw, r_norm = lines[0].split()[0], lines[1].strip()
        if r_raw == raw:
            print(f"✅ partner_base.py 逐字节一致（md5 {raw[:12]}）⇒ 可以放心 build {svc}")
            return 0
        if r_norm == norm:
            print(f"⚠ md5 不一致但剥非 ASCII 后一致（{r_raw[:12]} vs {raw[:12]}；归一 {r_norm[:12]}）"
                  f"⇒ 差的是中文注释字节，代码等价；可 build，但结论里要写明『归一化一致、非逐字节一致』")
            return 0
        print(f"🔴 远端那份不是本地这份（md5 {r_raw[:12]}｜归一 {r_norm[:12]}，本地 {raw[:12]}/{norm[:12]}）"
              f"⇒ 先查清再 build，否则验的是一条来历不明的镜像。RC=2")
        return 2
    finally:
        c.close()


BATCH_SH = """#!/bin/sh
# 一轮把剩下五个伙伴服务串起来：build -> up -> 等就绪 -> verify，每步只往自己的日志写一行状态。
# 🔴 模块名不猜：从容器 PID 1 的 cmdline 里取 `<模块>:app` 那个词。
#    本机 preflight 实测远端是 `partner_review.py`/`partner_analysis.py` 这种前缀命名，
#    只有 literature 叫 `literature_partner.py`；按 `svc + "_partner"` 拼出来的模块名
#    `docker exec python -c import` 只会给 Traceback，而它在旧版会被读成 port_fail（RC=2）——
#    等于把"我命名猜错了"伪装成"仪器时序问题"。
# 🔴 端口同样不猜：取自那个模块自己的 PORT；取不到就标 mod_fail/port_fail，交给 status 报 RC=2。
LOG=/tmp/r189d_batch.log
mark() { echo "#| $1 $2 rc=$3 $(date +%H:%M:%S)" >> $LOG; }
: > $LOG
mark batch start 0
cd @DIR@ || { mark batch cd_fail 1; exit 1; }
for SVC in review analysis experiment writing mcp-gateway; do
  docker compose build "$SVC" >> $LOG 2>&1
  BRC=$?
  mark $SVC build $BRC
  if [ $BRC -ne 0 ]; then mark $SVC skip 6; continue; fi
  docker compose up -d "$SVC" >> $LOG 2>&1
  mark $SVC up $?
  CNAME=$(docker ps --filter name=yanban-$SVC-1 --format '{{.Names}}' | head -1)
  if [ -z "$CNAME" ]; then mark $SVC no_container 1; continue; fi
  MOD=$(docker exec "$CNAME" sh -c "tr '\\0' '\\n' < /proc/1/cmdline" 2>/dev/null \\
        | grep -o '^[A-Za-z0-9_]*:app$' | head -1 | cut -d: -f1)
  # 🔴 端口两种来源，都不许我猜：① 模块自己的 PORT（实测只有 literature_partner 定义了它）；
  #    ② 取不到就用 `docker port` 报给宿主的那颗容器端口（compose 里 publish 出来的事实）。
  #    轮 189d 实测：review/analysis/experiment/writing 四个服务都因 ① 取不到而标了 port_fail，
  #    build 与 up 其实都 rc=0 —— 一个仪器假设错，不该长得像"产品没起来"。
  PORT=$(docker exec "$CNAME" python -c "import $MOD;print($MOD.PORT)" 2>/dev/null)
  case "$PORT" in
    ''|*[!0-9]*) PORT=$(docker port "$CNAME" 2>/dev/null | head -1 | cut -d/ -f1) ;;
  esac
  case "$PORT" in
    ''|*[!0-9]*) mark $SVC port_fail 1; continue ;;
  esac
  echo "  $SVC: 模块 $MOD 端口 $PORT 容器 $CNAME" >> $LOG
  i=0
  while [ $i -lt 40 ]; do
    docker exec "$CNAME" python -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:'+'$PORT'+'/health',timeout=3).status)" >/dev/null 2>&1 && break
    i=$((i+1)); sleep 3
  done
  mark $SVC health $i
  docker cp /tmp/verify_rpc_audit_live.py "$CNAME":/tmp/verify.py >> $LOG 2>&1
  docker exec "$CNAME" python /tmp/verify.py >> $LOG 2>&1
  mark $SVC verify $?
done
mark batch done 0
"""


def batch() -> int:
    """起一次脱离会话的串跑（五个服务），本地只负责落地脚本 + 拉起，不等结果。"""
    script = BATCH_SH.replace("@DIR@", REMOTE_DIR)
    blob = base64.b64encode(script.encode("utf-8")).decode("ascii")
    c = connect()
    try:
        _o, e, _rc = sh(c, f"echo {blob} | base64 -d > /tmp/r189d_batch.sh && sh -n /tmp/r189d_batch.sh && echo SYNTAX_OK")
        if "SYNTAX_OK" not in _o:
            print(f"🔴 远端脚本语法没过（不拉起）：{e[:300]}")
            return 2
        sftp = c.open_sftp()
        sftp.put(str(VERIFY), "/tmp/verify_rpc_audit_live.py")
        sftp.close()
        o2, _e2, _r2 = sh(c, "setsid nohup sh /tmp/r189d_batch.sh > /dev/null 2>&1 < /dev/null & "
                            "sleep 2; echo LAUNCHED; pgrep -f '[r]189d_batch.sh' | head -3")
        print(o2.strip())
        if "LAUNCHED" not in o2 or len(o2.strip().splitlines()) < 2:
            print("🔴 没看到后台进程 ⇒ 起失败（不是产品结论）")
            return 2
        return 0
    finally:
        c.close()


def batch_status() -> int:
    c = connect()
    try:
        o, _e, _rc = sh(c, "grep '^#|' /tmp/r189d_batch.log 2>/dev/null; echo '---尾部---'; "
                           "tail -6 /tmp/r189d_batch.log 2>/dev/null")
        print(o or "(远端日志还不存在)")
        done = "#| batch done" in o
        import re
        rows = re.findall(r"#\| (\S+) (\S+) rc=(\d+)", o)
        checks = [r for r in rows if r[1] == "verify"]
        if not done:
            print("判读：还没跑完（RC=5）——既不是成功也不是失败，别读成结论")
            return 5
        bad = [r for r in checks if r[2] != "0"]
        skipped = [r for r in rows if r[1] in ("mod_fail", "port_fail", "no_container", "build", "skip")
                   and r[2] != "0"]
        if bad or len(checks) < 5:
            print(f"判读：跑完了，但 verify 只有 {len(checks)}/5 条、其中非 0 的 {len(bad)} 条 "
                  f"⇒ RC=3（没落记录/仪器没够到），逐条见上面")
            return 3
        if skipped:
            print(f"判读：5 个 verify 全 0，但另有 {len(skipped)} 条仪器标记非 0 ⇒ 看上面逐行，别当成全绿")
            return 3
        print("判读：5 个服务的 verify 全 RC=0 ⇒ 审计路由在五个伙伴容器里都成立")
        return 0
    finally:
        c.close()


def backup() -> int:
    """最高指令第 4 条：碰云端之前先把 leader 容器的 yanban.db 连 -wal/-shm 一起拉出来。

    这批重建理论上只动伙伴容器（DB 在 leader 里），但那条规则是无条件的，
    而且这条命令本身只读容器、只在服务器 /root/backup 落文件——代价一次 docker cp。
    """
    import time
    ts = time.strftime("%H%M%S")
    c = connect()
    try:
        leader = c.exec_command("docker ps --filter name=yanban-leader-1 --format '{{.Names}}'")[1].read().decode().strip()
        if not leader:
            print("🔴 没找到 leader 容器 ⇒ 不备份也不动云端，RC=2")
            return 2
        # 🔴 上一版这里的 `-wal/-shm` 用了 shell 的 `$ts`，而 ts 是**本地 Python 变量**：
        #    服务器上它为空 ⇒ 文件落成 yanban.db.r189d、grep 的却是 r189d0630xx ⇒ "没落地"是假读数，
        #    真备份其实写成功了。这里改成用 f-string 把 ts 插进命令，并且把"三件里到了哪几件"如实报出来。
        o, e, rc = sh(c, f"mkdir -p /root/backup && for f in yanban.db yanban.db-wal yanban.db-shm; do "
                         f"docker cp {leader}:/app/data/$f /root/backup/$f.r189d{ts} 2>/dev/null "
                         f"&& echo \"到了 $f\" || echo \"没有 $f（容器里不存在，正常：合并后 WAL 会被清掉）\"; done; "
                         f"ls -l /root/backup | grep r189d{ts}", timeout=300)
        print(o or f"🔴 备份没落地任何文件（rc={rc}）：{e[:200]}")
        return 0 if o.strip() else 2
    finally:
        c.close()


def pull() -> int:
    """把远端那份脱离会话的日志取回本地 `_scratch`，让结论有独立读数文件（不只在屏幕上滚过）。

    存在的理由：§7.2 要"每条一段证据：命令 + 退出码 + **读数文件**"。
    只在终端里看过的输出下一场无法核对。
    """
    dest = pathlib.Path("E:/AIC智能体迁移包/输出/_scratch/r189d_batch.log")
    c = connect()
    try:
        sftp = c.open_sftp()
        try:
            sftp.get("/tmp/r189d_batch.log", str(dest))
        finally:
            sftp.close()
        size = dest.stat().st_size
        print(f"取回 {dest}（{size} 字节）")
        return 0 if size > 0 else 2
    finally:
        c.close()


def inspect() -> int:
    """只读列出：远端目录里真实的 partner 模块名、compose 定义的服务与构建上下文、本地对照。

    存在的理由：`module_of()`（`svc` → `<svc>_partner`）是我**按命名规则推的**，
    第一次 preflight 就撞上 `/opt/yanban/yanban/review_partner.py` 不存在——
    推出来的模块名拿去 `docker exec python -c import` 只会得到一个 Traceback，
    而那在本脚本里会被读成 port_fail（RC=2），把"我猜错了"伪装成"仪器时序问题"。
    """
    c = connect()
    try:
        o, e, rc = sh(c, f"ls {REMOTE_DIR}/*.py 2>/dev/null | xargs -n1 basename 2>/dev/null | tr '\\n' ' '; echo; "
                         f"echo '--- compose 服务与构建上下文 ---'; "
                         f"cd {REMOTE_DIR} && docker compose config 2>/dev/null | "
                         f"grep -E '^  [a-z0-9-]+:|^    (build|context|dockerfile|image):' | head -60; "
                         f"echo '--- 在跑的容器 ---'; "
                         f"docker ps --format '{{{{.Names}}}} {{{{.Image}}}} {{{{.Status}}}}'", timeout=120)
        print(o)
        if e.strip():
            print("[stderr]", e[:300])
        return 0 if o.strip() else 2
    finally:
        c.close()


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("start", "status", "recon", "resume", "preflight",
                                                 "inspect", "batch", "batch_status", "backup", "pull"):
        print(__doc__)
        sys.exit(2)
    action = sys.argv[1]
    if action in ("inspect", "batch", "batch_status", "backup", "pull"):
        sys.exit({"inspect": inspect, "batch": batch, "batch_status": batch_status,
                  "backup": backup, "pull": pull}[action]())
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    if action == "start":
        sys.exit(start(sys.argv[2]))
    if action == "recon":
        sys.exit(recon(sys.argv[2]))
    if action == "preflight":
        sys.exit(preflight(sys.argv[2]))
    sys.exit(resume(sys.argv[2]) if action == "resume" else status(sys.argv[2]))

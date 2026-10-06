r"""轮 308c：把「自调回路＋常驻上报器」两件安置进生产机（零 build：SFTP + `docker run`，不碰现有容器）。

形状（为什么这样）：
  · 上报器 `amp_ship_r308c.py`：只读挂共享卷 `yanban_shared-logs:/logs:ro`，把 `amp_access*.jsonl`
    的新行 produce 到 `wt.ioa.pub:19092` 的 `amp.access`（平台 docs.html 给外部 Agent 的上报端点，
    实测明文 Kafka 应答、主题清单含 amp.access/dlq）。位点落 `/root/yanban_amp_ship/amp_ship_state.json`。
  · 回路 `selfcall_r308c.py`：同一镜像跑一个循环，`leader → http://yanban-literature-1:8031/rpc`
    的真检索调用；caller 侧记录写 `/logs/amp_access_leaderclient.jsonl`（卷，rw），callee 侧由
    文献伙伴自己写——两侧都进卷，由上报器送出。
  · 两个容器都 `--restart unless-stopped`，名字固定 `yanban-amp-ship` / `yanban-selfcall`；
    撤退＝`docker rm -f yanban-amp-ship yanban-selfcall` ＋ `rm -rf /root/yanban_amp_ship`。

判据（跑前写死）：
  A0 目标机现读 `data_snapshot_r302.target()`；通道不开 ⇒ RC=2。
  A1 两件 SFTP 到 `/root/yanban_amp_ship/`，**逐件 sha256 对账**（本地算、远端算、比）。
  A2 起容器前先查重名：`yanban-amp-ship` / `yanban-selfcall` 已存在 ⇒ 停手 RC=3（不许静默覆盖）。
  A3 起上报器；8 秒内 docker logs 里必须出现 `INIT|` 行（位点初始化）⇒ 否则 RC=3 并打印日志尾。
  A4 起回路；12 秒内 logs 里必须出现 `BOOT|` 行 ⇒ 否则 RC=3 并打印日志尾。
  A5 再等 45 秒：上报器 logs 里必须出现至少一条 `SM|`（说明回路刚写的记录真被转发了）⇒
     没有 ⇒ RC=4（两容器都在跑但链条没动，要人看）。
  A6 打印两容器 `docker ps` 行与最后 8 行日志（证据随读数）。
退出码：0＝全过｜2＝通道不成立｜3＝安置失败（已打印日志尾，未做任何回滚——没改现有容器）｜4＝装了但链条没动。
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {
    "amp_ship_r308c.py": os.path.join(HERE, "amp_ship_r308c.py"),
    "selfcall_r308c.py": os.path.join(HERE, "selfcall_r308c.py"),
}
DEST = "/root/yanban_amp_ship"
SHIP_NAME = "yanban-amp-ship"
DRIVER_NAME = "yanban-selfcall"
IMAGE = "yanban-literature:latest"


def out(s=""):
    print(s, flush=True)


def main() -> int:
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    out("A0｜目标机现读：" + ds.target())
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        out("A0|🔴 SSH 通道不可用 %r ⇒ AMPLOOP_RC=2" % (e,))
        return 2

    def r(cmd, to=120):
        _, o, er = conn.exec_command(cmd, timeout=to)
        o.channel.recv_exit_status()
        return o.read().decode("utf-8", "replace"), er.read().decode("utf-8", "replace")

    # A1 落件 + 对账
    o, _ = r("mkdir -p %s && ls %s | wc -l" % (DEST, DEST))
    sftp = conn.open_sftp()
    ok1 = True
    for name, local in FILES.items():
        sftp.put(local, "%s/%s" % (DEST, name))
        local_sha = hashlib.sha256(open(local, "rb").read()).hexdigest()[:12]
        o, _ = r("sha256sum %s/%s | cut -c1-12" % (DEST, name))
        remote_sha = o.strip()
        same = local_sha == remote_sha
        ok1 = ok1 and same
        out("A1|%s 本地 sha=%s 远端 sha=%s ⇒ %s" % (name, local_sha, remote_sha, "等" if same else "🔴不等"))
    sftp.close()
    if not ok1:
        out("A1|🔴 逐件对账不过 ⇒ AMPLOOP_RC=3")
        return 3

    # A2 重名检查
    o, _ = r("docker ps -a --format '{{.Names}}' | grep -E '^(%s|%s)$' || true" % (SHIP_NAME, DRIVER_NAME))
    if o.strip():
        out("A2|🔴 已有同名容器：%s ⇒ 停手（要重建先明确 docker rm -f）⇒ AMPLOOP_RC=3" % o.split())
        return 3
    out("A2|无重名容器 ✓")

    # A3 上报器（🔴 基础镜像的 ENTRYPOINT 是 `python -m uvicorn …`，必须 --entrypoint 顶掉；
    #     `docker run -d` 成功时 stdout 是容器 ID（64 hex），不是容器名——判据按 ID 形状认）
    cmd_ship = (f"docker run -d --name {SHIP_NAME} --restart unless-stopped --network yanban_default "
                f"--entrypoint python3 "
                f"-v yanban_shared-logs:/logs:ro -v {DEST}:/ship {IMAGE} "
                f"/ship/amp_ship_r308c.py")
    o, e = r(cmd_ship)
    if not (len(o.strip()) == 64 and all(ch in "0123456789abcdef" for ch in o.strip())):
        out("A3|🔴 docker run 上报器失败：%s %s ⇒ AMPLOOP_RC=3" % (o.strip()[:120], e.strip()[:200]))
        return 3
    time.sleep(8)
    o, _ = r("docker logs --tail 12 %s 2>&1" % SHIP_NAME)
    out("A3|上报器日志尾：\n" + o.strip())
    if "INIT|" not in o:
        out("A3|🔴 没看到 INIT| 行 ⇒ AMPLOOP_RC=3")
        return 3

    # A4 回路
    cmd_drv = (f"docker run -d --name {DRIVER_NAME} --restart unless-stopped --network yanban_default "
               f"--entrypoint python3 "
               f"-v yanban_shared-logs:/logs -v {DEST}:/ship {IMAGE} "
               f"/ship/selfcall_r308c.py")
    o, e = r(cmd_drv)
    if not (len(o.strip()) == 64 and all(ch in "0123456789abcdef" for ch in o.strip())):
        out("A4|🔴 docker run 回路失败：%s %s ⇒ AMPLOOP_RC=3" % (o.strip()[:120], e.strip()[:200]))
        return 3
    time.sleep(12)
    o, _ = r("docker logs --tail 12 %s 2>&1" % DRIVER_NAME)
    out("A4|回路日志尾：\n" + o.strip())
    if "BOOT|" not in o:
        out("A4|🔴 没看到 BOOT| 行 ⇒ AMPLOOP_RC=3")
        return 3

    # A5 等一条 SM|
    deadline = time.time() + 60
    sm_found = ""
    while time.time() < deadline:
        o, _ = r("docker logs --tail 30 %s 2>&1" % SHIP_NAME)
        if "SM|" in o:
            sm_found = o
            break
        time.sleep(6)
    out("A5|上报器日志尾：\n" + (sm_found or o).strip())
    if not sm_found:
        out("A5|🔴 两容器在跑但没有 SM| 行（链条没动）⇒ AMPLOOP_RC=4")
        return 4

    # A6 证据
    o, _ = r("docker ps --format '{{.Names}} {{.Status}}' | grep -E '(%s|%s)'" % (SHIP_NAME, DRIVER_NAME))
    out("A6|容器：\n" + o.strip())
    out("判读｜✅ 回路与上报器在跑、第一卷记录已转发 ⇒ AMPLOOP_RC=0"
        "（撤退：docker rm -f %s %s ＋ rm -rf %s）" % (SHIP_NAME, DRIVER_NAME, DEST))
    return 0


if __name__ == "__main__":
    sys.exit(main())

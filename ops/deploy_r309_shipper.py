#!/usr/bin/env python3
"""轮 309：把改造后的上报器（前缀→主题路由 + S1b 换代位点）零 build 部署到生产机并出闸门。

形状照 `migrate_r308c_identity.py` M4 那套：目标机唯一权威取自 `data_snapshot_r302.endpoint()`
（两台机同时在跑时打错机器不会报错），宿主落文件 → `docker restart`，**不 build、不 recreate、不碰别的容器**。

判线（跑前写死）：
  P1 现役容器 `yanban-amp-ship` 在跑，且它的命令/挂载里确实是 `/ship/amp_ship_r308c.py`
  P2 备份先行：现役脚本与状态文件各留 `.bak_" + BAK + "`，并把回滚命令打印出来
  P3 上传后远端 sha256 == 本地 sha256（逐字），才允许 `mv` 就位
  P4 重启后日志里出现 `BOOT|gen=r309`，且**换代那一轮**心跳文件是 `NEW|… off=<尾巴>`（不是 off=0）
  P5 ≤150 秒内看到 `SM|file=amp_heartbeat_… topic=amp.heartbeat`（心跳真的在往外转）
  P6 access 的老位点不许倒退：状态里 amp_access 各文件 offset ≥ 部署前
退出码：0=六格全过｜2=前置门没过（没动线上任何东西）｜3=部署后判线不过（脚本会先打印回滚命令）
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
LOCAL = HERE / "amp_ship_r308c.py"
REMOTE_DIR = "/root/yanban_amp_ship"
REMOTE = REMOTE_DIR + "/amp_ship_r308c.py"
STATE = REMOTE_DIR + "/amp_ship_state.json"
# 备份位后缀：第二次换版本必须换个名（P2 会拒绝覆盖已存在的备份，回滚点不能被自己踩掉）
BAK_SUFFIX = sys.argv[1] if len(sys.argv) > 1 else "r309"
BAK_SCRIPT = REMOTE + ".bak_" + BAK_SUFFIX
BAK_STATE = STATE + ".bak_" + BAK_SUFFIX
CTR = "yanban-amp-ship"


def out(s: str = "") -> None:
    print(s, flush=True)


def load_ds():
    spec = importlib.util.spec_from_file_location("ds302_r309", str(HERE / "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    return ds


def main() -> int:
    ds = load_ds()
    out("P0｜目标机：" + ds.target())
    local_bytes = LOCAL.read_bytes()
    local_sha = hashlib.sha256(local_bytes).hexdigest()
    out("P0｜本地脚本 sha=%s size=%d" % (local_sha[:16], len(local_bytes)))

    conn = ds._conn()

    def r(cmd, to=180):
        _, o, er = conn.exec_command(cmd, timeout=to)
        o.channel.recv_exit_status()
        return o.read().decode("utf-8", "replace").strip(), er.read().decode("utf-8", "replace").strip()

    # ── P1 前置：容器在跑、命令与挂载对得上 ────────────────────────────
    o, e = r("docker ps --filter name=^/%s$ --filter status=running --format '{{.Names}}|{{.Status}}'" % CTR)
    if CTR not in o:
        out("P1|🔴 %s 不在跑（读数=%r %r）⇒ SHIP_RC=2" % (CTR, o[:120], e[:120]))
        return 2
    out("P1|容器在跑：%s" % o)
    o, _ = r("docker inspect -f '{{json .Config.Cmd}} MOUNT={{range .Mounts}}{{.Source}}:{{.Destination}} {{end}}' " + CTR)
    out("P1|Cmd/Mount=%s" % o[:300])
    if "/ship" not in o and REMOTE_DIR not in o:
        out("P1|🔴 挂载里看不到 %s ⇒ 不敢往里写 ⇒ SHIP_RC=2" % REMOTE_DIR)
        return 2
    o, _ = r("test -f %s && sha256sum %s | cut -c1-64" % (REMOTE, REMOTE))
    pre_sha = o.split()[0] if o else ""
    if not pre_sha:
        out("P1|🔴 读不到现役脚本（%r）⇒ SHIP_RC=2" % o[:120])
        return 2
    out("P1|现役脚本 sha=%s" % pre_sha[:16])
    o, _ = r("cat %s" % STATE)
    try:
        pre_state = json.loads(o)
    except Exception:  # noqa: BLE001
        out("P1|🔴 状态文件读不到/不是 JSON：%r ⇒ SHIP_RC=2" % o[:160])
        return 2
    pre_files = dict(pre_state.get("files") or {})
    out("P1|部署前状态：gen=%r 文件 %d 个" % (pre_state.get("gen"), len(pre_files)))
    for k in sorted(pre_files)[:8]:
        out("   · %s off=%d" % (k, pre_files[k]))

    # ── P2 备份先行 ────────────────────────────────────────────────────
    # 🔴 备份位已经存在就不许再覆盖：第二次跑本脚本会把「部署前那份」当成备份，回滚点当场失效。
    o, _ = r("test -e %s && echo EXISTS" % BAK_SCRIPT)
    if "EXISTS" in o:
        out("P2|🔴 %s 已存在（这台机已经部署过一轮）⇒ 覆盖它会毁掉回滚点，本脚本停手。"
            "要看部署后的实况跑 `verify_r309_shipper.py`；确实要再换一版就带一个新后缀（如 `python deploy_r309_shipper.py r309c`）。"
            % BAK_SCRIPT)
        return 2
    o, e = r("cp -a %s %s && cp -a %s %s && echo BACKUP_OK" % (REMOTE, BAK_SCRIPT, STATE, BAK_STATE))
    if "BACKUP_OK" not in o:
        out("P2|🔴 备份失败：%s %s ⇒ SHIP_RC=2" % (o[:150], e[:150]))
        return 2
    out("P2|✅ 已备份 %s 与 %s" % (BAK_SCRIPT, BAK_STATE))
    out("P2|回滚方法：cp -a %s %s && cp -a %s %s && docker restart %s"
        % (BAK_SCRIPT, REMOTE, BAK_STATE, STATE, CTR))

    # ── P3 上传 → 逐字对账 → 就位 ──────────────────────────────────────
    sftp = conn.open_sftp()
    sftp.put(str(LOCAL), REMOTE + ".new")
    sftp.close()
    o, _ = r("sha256sum %s.new | cut -c1-64" % REMOTE)
    got_sha = o.split()[0] if o else ""
    if got_sha != local_sha:
        out("P3|🔴 上传后 sha 不一致：远端=%s 本地=%s ⇒ 不 mv、不动现役 ⇒ SHIP_RC=3"
            % (got_sha[:16], local_sha[:16]))
        r("rm -f %s.new" % REMOTE)
        return 3
    o, e = r("mv %s.new %s && chmod 644 %s && echo MOVED" % (REMOTE, REMOTE, REMOTE))
    if "MOVED" not in o:
        out("P3|🔴 就位失败：%s %s ⇒ SHIP_RC=3" % (o[:150], e[:150]))
        return 3
    out("P3|✅ sha 逐字相等并已就位（%s）" % local_sha[:16])

    # ── P4 重启 + 换代位点读回 ─────────────────────────────────────────
    r("docker restart %s" % CTR)
    t0 = time.time()
    boot = ""
    # 🔴 ERE 里裸 `|` 是「或」，字面竖线要写成 `[|]`：上一版把 `BOOT\\|stale_gen` 拼成了一段连续字面量
    #    「BOOT|stale_gen」，永远匹配不到 ⇒ 明明部署成功却判成 P4 红（实测日志里 SM 行都在）。
    while time.time() - t0 < 90:
        o, _ = r("docker logs --since 120s %s 2>&1 | grep -a -E 'BOOT[|]gen=r309|NEW[|]amp_heartbeat|GEN[|]' | tail -12" % CTR)
        if "BOOT|gen=r309" in o:
            boot = o
            break
        time.sleep(6)
    if not boot:
        o2, _ = r("docker logs --tail 25 %s 2>&1" % CTR)
        out("P4|🔴 90 秒内没等到 BOOT|gen=r309，末 25 行日志：\n%s ⇒ SHIP_RC=3" % o2[-1200:])
        return 3
    out("P4|重启后判定行：")
    for line in boot.splitlines():
        out("   " + line[:200])
    bad = [l for l in boot.splitlines() if l.startswith("NEW|amp_heartbeat") and " off=0" in l]
    if bad:
        out("P4|🔴 心跳从 0 起转（会把历史心跳灌进平台）：%s ⇒ SHIP_RC=3" % bad[:2])
        return 3
    if not any(l.startswith("NEW|amp_heartbeat") for l in boot.splitlines()):
        out("P4|⚠ 没看到心跳文件的 NEW 行——可能共享卷里那批文件本轮没被扫到，P5 会给出结论")

    # ── P5 心跳真的在往外转 ───────────────────────────────────────────
    hb = ""
    while time.time() - t0 < 180:
        o, _ = r("docker logs --since 200s %s 2>&1 | grep 'topic=amp.heartbeat' | tail -3" % CTR)
        if "topic=amp.heartbeat" in o:
            hb = o
            break
        time.sleep(8)
    if not hb:
        o2, _ = r("docker logs --tail 30 %s 2>&1" % CTR)
        out("P5|🔴 180 秒内没转到任何一行心跳，末 30 行：\n%s ⇒ SHIP_RC=3" % o2[-1500:])
        return 3
    out("P5|✅ 心跳转发出行了：")
    for line in hb.splitlines():
        out("   " + line[:180])

    # ── P6 access 位点不倒退 ──────────────────────────────────────────
    o, _ = r("cat %s" % STATE)
    post = json.loads(o)
    post_files = dict(post.get("files") or {})
    regressed = {k: (v, post_files.get(k)) for k, v in pre_files.items()
                 if post_files.get(k) is not None and post_files[k] < v}
    if regressed:
        out("P6|🔴 access 位点倒退：%s ⇒ SHIP_RC=3" % list(regressed.items())[:3])
        return 3
    out("P6|✅ access 位点未倒退（%d 个在册文件，其中 %d 个有新推进）"
        % (len(pre_files), sum(1 for k, v in pre_files.items() if post_files.get(k, v) > v)))
    out("P6|状态里现在的心跳条目：%s"
        % {k: post_files[k] for k in sorted(post_files) if k.startswith("amp_heartbeat")})
    out("P6|gen=%r" % post.get("gen"))
    out("SHIP_RC=0")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

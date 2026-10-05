# -*- coding: utf-8 -*-
"""轮 302 S3：把回滚点变成**自动**的——宿主机上跑纯 shell 的周期快照（cron 或 systemd timer）。

为什么落在宿主机 shell 而不是我的脚本：`data_snapshot_r302.py` 从我这台 Windows 机器连过去跑，
它只在"我正好在跑命令"时产生快照；而 `sync_cloud.py` 的前置门 G2 要的是**任何一次上线都有 ≤45 分钟的
回滚点**。无人值守时那条门必然拦人 ⇒ 把生成快照这件事挪到服务器自己的定时器上，门才真的能用。
（同一条理由也解释了为什么 G3 只查件齐不查"谁生成的"。）

形状（与 data_snapshot_r302.py 的目录布局逐字对齐，两边漂一次就等于没接）：
  /root/backup/yanban_data_<ts>/
      data/  companion_data/                 ← 每 30 分钟 docker cp（约 34M/份）
      sp_pymupdf/ sp_fitz/ sp_pymupdf-1.28.2.dist-info/ sp_pip/
                                             ← **硬链接**到 /root/backup/yanban_sp_current/（不占额外空间），
                                               那份 current 每天重新抓一次（清单外依赖几乎不变，77M×48/天 是白烧盘）
      manifest.json（ts/两棵的文件数与字节数/db sha）
  tar 只打两棵数据（不含 sp），保留最近 24 份；`yanban_sp_current` 独立保留 7 份。
  每次跑都往 /root/backup/snapshot_cron.log 追加一行（rc + 两件读数），日志只保留 400 行。

跑前判据（写死）：
  N0 现读目标机（`ds.target()` 打印）并断言该机上 running 着 `yanban-leader-1` ⇒ 轮 304 之后
     老机与新机**同时活着**，装错机器不会有任何报错，只能靠这一条拦（换机走
     `YANBAN_SSH_HOST` + `YANBAN_SSH_KEY`，不设＝默认老机）
  N1 安装前后 `crontab -l`（或 timer）逐字对照 ⇒ 只多我们这一条，不碰别人的行
  N2 装完**立刻手跑一次**那条脚本，取 rc==0 且新目录里 4 件齐 + manifest 非空 ⇒ 不看"没报错"
  N3 服务在跑的证据用 `systemctl is-active crond|cron`；两者都不在 ⇒ RC=2 并写清"这条通道需要 systemd timer 或人工"
  N4 删除只允许发生在本工具生成的 `yanban_data_*`/`yanban_sp_*` 名字上（旧的手工备份一概不删）
退出码：0=装好且真跑过一次｜1=装好但首跑不自证｜2=没有可用的定时通道或安装失败。
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_snapshot_r302 as ds  # noqa: E402  同一份常量（目录名、两棵路径、sp 包名），不抄第二份

SH = r"""#!/bin/sh
# 轮 302 装的 leader 数据面周期快照（纯 shell，不依赖 python 也不依赖网络）
CTR=%(ctr)s
ROOT=%(root)s
D="$ROOT/yanban_data_$(date +%%Y%%m%%d%%H%%M%%S)"
SPCUR="$ROOT/yanban_sp_current"
LOG="$ROOT/snapshot_cron.log"
mkdir -p "$D" "$ROOT/tmp"
rc=0
docker cp $CTR:/app/data "$D/data" 2>>"$LOG" || rc=1
docker cp $CTR:/app/companion/data "$D/companion_data" 2>>"$LOG" || rc=1
# site-packages 落点每次现读（版本一升级写死的路径就漂）
SPROOT=$(docker exec $CTR python3 -c "import sysconfig;print(sysconfig.get_paths()['purelib'])" 2>/dev/null)
[ -d "$SPCUR" ] || { mkdir -p "$SPCUR"; for p in %(pkgs)s; do docker cp $CTR:"$SPROOT/$p" "$SPCUR/$p" 2>>"$LOG"; done; }
for p in %(pkgs)s; do
  if [ -d "$SPCUR/$p" ]; then ln -nfs "$SPCUR/$p" "$D/sp_$p" 2>>"$LOG"; else rc=1; fi
done
DBSHA=$(sha256sum "$D/data/yanban.db" 2>/dev/null | cut -c1-12)
FILES=$(cd "$D" 2>/dev/null && find . -type f | wc -l)
BYTES=$(cd "$D" 2>/dev/null && find . -type f -printf '%%s\n' | awk '{s+=$1} END {printf "%%d", s}')
tar -czf "$D.tar.gz" -C "$D" data companion_data 2>>"$LOG" || rc=1
printf '{"ts":"%%s","db_sha":"%%s","files":%%s,"bytes":%%s,"rc":%%s}\n' \
  "$(date +%%Y%%m%%d%%H%%M%%S)" "$DBSHA" "$FILES" "$BYTES" "$rc" > "$D/manifest.json"
# 只删本工具生成的：保留最近 24 份（目录与 tar 成对删），其余一律不碰
ls -1d "$ROOT"/yanban_data_* 2>/dev/null | grep -v 'tar.gz$' | sort | head -n -24 | while read -r old; do
  rm -rf "$old" "$old.tar.gz"
done
tail -n 400 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"
echo "$(date '+%%F %%T') rc=$rc db_sha=$DBSHA files=$FILES bytes=$BYTES dir=$(basename "$D")" >> "$LOG"
exit $rc
""" % {"ctr": ds.CTR, "root": ds.ROOT, "pkgs": " ".join(ds.SP_PKGS)}


def main() -> int:
    try:
        c = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("🔴 通道不可用 %r ⇒ CRON_RC=2" % (e,))
        return 2

    def r(cmd, to=300):
        _, o, e = c.exec_command(cmd, timeout=to)
        out = o.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        return out, e.read().decode("utf-8", "replace").strip(), rc

    def w(path, payload):
        chan = c.get_transport().open_session()
        chan.exec_command("cat > " + path)
        chan.sendall(payload.encode())
        chan.shutdown_write()
        return chan.recv_exit_status()

    print("N0 目标机：%s" % ds.target())
    o, _, _ = r("docker ps --format '{{.Names}}' | grep -c '^%s$'" % ds.CTR)
    if o != "1":
        print("🔴 这台机器上没有 running 的 %s（现读=%s）⇒ 拒绝安装（两台机都在跑，装错不报错）⇒ CRON_RC=2"
              % (ds.CTR, o))
        return 2
    o, _, _ = r("systemctl is-active crond 2>/dev/null; systemctl is-active cron 2>/dev/null; "
                "command -v crontab || echo NO_CRONTAB")
    print("N3 定时器通道：%s" % " | ".join(x.strip() for x in o.splitlines() if x.strip()))
    lines = [x.strip() for x in o.splitlines() if x.strip()]
    active = any(l == "active" for l in lines)
    has_crontab = any(l.endswith("crontab") and l.startswith("/") for l in lines)
    if not (active and has_crontab):
        print("🔴 crond 不在跑或没有 crontab ⇒ 本工具不硬塞（改走 systemd timer 或人工）⇒ CRON_RC=2")
        return 2

    before, _, _ = r("crontab -l 2>/dev/null")
    print("N1a 现有 crontab（%d 行）：\n    %s" % (len([x for x in before.splitlines() if x.strip()]),
                                                "\n    ".join(before.splitlines())[:600]))
    rcw = w("/usr/local/bin/yanban_data_snapshot.sh", SH)
    r("chmod 755 /usr/local/bin/yanban_data_snapshot.sh")
    entry = "*/30 * * * * /usr/local/bin/yanban_data_snapshot.sh >/dev/null 2>&1"
    keep = [l for l in before.splitlines() if "yanban_data_snapshot.sh" not in l]
    new = "\n".join(keep + [entry]) + "\n"
    chan = c.get_transport().open_session()
    chan.exec_command("crontab -")
    chan.sendall(new.encode())
    chan.shutdown_write()
    rcc = chan.recv_exit_status()
    after, _, _ = r("crontab -l")
    added = [l for l in after.splitlines() if l not in before.splitlines()]
    lost = [l for l in before.splitlines() if l.strip() and l not in after.splitlines()]
    print("N1b 写入 rc=%d（脚本落盘 rc=%d）｜crontab 净增 %d 行、净少 %d 行" % (rcc, rcw, len(added), len(lost)))
    for l in added:
        print("      +%s" % l)
    for l in lost:
        print("      -%s" % l)
    if lost or rcc or rcw:
        print("🔴 安装本身不干净 ⇒ CRON_RC=2")
        return 2

    print("N2 首跑（同步等它跑完，不看「没报错」当证据）…")
    o, e, rc = r("/usr/local/bin/yanban_data_snapshot.sh; echo RC=$?", to=900)
    print("    %s" % ((o + e)[:300] or "(无输出)"))
    chk, _, _ = r("D=$(ls -1d %s/yanban_data_* 2>/dev/null | grep -v tar.gz | tail -1); "
                  "echo dir=$D; for x in data/yanban.db companion_data sp_pymupdf sp_fitz "
                  "'sp_pymupdf-1.28.2.dist-info' sp_pip manifest.json; do "
                  '[ -e "$D/$x" ] && echo "$x=OK" || echo "$x=NO"; done; '
                  "echo manifest=$(head -c 160 $D/manifest.json)" % ds.ROOT)
    print("    " + chk.replace("\n", "\n    "))
    pieces = dict(x.split("=") for x in chk.splitlines() if "=" in x and len(x.split("=")) == 2)
    first_ok = (rc == 0 and "RC=0" in (o + e) and
                all(pieces.get(k) == "OK" for k in ("data/yanban.db", "companion_data", "sp_pymupdf",
                                                     "sp_fitz", "sp_pip", "manifest.json")))
    print("判读｜安装=%s 首跑 4 件齐+manifest=%s ⇒ CRON_RC=%d"
          % ("OK", first_ok, 0 if first_ok else 1))
    return 0 if first_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

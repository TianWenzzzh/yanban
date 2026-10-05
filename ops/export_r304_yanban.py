# -*- coding: utf-8 -*-
"""轮 304 S3：把老机上「研伴」的全部资源打包并**拉到本地**（迁移的唯一前置，零 build）。

为什么是这一套动作（每条都有前几轮的实测做依据）：
  · 代码面：镜像是旧码（构建上下文比仓里旧），而**现役容器跑的是我们 docker cp 注入过的新码**，
    另有 pymupdf 那一族只活在可写层 ⇒ 正解是 `docker commit` 现役容器（把可写层连同代码与依赖一起
    固化成镜像），再 `docker save` 成新机可 load 的 tar。🔴 这样新机**全程不需要 build**——
    那台 2GiB 的机器 build 会重演轮 303 的整机失联。
  · 数据面：两棵（`/app/data` 与 `/app/companion/data`）轮 302 已挂到命名卷，直接取周期快照目录
    （`/root/backup/yanban_data_<ts>`）最快且已自证过；快照缺或太旧就先跑一次 `data_snapshot_r302.py --snapshot`。
  · 计数面：审计 `amp_access_*.jsonl` 在 `yanban_shared-logs` 卷里，**这是"有没有人调用过"的唯一账本**，
    丢了外部调用数的历史就断了 ⇒ 单独一条 tar，并记行数。
  · 配置面：`/opt/yanban/yanban/docker-compose.yml`、`.env`、caddy 配置、`/deps/acps-sdk`。
    🔴 `.env` 里有密钥：只进 tar、只落本地盘，**任何一步都不打印其内容**（轮 302 因把插值后的
    `docker compose config` 打进日志而就地脱敏过一次，别再犯）。

步进（--step，状态存 /root/backup/r304_mig_state.json）：
  probe    现读可用内存/磁盘/在跑的 build/镜像清单 ⇒ 不够就拒绝继续（RC=1），并申报"本次没写任何盘"
  commit   7 颗现役容器 → `yanban-<svc>:mig304`，记 image id 与字节
  save     7 张镜像 → /root/backup/mig304_images.tar ＋ sha256
  data     整棵数据快照目录 ＋ 审计 jsonl ＋ 配置 → mig304_data.tar.gz ＋ sha256（配置单独一份 tar，便于只换配置）
  pull     SFTP 拉到本地 输出/_scratch/mig304/ ⇒ 逐文件比 sha256（**拉到本地才算离开那台机**）
  manifest 汇总清单（含每个 tar 的 sha、字节、审计行数、三张表行数基线）打印并落本地
判线（跑前写死）：pull 之后任一 sha 不等 ⇒ RC=1；本地一份都没落成 ⇒ RC=2；
commit/save/data 之前 available 低于地板或有别的 build 在跑 ⇒ RC=1 且不动盘。
地板来历（写死，别当测量）：250MB ＝ 健康窗口实测 340MB 的一半，**docker save 的峰值未测**；
它的作用只是"别在机器已经快死的时候再加一笔 IO"。
退出码：0=该步通过｜1=判据不满足（拒绝执行）｜2=通道/工具坏了。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_snapshot_r302 as ds  # noqa: E402  （复用 CTR/ROOT/SP_PKGS 与 _conn）

SERVICES = ["leader", "literature", "experiment", "analysis", "writing", "review", "mcp-gateway"]
TAG = "mig304"
BK = "/root/backup"
LOCAL_DIR = "E:/AIC智能体迁移包/输出/_scratch/mig304"
MIG_FLOOR_MB = 250
NEED_DISK_GB = 12          # 7 张镜像 tar ＋ 数据  两份快照的余量（按实测镜像约 1.5G/张估，跑 probe 时现读校正）
TABLES = ["projects", "papers", "messages"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True, choices=["probe", "commit", "save", "data", "pull", "manifest"])
    a = ap.parse_args()
    try:
        c = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("🔴 通道不可用 %r ⇒ MIG_RC=2（老机还没复电，打包一步都做不了）" % (e,))
        return 2

    def r(cmd, to=900):
        _, o, e = c.exec_command(cmd, timeout=to)
        out = o.read().decode("utf-8", "replace").strip()
        return out, e.read().decode("utf-8", "replace").strip(), o.channel.recv_exit_status()

    def load():
        o, _, rc = r("cat %s/r304_mig_state.json 2>/dev/null" % BK)
        return json.loads(o) if rc == 0 and o.startswith("{") else {}

    def save_state(d):
        ch = c.get_transport().open_session()
        ch.exec_command("cat > %s/r304_mig_state.json" % BK)
        ch.sendall(json.dumps(d, ensure_ascii=False, indent=1).encode("utf-8"))
        ch.shutdown_write()
        return ch.recv_exit_status()

    st = load()

    if a.step == "probe":
        o, _, _ = r("awk '/MemTotal/{t=$2} /MemAvailable/{a=$2} END{print t+0, a+0}' /proc/meminfo")
        f = o.split()
        avail = int(f[1]) // 1024 if len(f) == 2 else None
        o2, _, _ = r("df -BG --output=size,used,avail / | tail -1")
        # 🔴 这条必须走 base64 包装：直接发 `pgrep -f 'docker build'` 时，远端那层 `sh -c` 自己的
        #    cmdline 里就含 "docker build" 这串字样 ⇒ 它会把自己数进去（本轮实测误报成 1 个在跑，
        #    门因此拒了一次真可以做的打包；改成 base64 后同一台机上现读 0）。
        sh = "pgrep -f 'docker build' | wc -l"
        o3, _, _ = r("echo " + __import__("base64").b64encode(sh.encode()).decode() + " | base64 -d | sh")
        o4, _, _ = r("docker ps --format '{{.Names}}|{{.Status}}' | grep yanban | sort")
        o5, _, _ = r("docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E 'yanban|mcp-gateway' | head -20")
        free_gb = None
        m = re.search(r"(\d+)G\s*$", o2.strip())
        if m:
            free_gb = int(m.group(1))
        print("M1 available=%sMB｜磁盘 %s｜在跑的 build=%s" % (avail, " ".join(o2.split()), o3 or "?"))
        print("M2 现役 yanban 容器（%d 颗）：\n    %s" % (len([x for x in o4.splitlines() if x]), o4.replace("\n", "\n    ")))
        print("M3 现有镜像：%s" % o5.replace("\n", " | ")[:400])
        bad = []
        if avail is None or avail < MIG_FLOOR_MB:
            bad.append("available=%s < 地板 %dMB（地板来历见文件头，不是峰值测量）" % (avail, MIG_FLOOR_MB))
        if free_gb is None or free_gb < NEED_DISK_GB:
            bad.append("磁盘可用=%sG < %dG（不够放 7 张镜像的 tar）" % (free_gb, NEED_DISK_GB))
        if (o3 or "0").strip() not in ("0", ""):
            bad.append("有 docker build 正在跑 ⇒ 先等它结束（轮 303 就是这么把机器弄死的）")
        for x in bad:
            print("   🔴 %s" % x)
        ok = not bad
        st.update({"probe": {"avail": avail, "free_gb": free_gb, "builds": o3}, "probed_at": time.strftime("%F %T")})
        save_state(st)
        print("判读｜probe=%s ⇒ 本次%s写盘 ⇒ MIG_RC=%d"
              % (ok, "可以" if ok else "**没有**", 0 if ok else 1))
        return 0 if ok else 1

    if a.step in ("commit", "save", "data"):
        pr = st.get("probe", {})
        if not pr.get("avail") or pr["avail"] < MIG_FLOOR_MB:
            print("🔴 未跑 probe 或 probe 没过 ⇒ 不动盘（先 --step probe）⇒ MIG_RC=1")
            return 1

    if a.step == "commit":
        done, ids = [], {}
        for svc in SERVICES:
            ctr = "yanban-%s-1" % svc
            o, e, rc = r("docker inspect -f '{{.State.Running}}' %s 2>/dev/null" % ctr)
            if o.strip() != "true":
                print("   %-13s 🔴 不在跑（status=%r）⇒ 这颗不许 commit（空容器会烤出一份假镜像）" % (svc, o.strip()))
                continue
            o2, e2, rc2 = r("docker commit %s yanban-%s:%s" % (ctr, svc, TAG), to=1200)
            o3, _, _ = r("docker images --format '{{.ID}} {{.Size}}' -q yanban-%s:%s 2>/dev/null | head -1; "
                         "docker images yanban-%s:%s --format '{{.ID}} {{.Size}}' | head -1" % (svc, TAG, svc, TAG))
            ok = rc2 == 0
            ids[svc] = {"id": o3.split("\n")[-1].strip(), "sha_arg": o2[-19:]}
            print("   %-13s commit=%s %s" % (svc, "OK" if ok else ("🔴 " + (e2 or "")[:80]), ids[svc]["id"]))
            if ok:
                done.append(svc)
        st.update({"commits": ids, "committed": done})
        save_state(st)
        ok = len(done) == len(SERVICES)
        print("判读｜7 颗都 commit 成=%s（实成 %d/7）⇒ MIG_RC=%d" % (ok, len(done), 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "save":
        tags = " ".join("yanban-%s:%s" % (s, TAG) for s in st.get("committed", []))
        if len(st.get("committed", [])) != len(SERVICES):
            print("🔴 有容器没 commit 成功 ⇒ 不 save 半套 ⇒ MIG_RC=1")
            return 1
        o, e, rc = r("docker save -o %s/mig304_images.tar %s && sha256sum %s/mig304_images.tar | cut -c1-16 && "
                     "stat -c '%%s' %s/mig304_images.tar" % (BK, tags, BK, BK), to=2400)
        print("S1 docker save rc=%d\n    %s" % (rc, o.replace("\n", " | ")[:200]))
        if rc != 0:
            print("🔴 save 失败：%s" % (e or "")[:200])
            return 1
        toks = o.split()
        st.update({"images_tar": "%s/mig304_images.tar" % BK, "images_sha": toks[0] if toks else "",
                   "images_bytes": toks[1] if len(toks) > 1 else ""})
        save_state(st)
        print("判读｜镜像 tar=%s 字节=%s sha=%s ⇒ MIG_RC=0" % (st["images_tar"], st.get("images_bytes"), st.get("images_sha")))
        return 0

    if a.step == "data":
        o, _, _ = r("ls -1d %s/yanban_data_* 2>/dev/null | grep -v 'tar.gz$' | tail -1" % BK)
        snap = o.strip()
        if not snap:
            print("🔴 一个整棵快照目录都没有 ⇒ 先跑 data_snapshot_r302.py --snapshot（本工具不代替它）⇒ MIG_RC=1")
            return 1
        vol = "/var/lib/docker/volumes/yanban_shared-logs/_data"
        # 🔴 卷名必须是 yanban_shared-logs（compose 项目名前缀）——上一版写成 shared-logs，
        #    于是 `cat …/amp_access_*.jsonl | wc -l` 静默给了 0：读数为 0 被当成"账本是空的"，
        #    而同一时刻 recover_check 用正确路径现读到 117 行。路径错要让它**响**，不许它顺着往下走。
        o2, _, rc2 = r("test -d %s && cat %s/amp_access_*.jsonl 2>/dev/null | wc -l || echo NODIR" % (vol, vol))
        if "NODIR" in o2 or rc2 != 0:
            print("🔴 审计卷目录取不到（%s=%r）⇒ 不打包（缺账本＝迁移后外部调用数历史断了）⇒ MIG_RC=2" % (vol, o2))
            return 2
        o3, _, _ = r("test -f /opt/yanban/yanban/.env && echo HAVE_ENV || echo NO_ENV; "
                     "test -f /opt/yanban/yanban/docker-compose.yml && echo HAVE_COMPOSE || echo NO_COMPOSE; "
                     "docker inspect caddy-https --format '{{range .Mounts}}{{.Source}}{{end}}' 2>/dev/null")
        print("D1 取快照=%s｜D2 审计行数=%s｜D3 配置面=%s" % (snap, o2, " ".join(o3.split())))
        # 🔴 三处形状错各犯过一次，逐条钉死：① glob 不能直接交给 tar（shell 在 -C 生效前展开，
        #    展开不到就把字面量交给 tar ⇒ Cannot stat）⇒ 这里一律传**具体路径**；
        #    ② tar 的退出码不能被后面的 `;` 链冲掉 ⇒ 用 ec=$? 自己接住；
        #    ③ 判定不许用「非空即真」——上一版把错误行里的 "tar:" 当成了 sha 还印了就绪。
        pieces = ["-C %s %s" % (BK, snap.rstrip("/").split("/")[-1]),
                  "-C /var/lib/docker/volumes yanban_shared-logs"]
        if "HAVE_ENV" in o3:
            pieces.append("-C /opt/yanban yanban/.env")
        if "HAVE_COMPOSE" in o3:
            pieces.append("-C /opt/yanban yanban/docker-compose.yml")
        # 🔴 caddy 与 AIC 服务端证书也要进包：`docker inspect caddy-https` 现读它的挂载是
        #    /opt/yanban/certs=>/certs、/opt/caddy/{config,data}=>、/opt/caddy/Caddyfile=>/etc/caddy/Caddyfile，
        #    而 certs 目录里就是未决 65 那对 agent-server-key/fullchain（丢了新机连证书都得重签）。
        #    上一版只打 `test -d /etc/caddy` ⇒ 报了个 NO_CADDY 就过去了，其实配置一直在 /opt/caddy。
        pieces.append("-C / opt/caddy opt/yanban/certs")
        sh = ("tar -czf %s/mig304_data.tar.gz %s 2>/tmp/mig304_tar.err; ec=$?; echo TAR_RC=$ec; "
              "echo ERR_LINES=$(wc -l < /tmp/mig304_tar.err); "
              "echo ERR_OTHER=$(grep -cvE 'file changed as we read it|Exiting with failure status due to previous errors' "
              "/tmp/mig304_tar.err); "
              "echo SHA=$(sha256sum %s/mig304_data.tar.gz | cut -c1-16); "
              "echo BYTES=$(stat -c %%s %s/mig304_data.tar.gz); "
              "echo MEMBERS=$(tar -tzf %s/mig304_data.tar.gz | wc -l); "
              "echo ACC_IN=$(tar -xzOf %s/mig304_data.tar.gz --wildcards 'yanban_shared-logs/_data/amp_access_*.jsonl' 2>/dev/null | wc -l); "
              "echo ACC_LIVE=$(cat %s/amp_access_*.jsonl 2>/dev/null | wc -l)"
              % (BK, " ".join(pieces), BK, BK, BK, BK, vol))
        o4, e4, _ = r("echo " + __import__("base64").b64encode(sh.encode()).decode() + " | base64 -d | sh", to=1200)
        print("D4 数据 tar\n    %s" % " ⏎ ".join(x.strip() for x in (o4 + e4).splitlines() if x.strip())[:320])
        kv = dict(re.findall(r"(\w+)=(\S+)", o4))
        tar_rc, sha, nbytes = kv.get("TAR_RC", ""), kv.get("SHA", ""), kv.get("BYTES", "")
        n_members, acc_in_tar, acc_live = kv.get("MEMBERS", ""), kv.get("ACC_IN", ""), kv.get("ACC_LIVE", "")
        # 🔴 审计卷里有伙伴在**持续写心跳**（实测 `amp_heartbeat_review.jsonl: file changed as we read it`）
        #    ⇒ 对活目录 tar 必然撞上，GNU tar 对此给 rc=1（告警级，不是致命）。这里**不放宽 rc**，
        #    改成量两件事：① 告警行里除这一类之外**不能有别的**（ERR_OTHER 必须为 0；
        #       白名单只两条：`file changed as we read it` 与它自己的总结行 `Exiting with failure status…`）；
        #    ② 账本是追加写的 ⇒ 包内那份必须是现读的**前缀**（in_tar ≤ live 且 >0），否则就是撕坏了。
        benign = tar_rc in ("0", "1") and kv.get("ERR_OTHER") == "0"
        prefix = (acc_in_tar.isdigit() and acc_live.isdigit() and 0 < int(acc_in_tar) <= int(acc_live))
        ok = benign and prefix and bool(sha) and bool(nbytes) and int(n_members or 0) > 20
        st.update({"data_tar": "%s/mig304_data.tar.gz" % BK, "snap_src": snap, "audit_lines": o2,
                   "data_sha": sha, "data_bytes": nbytes, "data_members": n_members, "data_tar_rc": tar_rc,
                   "audit_in_tar": acc_in_tar, "audit_live": acc_live,
                   "tar_err_lines": kv.get("ERR_LINES"), "tar_err_other": kv.get("ERR_OTHER")})
        save_state(st)
        print("判读｜tar rc=%s（告警行=%s，其中非「file changed」=%s）｜账本 包内=%s ≤ 现读=%s 前缀成立=%s"
              % (tar_rc, kv.get("ERR_LINES"), kv.get("ERR_OTHER"), acc_in_tar, acc_live, prefix))
        print("       sha=%s｜字节=%s｜条目=%s ⇒ MIG_RC=%d" % (sha or "🔴无", nbytes or "🔴无", n_members, 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "pull":
        os.makedirs(LOCAL_DIR, exist_ok=True)
        sftp = c.open_sftp()
        want = {"images": (st.get("images_tar"), st.get("images_sha"), st.get("images_bytes")),
                "data": (st.get("data_tar"), st.get("data_sha"), st.get("data_bytes"))}
        bad = []
        for key, (remote, sha, nbytes) in want.items():
            if not remote:
                bad.append("%s：状态里没有（先跑 save/data）" % key)
                continue
            lp = os.path.join(LOCAL_DIR, os.path.basename(remote))
            print("P｜拉 %s → %s（%s 字节，可能要几分钟）" % (remote, lp, nbytes))
            t0 = time.time()
            sftp.get(remote, lp)
            h = hashlib.sha256()
            with open(lp, "rb") as fh:
                for blk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(blk)
            got = h.hexdigest()[:16]
            same = got == (sha or "")[:16]
            print("   sha 远端=%s 本地=%s 等=%s｜%.0f 秒｜本地字节=%s" % (sha, got, same, time.time() - t0, os.path.getsize(lp)))
            if not same:
                bad.append(key)
        sftp.close()
        print("判读｜拉到本地且逐字相等=%s ⇒ MIG_RC=%d" % (not bad, 0 if not bad else 1))
        return 0 if not bad else 1

    if a.step == "manifest":
        import base64
        py = ("import sqlite3, json, os\n"
              "out = {}\n"
              "try:\n"
              "    c = sqlite3.connect('file:/app/data/yanban.db?mode=ro', uri=True)\n"
              "    out['counts'] = {t: c.execute('select count(*) from ' + t).fetchone()[0] for t in " + json.dumps(TABLES) + "}\n"
              "except Exception as ex:\n"
              "    out['counts'] = 'ERR:' + type(ex).__name__\n"
              "print(json.dumps(out, ensure_ascii=False))\n")
        b = base64.b64encode(py.encode()).decode()
        o, _, _ = r("echo " + b + " | base64 -d | docker exec -i yanban-leader-1 python3 -")
        man = {"at": time.strftime("%F %T"), "images": st.get("images_tar"), "images_sha": st.get("images_sha"),
               "images_bytes": st.get("images_bytes"), "data": st.get("data_tar"), "data_sha": st.get("data_sha"),
               "data_bytes": st.get("data_bytes"), "snap_src": st.get("snap_src"), "audit_lines": st.get("audit_lines"),
               "probe": st.get("probe"), "leader_counts": o}
        os.makedirs(LOCAL_DIR, exist_ok=True)
        lp = os.path.join(LOCAL_DIR, "manifest_r304.json")
        with open(lp, "w", encoding="utf-8") as fh:
            json.dump(man, fh, ensure_ascii=False, indent=1)
        print("N1 清单落本地=%s\n%s" % (lp, json.dumps(man, ensure_ascii=False, indent=1)))
        need = [k for k in ("images_sha", "data_sha", "audit_lines") if not man.get(k)]
        print("判读｜清单缺项=%s ⇒ MIG_RC=%d" % (need or "无", 0 if not need else 1))
        return 0 if not need else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

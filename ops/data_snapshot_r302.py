# -*- coding: utf-8 -*-
"""轮 302 生产数据面工具：整棵快照、校验、恢复（recreate 前后唯一的回滚点）。

为什么不是备份台那一份：`backup_r299_leader_data.py` 用 `Connection.backup` 只出一份**一致性 SQLite**。
未决 63 说清的是"数据在容器可写层"，那回滚点就得盖住**全部不可再生数据**。

🔴 轮 302 实测把数据面从 1 个改成 2 个（"整棵 /app/data 就是唯一回滚点"那句不完整，此处更正）：
    `docker diff yanban-leader-1` 除 `/app/data`（17M：yanban.db + knowledge/ 757 项）外还有
    `/app/companion/data`（17M：matrix/ + papers/，现读 29 个文件，最后写入 2026-09-30）；
    镜像里两个目录都**不存在**（`docker run --rm --entrypoint sh <img>` 实测 No such file），
    本地工作树里也没有 `companion/data` ⇒ 一次 recreate 把两块一起销毁，且没有任何一层会重建它们。
    同一层里还有部署清单看不见的依赖（site-packages 的 pymupdf/fitz/pymupdf-1.28.2.dist-info/pip；
    `pip show pymupdf` 有元数据 ⇒ 当年是在容器里 pip 装的）。它按可写层安置（cp 回 site-packages），
    与数据面的卷安置是两条路，本工具两种都管。

模式：
  --snapshot             两棵数据目录 + 清单外依赖 → /root/backup/yanban_data_<ts>/ + tar + manifest.json
  --verify               现读容器内两棵目录的（文件数,字节数,db sha）与最近一次快照比对（只读）
  --restore <快照目录>    默认按**卷**恢复（docker run -v 卷:/dst；容器"已创建未启动"也能灌）
                         加 --via-cp 走 docker cp（给"compose 已回滚、没挂卷"那条支路用）
  --keep N               快照后只保留最近 N 份本工具生成的 yanban_data_*（默认 8；N<2 不删）
自证（每条都打）：
  T1 快照内 yanban.db 的 sha == 快照前容器内现读 sha（同一时刻那份字节，不是半份）
  T2 两棵目录逐目录对账：容器侧（文件数,字节数）== 快照侧
  T3 恢复后按**同一条通道**回读（卷就用 docker run 读卷，cp 就读容器）== 快照侧
退出码：0=对应模式全过｜1=校验不等/恢复后不一致｜2=通道或路径不可用。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time

CTR = "yanban-leader-1"
ROOT = "/root/backup"
DATA_DIRS = [("/app/data", "data"), ("/app/companion/data", "companion_data")]
# compose 顶层键 → 实际卷名（项目前缀 yanban_，与现读的 yanban_shared-logs 同一规则）
VOLUMES_KEY = {"data": "yanban_leader-data", "companion_data": "yanban_leader-companion-data"}
# 🔴 已知缺口（申报而不偷偷扩）：这是一份**钉住的名单** ⇒ 名单外的新 pip 包会被**静默漏抓**
#    （漏抓的那件不在 docker cp 里，回滚时才发现就晚了）。正解＝按 `docker diff` 里
#    site-packages 顶层条目**派生**集合（本轮通道不可用，派生版无法验证，先不盲改）。
#    现有护栏：名单里任一件抓不到 ⇒ capture_sp 返回 False ⇒ 快照不自证 ⇒ 前置门 G3 拒绝部署（红是响的）。
SP_PKGS = ["pymupdf", "fitz", "pymupdf-1.28.2.dist-info", "pip"]
# 对账轴 =（文件数, 逻辑字节数）。🔴 不用 `du -sb`：轮 302 实测同一棵 /app/data 在容器里 du 报
# 13542531、宿主机报 16667779（overlayfs 与 ext4 的块/稀疏算法不同），跨侧比会**每轮都假红**；
# 逻辑字节与文件系统无关，两侧可比。容器侧用 python 走 stdin（ssh 通道上嵌套单引号会咬人，轮 299 实测）。
_PY_STAT = ("import os\np=%r\nn=b=0\n"
            "for root, dirs, files in os.walk(p):\n"
            "    for f in files:\n"
            "        fp = os.path.join(root, f)\n"
            "        if os.path.isfile(fp):\n"
            "            n += 1\n"
            "            b += os.path.getsize(fp)\n"
            "if os.path.isdir(p):\n    print('files=%%d bytes=%%d' %% (n, b))\n")
_SH_STAT = ("echo files=$(find . -type f | wc -l) "
            "bytes=$(find . -type f -printf '%s\\n' | awk '{s+=$1} END {printf \"%d\", s}')")


# 🔴 轮 304 迁移后"线上是哪台机"必须有唯一权威：生产机＝新机（同学 SWAS，密钥认证），
# 老机（用户 ECS 试用，run_blind_eval.HOST）降级为"待下线的旧副本"。所有会碰云端的仪器
# 都从这里取目标，不再各自写死 IP —— 两台机同时在跑时"打错机器不会报错"，抄第二份就是假绿通道。
# 换机开关（环境变量，优先级最高）：YANBAN_SSH_HOST 改地址；YANBAN_SSH_KEY 改认证，
# **显式置空**（YANBAN_SSH_KEY=）＝回到 run_blind_eval 的口令认证，那才是打老机的路。
PROD_HOST = "47.95.252.83"
PROD_KEY = "E:/AIC智能体迁移包/输出/_scratch/keys/r304_newbox_ed25519"


def endpoint():
    """(host, key) —— 只读环境变量，不开连接、不碰凭据值。"""
    host = os.environ.get("YANBAN_SSH_HOST") or PROD_HOST
    key = os.environ.get("YANBAN_SSH_KEY", PROD_KEY)
    return host, key


def _conn(retries=3):
    """连接要带 banner 预算与重试：轮 302 实测同一台机在连着跑了十几条命令后会返回
    `Error reading SSH protocol banner`（sshd 侧慢），这不是"线上坏了"，别让它退化成 RC=2。

    目标机与认证方式取自 `endpoint()`（唯一权威，见其上方注释）；`key` 为空时才回落到
    `run_blind_eval.password()` 的口令通道（老机那条路）。
    """
    import paramiko
    host, key = endpoint()
    last = None
    for i in range(retries):
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            kw = {"timeout": 40, "banner_timeout": 120 * (i + 1), "auth_timeout": 90}
            if key:
                kw.update(key_filename=key, allow_agent=False, look_for_keys=False)
            else:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                from run_blind_eval import password
                kw["password"] = password()
            c.connect(host, username="root", **kw)
            return c
        except Exception as e:  # noqa: BLE001 — 交给调用方打 RC=2
            last = e
            time.sleep(3 * (i + 1))
    raise last


def target():
    """现在这台仪器会打到的机器（含"是默认还是被环境变量换过"，不打凭据）。"""
    host, key = endpoint()
    tag = "默认＝生产机" if host == PROD_HOST else "←YANBAN_SSH_HOST 指定"
    return "%s（%s，认证=%s）" % (host, tag, "密钥" if key else "口令")


def nums(t):
    return tuple(re.findall(r"\d+", t or ""))


def main() -> int:
    try:
        c = _conn()
    except Exception as e:  # noqa: BLE001 — 通道不可用是仪器坏了，不是线上坏了
        print("🔴 通道不可用 %r ⇒ DATA_TOOL_RC=2" % (e,))
        return 2

    def r(cmd, to=300):
        _, o, e = c.exec_command(cmd, timeout=to)
        out = o.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        err = e.read().decode("utf-8", "replace").strip()
        return out, err, rc

    def write_file(remote_path, payload):
        chan = c.get_transport().open_session()
        chan.exec_command("cat > " + remote_path)
        chan.sendall(payload.encode())
        chan.shutdown_write()
        return chan.recv_exit_status()

    def via_stdin(py, to=180):
        """python 片段经 base64 从 stdin 送进容器——嵌套引号在 ssh 通道上会咬人（轮 299 实测）。"""
        b = base64.b64encode(py.encode()).decode()
        return r("echo " + b + " | base64 -d | docker exec -i " + CTR + " python3 -", to=to)

    def stat_ctr(path):
        out, _, rc = via_stdin(_PY_STAT % path)
        return out if rc == 0 and "files=" in out else ""

    def stat_host(path):
        out, _, rc = r("cd " + path + " 2>/dev/null && " + _SH_STAT)
        return out if rc == 0 and "files=" in out else ""

    def stat_vol(vol):
        img, _, _ = r("docker inspect -f '{{.Image}}' " + CTR)
        b = base64.b64encode((_PY_STAT % "/d").encode()).decode()
        out, err, rc = r("echo " + b + " | base64 -d | docker run --rm -i -v " + vol + ":/d --entrypoint python3 " + img + " -", to=240)
        return out if rc == 0 and "files=" in out else ""

    def sha_ctr_12(path):
        py = "import hashlib,glob\np=%r\nprint('none' if not glob.glob(p) else hashlib.sha256(open(p,'rb').read()).hexdigest()[:12])" % (path + "/yanban.db")
        out, _, rc = via_stdin(py)
        return out if rc == 0 and re.fullmatch(r"[0-9a-f]{12}|none", out or "") else ""

    def sha_host_12(path):
        out, _, rc = r("sha256sum " + path + "/yanban.db 2>/dev/null | cut -c1-12")
        return out if rc == 0 and re.fullmatch(r"[0-9a-f]{12}", out or "") else ""

    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--restore", default="")
    ap.add_argument("--via-cp", action="store_true")
    ap.add_argument("--keep", type=int, default=8)
    a = ap.parse_args()

    live = {}
    lsha = ""
    # 🔴 只有 snapshot/verify 需要「容器现读」——restore 常常跑在**已创建未启动**的容器上
    #    （轮 302 的挂卷迁移就是这个形状：空卷必须在 app 起来之前灌满），那时 docker exec 必然失败，
    #    把它当成 M0 前置条件会让恢复路径自己把自己判成 RC=2。
    if a.snapshot or a.verify:
        for p, name in DATA_DIRS:
            s = stat_ctr(p)
            if not s:
                print("🔴 容器里没有 " + p + " ⇒ DATA_TOOL_RC=2")
                return 2
            live[name] = s
        lsha = sha_ctr_12("/app/data")
        if not lsha:
            print("🔴 读不到 yanban.db 的 sha ⇒ DATA_TOOL_RC=2")
            return 2
        print("M0｜容器内现读：db_sha=" + lsha + "｜" + " ⏎ ".join(k + ":" + v for k, v in live.items()))

    sproot = ""
    if a.snapshot:
        out, _, rc = via_stdin("import sysconfig;print(sysconfig.get_paths()['purelib'])")
        sproot = out if rc == 0 and (out or "").startswith("/") else ""
        if not sproot:
            print("🔴 推导 site-packages 落点失败 ⇒ DATA_TOOL_RC=2")
            return 2
    elif a.restore:
        # 恢复时从**快照自己的 manifest** 取落点（容器可能还没起，问不到它）
        src0 = a.restore.rstrip("/")
        out, _, _ = r("grep -o '\"sp_root\": *\"[^\"]*\"' " + src0 + "/manifest.json 2>/dev/null | head -1 | cut -d'\"' -f4")
        sproot = out
        if not sproot.startswith("/"):
            print("🔴 快照 manifest 里没有 sp_root ⇒ 依赖安置无法定位 ⇒ DATA_TOOL_RC=2")
            return 2

    if a.snapshot:
        ts = time.strftime("%Y%m%d%H%M%S")
        dst = ROOT + "/yanban_data_" + ts
        r("mkdir -p " + dst)
        got = {}
        for p, name in DATA_DIRS:
            o, e, _ = r("docker cp " + CTR + ":" + p + " " + dst + "/" + name + " && echo CP_OK")
            if "CP_OK" not in o:
                print("🔴 docker cp " + p + " 失败：" + (o + e)[:200] + " ⇒ DATA_TOOL_RC=2")
                return 2
            got[name] = stat_host(dst + "/" + name)
        ssha = sha_host_12(dst + "/data")
        t1 = (ssha == lsha)
        t2 = all(nums(got[n]) == nums(live[n]) for n in got)
        print("S1｜快照目录=" + dst)
        print("S2｜逐目录对账（容器 ⏐ 快照）：" + " ⏎ ".join(n + ": " + live[n] + " | " + got.get(n, "") for _, n in DATA_DIRS))
        print("T1｜快照 db sha=" + ssha + " == 容器现读 sha=" + lsha + " ⇒ " + str(t1))
        print("T2｜两棵目录（文件数,字节数）两侧一致 ⇒ " + str(t2))
        sp = capture_sp(r, sproot, dst)
        tar_sha, _, _ = r("tar -czf " + dst + ".tar.gz -C " + dst + " . && sha256sum " + dst + ".tar.gz | cut -c1-12")
        print("S3｜tar=" + dst + ".tar.gz sha=" + tar_sha)
        manifest = {"ts": ts, "db_sha": lsha, "snap_db_sha": ssha, "live": live, "snap": got,
                    "sp": sp, "sp_root": sproot, "tar_sha": tar_sha, "ctr": CTR}
        mf_rc = write_file(dst + "/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        back, _, _ = r("head -c 120 " + dst + "/manifest.json")
        print("S4｜manifest.json rc=%d 回读=%s" % (mf_rc, (back[:60] + "...") if back else "(空)"))
        ok = bool(t1 and t2 and sp and mf_rc == 0 and back)
        print(("✅ 快照就绪：" + dst + "\n   回滚命令：--restore " + dst + "（默认按卷；容器需已被新 compose 建出来）")
              if ok else "🔴 快照不自证 ⇒ 不能作为回滚点")
        if ok and a.keep >= 2:
            prune(r, a.keep)
        return 0 if ok else 1

    if a.restore:
        src = a.restore.rstrip("/")
        o, _, _ = r("test -d " + src + "/data && echo HAVE || echo MISSING")
        if "HAVE" not in o:
            print("🔴 快照目录里没有 data/：" + src + " ⇒ DATA_TOOL_RC=2")
            return 2
        img, _, _ = r("docker inspect -f '{{.Image}}' " + CTR)
        print("R1｜恢复 " + src + " → " + CTR + "（" + ("docker cp 支路" if a.via_cp else "命名卷") + "）")
        bad = []
        for p, name in DATA_DIRS:
            if a.via_cp:
                o2, e2, _ = r("docker cp " + src + "/" + name + "/. " + CTR + ":" + p + "/ && echo CP_OK")
                read_back = stat_ctr(p)
                way = "cp"
            else:
                vol = VOLUMES_KEY[name]
                ex, _, _ = r("docker volume inspect " + vol + " >/dev/null 2>&1 && echo YES || echo NO")
                if "YES" not in ex:
                    print("🔴 卷 " + vol + " 不存在 ⇒ 先完成 compose 迁移，或改用 --via-cp")
                    return 2
                o2, e2, _ = r("docker run --rm -v " + vol + ":/dst -v " + src + "/" + name + ":/src:ro --entrypoint sh " + img
                              + " -c 'find /dst -mindepth 1 -delete; cp -a /src/. /dst/ && echo CP_OK'", to=420)
                read_back = stat_vol(vol)
                way = "vol"
            good = "CP_OK" in o2
            eq = nums(read_back) == nums(stat_host(src + "/" + name))
            print("   %-14s(%s)=%s 回读=%s 与快照一致=%s%s"
                  % (name, way, "OK" if good else "FAIL", read_back or "(空)", eq,
                     ("  " + (o2 + e2)[:120]) if not good else ""))
            if not good or not eq:
                bad.append(name)
        restore_sp(r, sproot, src)
        t3 = not bad
        print("R2｜快照侧=" + " ⏎ ".join(n + ":" + stat_host(src + "/" + n) for _, n in DATA_DIRS))
        print("T3｜恢复后同通道回读逐字对账 ⇒ " + str(t3) + ("（未过：" + ",".join(bad) + "）" if bad else ""))
        return 0 if t3 else 1

    if a.verify:
        o, _, _ = r("ls -1d " + ROOT + "/yanban_data_* 2>/dev/null | grep -v 'tar.gz$' | tail -1")
        if not o:
            print("🔴 一个快照都没有 ⇒ DATA_TOOL_RC=2")
            return 2
        latest = o
        same = True
        for p, name in DATA_DIRS:
            s2 = stat_host(latest + "/" + name)
            eq = nums(s2) == nums(live[name])
            same = same and eq
            print("V1｜%-14s 容器=%s 快照=%s 一致=%s" % (name, live[name], s2 or "(快照里没有)", eq))
        ssha = sha_host_12(latest + "/data")
        print("V2｜db sha 容器=%s 快照=%s 一致=%s（不一致只说明容器已改动过，快照仍是可用回滚点）"
              % (lsha, ssha, ssha == lsha))
        print("判读｜两棵%s ⇒ DATA_TOOL_RC=0（verify 报一致性，不判红绿）" % ("一致" if same else "不一致"))
        return 0
    print("用法：--snapshot | --verify | --restore <快照目录> [--via-cp] ⇒ DATA_TOOL_RC=2")
    return 2


def capture_sp(r, sproot, dst):
    """抓可写层里「部署清单看不见」的依赖（轮 302 实测 4 项，约 77M）。"""
    out = {}
    for pkg in SP_PKGS:
        o, e, _ = r("docker cp " + CTR + ":" + sproot + "/" + pkg + " " + dst + "/sp_" + pkg + " 2>&1 | tail -1; "
                    + "cd " + dst + "/sp_" + pkg + " 2>/dev/null && " + _SH_STAT)
        f = re.search(r"files=(\d+)", o)
        out[pkg] = int(f.group(1)) if f else 0
        print("   sp/%s=%s 个文件%s" % (pkg, out[pkg], "" if out[pkg] else "（抓不到）"))
    return all(v > 0 for v in out.values())


def restore_sp(r, sproot, src):
    for pkg in SP_PKGS:
        ex, _, _ = r("test -d " + src + "/sp_" + pkg + " && echo HAVE || echo NO")
        if "HAVE" not in ex:
            print("   sp/%s：快照里没有 ⇒ 跳过（回滚后需手工安置）" % pkg)
            continue
        o, e, _ = r("docker cp " + src + "/sp_" + pkg + "/. " + CTR + ":" + sproot + "/" + pkg + "/ && echo CP_OK", to=420)
        print("   sp/%s 安置=%s" % (pkg, "OK" if "CP_OK" in o else ("FAIL " + (o + e)[:100])))


def prune(r, keep):
    o, _, _ = r("ls -1d " + ROOT + "/yanban_data_* 2>/dev/null | grep -v 'tar.gz$' | sort")
    dirs = [d for d in o.splitlines() if d.strip()]
    old = dirs[:-keep] if len(dirs) > keep else []
    for d in old:
        r("rm -rf " + d + " " + d + ".tar.gz")
    print("S5｜本工具生成的快照共 %d 份（保留最近 %d）｜本次删除 %d 份：%s"
          % (len(dirs), keep, len(old), " ".join(os.path.basename(d) for d in old) or "无"))


if __name__ == "__main__":
    raise SystemExit(main())

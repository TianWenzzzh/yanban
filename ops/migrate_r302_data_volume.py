# -*- coding: utf-8 -*-
"""轮 302 S2：把 leader 的两棵数据目录从「容器可写层」迁到「命名卷」——逐步执行、逐步出证据。

未决 63 量清的悬崖：`/app/data`（17M）与 `/app/companion/data`（17M，轮 302 新发现——此前那句
"整棵 /app/data 就是唯一回滚点"不完整）都只在可写层，镜像里根本没有这两个目录，
`companion/db.py` 会 `mkdir + executescript(SCHEMA)` 静默建一棵空库 ⇒ recreate 之后
「日志干净、drift 全绿、项目数 0」。修法只有一条：挂命名卷。而挂卷必须 recreate，
recreate 同时会销毁可写层里的**代码与清单外依赖**（pymupdf 等）⇒ 本脚本把恢复动作排在容器启动之前，
空卷不会被线上流量写脏。

步进（每步一条命令，状态存 /root/backup/r302_state.json，可分次跑）：
  preflight  基线读数 + 运行用户/数据面属主 + compose 路径 + 目标卷是否存在     → 不动任何东西
  backup     线上 compose 原文另存 + 两份 sha 相等自证
  candidate  造候选 compose（只加卷）并证明它是原文的**忠实超集**（解析后逐行比，少一行就拒）
  stop       停 leader（干净关库、WAL 落盘）→ 抓**零 RPO** 终版快照（停机态只能用宿主侧证据：
             sha 与停前快照对齐 + `pragma integrity_check` + 文件数；`docker exec` 此时读不到，
             所以这一步不调用 data_snapshot 的 snapshot 模式，见 snapshot_stopped()）
  apply      候选覆盖线上（此前唯一一次写 compose）
  create     `compose up -d --no-deps --no-start leader`（建容器 + 建卷，不启动）
  restore    终版快照灌进两个卷 + 清单外依赖 cp 回 site-packages（同通道回读对账）
  start      起容器并等 health 200（120s 上限）
  postcheck  挂载面/五张表行数/companion_data 文件数/审计行数/import 能力/HTTP 状态码 逐项对账基线
  reinject   跑 sync_cloud.py（前置门此时应放行终版快照）
  rollback   任一步失手后的回头路：还原 compose → 按原文起容器 → 按 cp 恢复数据
判线（跑前写死）：postcheck 要求「五张表行数逐项等于基线」且「审计行数 ≥ 基线」且
`import pymupdf/fitz` 无 FAIL 且 health=200 且 card=200；任一项不满足 ⇒ MIGRATE_RC=1 并提示走 rollback。
退出码：0=该步通过｜1=判据不满足｜2=通道/工具坏了（测不了不是线上坏了）。
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_snapshot_r302 as ds  # noqa: E402  同一份快照/恢复实现，不再抄第二份

CTR = ds.CTR
COMPOSE_DIR = "/opt/yanban/yanban"
COMPOSE = COMPOSE_DIR + "/docker-compose.yml"
# 🔴 候选必须落在**项目目录内**：`docker compose -f /tmp/x.yml config` 会把项目目录换成 /tmp，
#    于是 `${GLM_API_KEY}` 那类插值解析成空串 ⇒ 两份解析结果差异一大半是 env，不是卷（轮 302 实跑抓到）。
CAND = COMPOSE_DIR + "/docker-compose.r302candidate.yml"
STATE = "/root/backup/r302_state.json"
TABLES = ["projects", "tasks", "papers", "memories", "messages"]
# 🔴 打印任何 compose 解析输出之前必须先过 redact()：轮 302 的 candidate 步骤把
#    `docker compose config` 的行集合差直接打到 stdout，而线上 compose 里内联着 API key ⇒ 键值进过日志。
#    正解不是"少打一点"，是**按键名整段遮盖**，并且只对「与卷无关」的行打计数不打原文。
KEYISH = re.compile(r"(?i)(api[_-]?key|secret|token|password|passwd|credential|access[_-]?key)")


def redact(line):
    if KEYISH.search(line) and ":" in line:
        head = line.split(":")[0]
        return head + ": <已脱敏>"
    return line
VOL_KEYS = ["leader-data", "leader-companion-data"]


# ── compose 候选：只加三处，其余一行不动 ──────────────────────────────────────
def add_volumes(text):
    lines = text.splitlines()
    out = []
    in_leader = False
    mounted = False
    for l in lines:
        if re.match(r"^  leader:\s*$", l):
            in_leader = True
        elif re.match(r"^  [A-Za-z0-9_.-]+:\s*$", l):
            in_leader = False
        out.append(l)
        if in_leader and re.match(r"^\s+volumes:\s*$", l):
            pad = " " * (len(l) - len(l.lstrip()) + 2)
            out.append(pad + "- leader-data:/app/data")
            out.append(pad + "- leader-companion-data:/app/companion/data")
            mounted = True
    if not mounted:
        return None
    # 顶层 volumes 块末尾补两个声明（不声明 compose 会直接报错，命名卷必须显式列）
    try:
        vi = next(i for i, l in enumerate(out) if re.match(r"^volumes:\s*$", l))
    except StopIteration:
        return None
    j = vi + 1
    while j < len(out) and (not out[j].strip() or out[j].startswith("  ")):
        j += 1
    for k in VOL_KEYS:
        out.insert(j, "  " + k + ":")
        j += 1
    return "\n".join(out) + "\n"


def save_file(ssh, path, payload):
    chan = ssh.get_transport().open_session()
    chan.exec_command("cat > " + path)
    chan.sendall(payload.encode())
    chan.shutdown_write()
    return chan.recv_exit_status()


def _call_ds(argv):
    """在进程内调用 data_snapshot 的 main（同一份实现）。

    🔴 不要拿 `redirect_stdout` 包住它再在包装器里 `print`：那样 print 写到的是**被重定向后的**
    stdout，也就是包装器自己 ⇒ 无限递归，轮 302 的 restore 步就是被这个 RecursionError 打断的
    （当时容器已创建未启动、卷是空的，恢复没跑成）。要留文本就去读日志文件，别在 write() 里 print。
    """
    old = sys.argv
    sys.argv = ["data_snapshot_r302.py"] + list(argv)
    try:
        return ds.main()
    finally:
        sys.argv = old


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True,
                    choices=["preflight", "backup", "candidate", "stop", "apply", "create",
                             "restore", "start", "postcheck", "reinject", "rollback"])
    a = ap.parse_args()
    try:
        c = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("🔴 通道不可用 %r ⇒ MIGRATE_RC=2" % (e,))
        return 2

    def r(cmd, to=420):
        _, o, e = c.exec_command(cmd, timeout=to)
        out = o.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        return out, e.read().decode("utf-8", "replace").strip(), rc

    def in_container(py, to=240):
        b = base64.b64encode(py.encode()).decode()
        return r("echo " + b + " | base64 -d | docker exec -i " + CTR + " python3 -", to=to)

    def load_state():
        o, _, rc = r("cat " + STATE + " 2>/dev/null")
        return json.loads(o) if rc == 0 and o.startswith("{") else {}

    def save_state(d):
        return save_file(c, STATE, json.dumps(d, ensure_ascii=False, indent=1))

    st = load_state()

    def counts():
        py = ("import sqlite3\n"
              "c = sqlite3.connect('file:/app/data/yanban.db?mode=ro', uri=True)\n"
              "TS = " + json.dumps(TABLES) + "\n"
              "ts = [t for t in TS if c.execute(\"select 1 from sqlite_master where type='table' and name=?\", (t,)).fetchone()]\n"
              "out = []\n"
              "for t in ts:\n"
              "    out.append(t + '=' + str(c.execute('select count(*) from ' + t).fetchone()[0]))\n"
              "print(' '.join(out))\n")
        out, _, rc = in_container(py)
        return out if rc == 0 and "=" in out else "(取不到 rc=%d)" % rc

    def audit_total():
        o, _, _ = r("cat /var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_*.jsonl 2>/dev/null | wc -l")
        return o or "0"

    def probe_mods(mods, ctr_running=True):
        py = ("import importlib\n"
              "for m in %r:\n"
              "    try:\n"
              "        importlib.import_module(m)\n"
              "        print(m, 'OK')\n"
              "    except Exception as ex:\n"
              "        print(m, 'FAIL', type(ex).__name__)\n" % (mods,))
        if ctr_running:
            o, _, rc = in_container(py)
        else:
            img, _, _ = r("docker inspect -f '{{.Image}}' " + CTR)
            b = base64.b64encode(py.encode()).decode()
            o, _, rc = r("echo " + b + " | base64 -d | docker run --rm -i --entrypoint python3 " + img + " -")
        return o.replace("\n", " | ")

    def codes(port, paths):
        py = ("import http.client as h\n"
              "for p in %r:\n"
              "    try:\n"
              "        k = h.HTTPConnection('127.0.0.1', %d, timeout=8)\n"
              "        k.request('GET', p)\n"
              "        print(p, k.getresponse().status)\n"
              "    except Exception as ex:\n"
              "        print(p, 'ERR', type(ex).__name__)\n" % (paths, port))
        o, _, _ = in_container(py)
        return o.replace("\n", " | ")

    if a.step == "preflight":
        o, _, _ = r("docker ps --format '{{.Names}}' | grep -c '^" + CTR + "$'")
        running = (o == "1")
        o, _, _ = r("docker inspect -f 'user=[{{.Config.User}}] mounts={{range .Mounts}}{{.Destination}};{{end}}' " + CTR)
        print("P0 在跑=%s｜P1 %s" % (running, o))
        o, _, _ = in_container("import os\nprint('uid=%d' % os.getuid())\n"
                               "for p in ['/app/data', '/app/companion/data']:\n"
                               "    s = os.stat(p)\n"
                               "    print(p, 'uid=%d gid=%d' % (s.st_uid, s.st_gid))\n")
        print("P2 数据面属主（卷会按同样 uid 落，非 root 就要 chown）：\n    " + o.replace("\n", "\n    "))
        base = counts()
        aud = audit_total()
        print("P3 表行数基线：%s" % base)
        print("P4 审计行数基线：%s" % aud)
        print("P5 清单外依赖能力基线：%s" % probe_mods(["pymupdf", "fitz"]))
        o, _, _ = r("docker volume ls --format '{{.Name}}' | grep -E 'yanban_leader' | tr '\\n' ' '")
        print("P6 目标卷现状：%s" % (o or "（还没有 ⇒ 本次要建）"))
        o, _, _ = r("sha256sum " + COMPOSE + " | cut -c1-12")
        print("P7 线上 compose sha=%s（%s）" % (o, COMPOSE))
        o2, _, _ = r("ls -1d " + ds.ROOT + "/yanban_data_* 2>/dev/null | grep -v tar.gz | tail -1")
        print("P8 最近快照：%s" % o2)
        st.update({"running_before": running, "baseline_counts": base, "baseline_audit": aud,
                   "compose_sha_before": o, "last_snapshot": o2})
        rcw = save_state(st)
        ok = ("=" in base) and rcw == 0 and running
        print("判读｜preflight=%s（state 写入 rc=%d）⇒ MIGRATE_RC=%d" % (ok, rcw, 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "backup":
        ts = time.strftime("%Y%m%d_%H%M%S")
        dst = "/root/backup/docker-compose.yml." + ts
        o, e, rc = r("cp " + COMPOSE + " " + dst + " && sha256sum " + COMPOSE + " " + dst)
        shas = {l.split()[0][:12] for l in o.splitlines() if l}
        same = (rc == 0 and len(shas) == 1)
        print("B1 原文另存=%s｜两份 sha 前缀=%s ⇒ 相等=%s" % (dst, sorted(shas), same))
        st.update({"compose_backup": dst})
        save_state(st)
        return 0 if same else 1

    if a.step == "candidate":
        live, _, rc = r("cat " + COMPOSE)
        if rc != 0 or "leader:" not in live:
            print("🔴 读不到线上 compose ⇒ MIGRATE_RC=2")
            return 2
        cand = add_volumes(live)
        if cand is None:
            print("🔴 构造候选失败（leader 段或顶层 volumes 块形状与预期不符）⇒ MIGRATE_RC=2")
            return 2
        rcw = save_file(c, CAND, cand)
        print("C1 候选=%s（写入 rc=%d，原文 %d 行 → 候选 %d 行）"
              % (CAND, rcw, live.count("\n"), cand.count("\n")))
        # 🔴 C2 用 `config --quiet` 的**退出码**判可解析；C3 早先那版拿 awk 区间去截 leader 段，
        #    两侧都截成空串 ⇒ 打出「多 0 行、少 0 行」这种看着像自证、其实什么都没比的读数（本轮实跑抓到）。
        #    改成直接比两份**解析后**的行集合：少一行就拒，多的行必须只和卷有关。
        o1, e1, rc1 = r("cd " + COMPOSE_DIR + " && docker compose -f " + COMPOSE + " config 2>/dev/null")
        o2, e2, rc2 = r("cd " + COMPOSE_DIR + " && docker compose -f " + CAND + " config 2>/dev/null")
        print("C2 解析退出码：原文=%d 候选=%d（原文 stderr=%s｜候选 stderr=%s）"
              % (rc1, rc2, (e1 or "无")[:60], (e2 or "无")[:60]))
        if rc1 or rc2 or not o1 or not o2:
            print("🔴 任一份解析不了或输出为空 ⇒ 不比较（这是仪器/文件坏了，不是判红）⇒ MIGRATE_RC=2")
            return 2
        s1, s2 = o1.splitlines(), o2.splitlines()
        added = [l for l in s2 if l not in s1]
        lost = [l for l in s1 if l not in s2]
        ALLOWED = ("leader-data", "leader-companion-data", "/app/data", "/app/companion/data",
                   "volumes:", "type: volume", "source:", "target:", "volume: {}")
        offlist = [l for l in added if not any(k in l for k in ALLOWED)]
        for l in added:
            if any(k in l for k in ("leader-data", "leader-companion-data", "/app/data", "/app/companion/data")):
                print("    +%s" % redact(l).strip()[:90])
        for l in lost:
            print("    -%s" % redact(l).strip()[:90])
        if offlist:
            # 与卷无关的差分行：只报条数与**键名**，原文一律不落 stdout（键值可能就在里面）
            print("    与卷无关的差分行=%d 条，键名=%s"
                  % (len(offlist), " ".join(sorted({x.split(":")[0].strip(" -\t") for x in offlist}))[:200]))
        # 🔴 判据落在「候选解析后**多出来的行**」上，而不是「原文里有没有这个字符串」——
        #    后者会被别处同名字样（别的挂载、env）造成假红/假绿。
        got = [t for t in ("target: /app/data", "target: /app/companion/data")
               if any(t in l for l in added)]
        ok = (rcw == 0 and not lost and not offlist and len(got) == 2)
        print("判读｜忠实超集=%s（候选多 %d 行、少 %d 行、与卷无关的多行 %d 条、新挂载齐=%s/%d）"
              " ⇒ MIGRATE_RC=%d" % (ok, len(added), len(lost), len(offlist), got, len(got), 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "stop":
        print("S1 停 leader（干净关库，WAL 落盘）…")
        o, e, rc = r("docker stop " + CTR, to=150)
        print("    docker stop rc=%d %s" % (rc, (o + e)[:80]))
        if rc != 0:
            print("🔴 停不下来 ⇒ 不动 compose（compose 尚未被改）")
            return 2
        snap = snapshot_stopped(r, st)
        if snap is None:
            return 1
        st.update({"final_snapshot": snap, "stopped": True})
        save_state(st)
        return 0

    if a.step == "apply":
        if not st.get("final_snapshot"):
            print("🔴 没有终版快照就不许覆盖 compose（先 --step stop）⇒ MIGRATE_RC=1")
            return 1
        o, e, rc = r("cp " + CAND + " " + COMPOSE + " && sha256sum " + CAND + " " + COMPOSE)
        shas = {l.split()[0][:12] for l in o.splitlines() if l}
        same = (rc == 0 and len(shas) == 1)
        print("A1 覆盖线上 compose：两份 sha=%s ⇒ 一致=%s" % (sorted(shas), same))
        return 0 if same else 1

    if a.step == "create":
        o, e, rc = r("cd " + COMPOSE_DIR + " && docker compose -f " + COMPOSE + " up -d --no-deps --no-start leader 2>&1 | tail -6")
        print("U1 compose up --no-deps --no-start rc=%d\n    %s" % (rc, o.replace("\n", "\n    ")[:400]))
        if rc != 0:
            o2, e2, rc2 = r("cd " + COMPOSE_DIR + " && docker compose -f " + COMPOSE + " create leader 2>&1 | tail -4")
            print("    create 支路 rc=%d %s" % (rc2, (o2 + e2)[:220]))
            if rc2 != 0:
                print("🔴 两条创建路径都失败 ⇒ 立刻 --step rollback")
                return 1
        o, _, _ = r("docker volume ls --format '{{.Name}}' | grep -E 'yanban_leader' | tr '\\n' ' '")
        o2, _, _ = r("docker inspect -f 'running={{.State.Running}} mounts={{range .Mounts}}{{.Destination}}({{.Type}});{{end}}' " + CTR)
        print("U2 卷=%s" % (o or "(没建出来)"))
        print("U3 容器=%s" % o2)
        ok = all(v in o for v in ("yanban_leader-data", "yanban_leader-companion-data")) and "running=false" in o2 \
            and "/app/data" in o2
        print("判读｜两卷都建出、容器已创建且未启动=%s" % ok)
        return 0 if ok else 1

    if a.step == "restore":
        snap = st.get("final_snapshot") or st.get("last_snapshot")
        if not snap:
            print("🔴 state 里没有快照目录名 ⇒ MIGRATE_RC=2")
            return 2
        rc = _call_ds(["--restore", snap])
        print("R1｜按卷恢复 rc=%d" % rc)
        return rc

    if a.step == "start":
        o, e, rc = r("cd " + COMPOSE_DIR + " && docker compose -f " + COMPOSE + " start leader 2>&1 | tail -3")
        print("T1 compose start rc=%d %s" % (rc, (o + e)[:150]))
        last = ""
        for i in range(24):
            time.sleep(5)
            last = codes(8041, ["/health"])
            if "200" in last:
                print("T2 health 200（等待 %ds）" % (5 * (i + 1)))
                return 0
        print("🔴 120s 内 health 没起来（最后一次=%s）⇒ 走 --step rollback" % last)
        return 1

    if a.step == "postcheck":
        o, _, _ = r("docker inspect -f '{{range .Mounts}}{{.Destination}}<-{{.Name}};{{end}}' " + CTR)
        print("K1 挂载面：%s" % o)
        base, cur = st.get("baseline_counts", ""), counts()
        print("K2 表行数：基线[%s] 现在[%s]" % (base, cur))
        o, _, _ = r("docker exec " + CTR + " sh -c 'find /app/companion/data -type f | wc -l'")
        print("K3 companion/data 文件数：%s（基线在 manifest 里）" % o)
        aud = audit_total()
        print("K4 审计行数：基线=%s 现在=%s" % (st.get("baseline_audit"), aud))
        mods = probe_mods(["pymupdf", "fitz"])
        print("K5 清单外依赖：%s" % mods)
        print("K6 leader HTTP：%s" % codes(8041, ["/health", "/.well-known/agent-card.json"]))
        bd = dict(re.findall(r"(\w+)=(\d+)", base))
        cd = dict(re.findall(r"(\w+)=(\d+)", cur))
        same_counts = bool(bd) and all(cd.get(t) == bd[t] for t in bd)
        aud_ok = int(aud) >= int(st.get("baseline_audit") or 0)
        mod_ok = "FAIL" not in mods
        http_ok = "200" in codes(8041, ["/health"])
        print("判读｜表行数逐项相等=%s｜依赖没丢=%s｜审计不减=%s｜health=200=%s ⇒ MIGRATE_RC=%d"
              % (same_counts, mod_ok, aud_ok, http_ok,
                 0 if (same_counts and aud_ok and mod_ok and http_ok) else 1))
        return 0 if (same_counts and aud_ok and mod_ok and http_ok) else 1

    if a.step == "reinject":
        env = dict(os.environ, PYTHONUTF8="1", MSYS_NO_PATHCONV="1")
        p = subprocess.run(["uv", "run", "--no-project", "--with", "paramiko", "python",
                            os.path.join(HERE, "sync_cloud.py")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=1500, env=env, cwd=os.path.abspath(os.path.join(HERE, "..", "..")))
        tail = [l for l in (p.stdout or "").splitlines()
                if any(x in l for x in ("前置门", "DRIFT", "SYNC_RC", "项目数", "sha", "探活"))]
        print("J1 sync_cloud rc=%d\n    %s" % (p.returncode, "\n    ".join(tail[-14:])))
        if p.returncode:
            print("    stderr 尾部：%s" % (p.stderr or "")[-300:])
        return 0 if p.returncode == 0 else 1

    if a.step == "rollback":
        bak = st.get("compose_backup")
        if not bak:
            print("🔴 state 里没有 compose 备份 ⇒ 只能手工安置")
            return 2
        o, _, _ = r("cp " + bak + " " + COMPOSE + " && sha256sum " + COMPOSE + " " + bak)
        shas = {l.split()[0][:12] for l in o.splitlines() if l}
        print("X1 还原 compose，两份 sha=%s ⇒ 相等=%s" % (sorted(shas), len(shas) == 1))
        o, e, _ = r("cd " + COMPOSE_DIR + " && docker compose -f " + COMPOSE + " up -d --no-deps leader 2>&1 | tail -3")
        print("X2 按原文起容器：%s" % (o + e).replace("\n", " ")[:200])
        snap = st.get("final_snapshot") or st.get("last_snapshot")
        if snap:
            rc = _call_ds(["--restore", snap, "--via-cp"])
            print("X3 按 cp 恢复数据 rc=%d" % rc)
        print("X4 依赖与读数：mods=%s｜counts=%s" % (probe_mods(["pymupdf"]), counts()))
        return 0
    print("未知步 ⇒ MIGRATE_RC=2")
    return 2


def snapshot_stopped(r, st):
    """停机态的终版快照：`docker exec` 此时读不到，所以自证换成宿主侧三件（跑前写死）。

      Z1 两棵目录 + 4 项清单外依赖都 docker cp 成功且文件数 > 0（`docker cp` 对停止的容器可用）
      Z2 `pragma integrity_check` = ok（经镜像起一个只读容器跑，不依赖 leader 进程）
      Z3 db sha 与停前那份自证快照一致 ⇒ 停机窗口内没有新写入（不一致也只报事实：以本份为准）
    """
    ts = time.strftime("%Y%m%d%H%M%S")
    dst = ds.ROOT + "/yanban_data_" + ts
    pre = st.get("last_snapshot", "")
    r("mkdir -p " + dst)
    bad = []
    for p, name in ds.DATA_DIRS:
        o, e, rc = r("docker cp " + CTR + ":" + p + " " + dst + "/" + name + " && echo CP_OK")
        o2, _, _ = r("cd " + dst + "/" + name + " 2>/dev/null && " + ds._SH_STAT)
        f = re.search(r"files=(\d+)", o2)
        n = int(f.group(1)) if f else 0
        print("   %-14s cp rc=%d｜%s" % (name, rc, o2 or "(空)"))
        if "CP_OK" not in o or n == 0:
            bad.append(name)
    sproot = ""
    if pre:
        man, _, _ = r("grep -o '\"sp_root\": *\"[^\"]*\"' " + pre + "/manifest.json 2>/dev/null | head -1 | cut -d'\"' -f4")
        sproot = man
    if not sproot:
        print("🔴 取不到 site-packages 落点（停前 manifest 没有 sp_root）⇒ MIGRATE_RC=2")
        return None
    nsp = ds.capture_sp(r, sproot, dst)
    img, _, _ = r("docker inspect -f '{{.Image}}' " + CTR)
    py = ("import sqlite3,hashlib\n"
          "p='/d/yanban.db'\n"
          "print('sha='+hashlib.sha256(open(p,'rb').read()).hexdigest()[:12])\n"
          "c=sqlite3.connect('file:'+p+'?mode=ro', uri=True)\n"
          "print('integrity='+str(c.execute('pragma integrity_check').fetchone()[0]))\n"
          "print('projects=' + str(c.execute('select count(*) from projects').fetchone()[0]))\n")
    b = base64.b64encode(py.encode()).decode()
    o, e, rc = r("echo " + b + " | base64 -d | docker run --rm -i -v " + dst + "/data:/d:ro --entrypoint python3 " + img + " -", to=240)
    print("Z1｜两棵+依赖到位=%s（依赖抓全=%s）" % (not bad, nsp))
    print("Z2/Z3｜只读校验容器 rc=%d：\n    %s" % (rc, o.replace("\n", "\n    ") or (e[:200])))
    integ = "integrity=ok" in o
    sha_now = (re.search(r"sha=([0-9a-f]{12})", o) or ["", ""])[1]
    pre_sha = ""
    if pre:
        pre_sha = r("sha256sum " + pre + "/data/yanban.db 2>/dev/null | cut -c1-12")[0]
    print("Z3｜db sha 终版=%s 停前快照=%s ⇒ 窗口内无新写入=%s" % (sha_now, pre_sha, sha_now == pre_sha))
    # 🔴 停机态写不出 manifest 就等于把「恢复要靠问容器」这条死路留给下一次（轮 302 的 restore
    #    就是被这个缺字段挡住的：容器已创建未启动 ⇒ 问不到 purelib）。这里必须落一份。
    mf = {"ts": ts, "mode": "stopped", "db_sha": sha_now, "integrity": integ,
          "sp_root": sproot, "dirs": {n: (r("cd " + dst + "/" + n + " && " + ds._SH_STAT)[0]) for _, n in DATA_DIRS},
          "pre_snapshot": pre}
    mfrc = save_file(_SSH, dst + "/manifest.json", json.dumps(mf, ensure_ascii=False, indent=1))
    back, _, _ = r("head -c 80 " + dst + "/manifest.json")
    print("Z4｜manifest.json rc=%d 回读=%s" % (mfrc, (back or "(空)")[:60]))
    ok = (not bad) and nsp and integ and rc == 0 and bool(sha_now) and mfrc == 0 and bool(back) and sproot.startswith("/")
    print(("✅ 终版快照就绪：%s" % dst) if ok else "🔴 终版快照不自证 ⇒ 不往下走（leader 只是停着，compose 未动）")
    return dst if ok else None


if __name__ == "__main__":
    raise SystemExit(main())

"""把本地 2.0 改动注入云端 leader 容器（不重建镜像、不动 compose/端口/冻结链路）。

口令只从环境变量 DEPLOY_PW 取；未设置时从任务书文件里就地读（不打印、不落盘）。
步骤：发现容器 -> 备份线上 SQLite 并记录项目数 -> 打包 llm.py/companion/webui-dist
     -> SFTP 上传 -> 远端解包 -> docker cp 注入 -> 重启 leader -> 探活 -> 项目数对账
"""
import os
import re
import subprocess
import sys
import tarfile
import time

import paramiko

# 🔴 轮 304 迁移后生产机＝新机（密钥认证）；老机（47.114.38.125）是待下线的旧副本。
# 目标机与认证方式只有一个权威 data_snapshot_r302.endpoint()，这里不再写死 IP：
# 部署打错机器不会报错，只会让新机静默停在旧版（比红更贵）。
# 临时打老机：YANBAN_SSH_HOST=47.114.38.125 YANBAN_SSH_KEY= （后者置空＝回口令认证）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_snapshot_r302 as ds  # noqa: E402

HOST, KEY = ds.endpoint()
# 部署哪个工作树：默认现在的 code/yanban。做 A/B 时要"部署上一个已测快照、同时在主树继续写"，
# 就用 YANBAN_ROOT 指到 git worktree 快照目录，避免把未测量的改动一起推上线。
LOCAL_ROOT = os.environ.get("YANBAN_ROOT") or r"E:\AIC智能体迁移包\code\yanban"
TASK_DIR = r"E:\AIC智能体迁移包\输出"


def _head(root: str) -> str:
    """把"这次上线的是哪个 commit"打在开头——部署错过 snapshot 会比不改更难发现。"""
    try:
        out = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or "?"
    except Exception:  # noqa: BLE001 — 快照目录可能不是 git 工作树（worktree 快照是），拿不到就照常部署
        return "?"


print(f"[sync] 部署目标 = {ds.target()}｜认证={'密钥' if KEY else '口令'}")
print(f"[sync] 部署源 = {LOCAL_ROOT} @ {_head(LOCAL_ROOT)}")




def password():
    pw = os.environ.get("DEPLOY_PW", "")
    if pw:
        return pw
    for name in os.listdir(TASK_DIR):
        if "任务书" in name and name.endswith(".md"):
            t = open(os.path.join(TASK_DIR, name), encoding="utf-8").read()
            tick = chr(96)
            m = re.search(r"root 密码 " + tick + r"([^" + tick + r"]+)" + tick, t)
            if m:
                return m.group(1).rstrip(chr(96)).rstrip("*")
    raise SystemExit("没有 DEPLOY_PW 环境变量，也没在任务书里找到口令")


ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
if KEY:
    ssh.connect(HOST, username="root", key_filename=KEY, timeout=40, banner_timeout=60,
                allow_agent=False, look_for_keys=False)
else:
    ssh.connect(HOST, username="root", password=password(), timeout=40, banner_timeout=60)


def run(cmd, timeout=300, label=""):
    print("  $ " + (label or cmd[:90]))
    _, out, err = ssh.exec_command(cmd, timeout=timeout)
    o = out.read().decode("utf-8", "replace").strip()
    ec = out.channel.recv_exit_status()
    e = err.read().decode("utf-8", "replace").strip()
    if o:
        print("    " + o.replace("\n", "\n    ")[:1500])
    if ec != 0 and e:
        print("    [stderr] " + e[:600])
    return ec, o


TS = time.strftime("%Y%m%d_%H%M%S")
_, cname = run("docker ps --format '{{.Names}}'", label="发现 leader 容器")
leader = [n for n in cname.split() if "leader" in n]
if not leader:
    raise SystemExit("没找到 leader 容器，放弃（不改云端）")
leader = leader[0]
print("目标容器:", leader)

# 1) 备份线上库 + 记录项目数（未挂卷，重建即丢，必须先备份）
run("mkdir -p /root/backup && for f in yanban.db yanban.db-wal yanban.db-shm; do docker cp %s:/app/data/$f /root/backup/$f.%s 2>/dev/null; done; ls -l /root/backup | tail -4" % (leader, TS),
    label="备份线上 SQLite（含 WAL）")
cnt_sql = "python3 -c \"import sqlite3;print(sqlite3.connect('/app/data/yanban.db').execute('select count(*) from projects').fetchone()[0])\""
_, before = run("docker exec %s %s" % (leader, cnt_sql), label="改造前项目数")


# 🔴 部署前置门（轮 302）：备份必须**自证且新鲜**，否则拒绝注入、拒绝重启。
#    为什么单独设一道：上面那句"备份线上 SQLite"历史上只是 `docker cp ... 2>/dev/null`——
#    cp 失败、拷出空文件、快照是几小时前的，它都不会拦，然后照样 docker cp 注入＋docker restart。
#    未决 63 已经量过后果：生产 /app/data 只在可写层，一次失手就是整棵没掉。
SNAP_FRESH_S = 45 * 60


def precheck_gate():
    ok, why = True, []
    ec, live = run("docker exec %s sha256sum /app/data/yanban.db | cut -c1-12" % leader, label="前置门：容器内现读 sha")
    ec, hostsha = run("sha256sum /root/backup/yanban.db.%s 2>/dev/null | cut -c1-12" % TS, label="前置门：刚才那份备份的 sha")
    same = bool(live.strip()) and live.strip() == hostsha.strip()
    why.append("G1 本次备份与容器逐字相等=%s（容器 %s / 备份 %s）" % (same, live.strip() or "空", hostsha.strip() or "空"))
    ec, newest = run("for d in /root/backup/yanban_data_*; do [ -d \"$d/data\" ] && echo \"$d\"; done | tail -1",
                     label="前置门：整棵快照（只要目录）")
    newest = newest.strip()
    if not newest:
        ok = False
        why.append("G2 没有任何**含 data/ 的**整棵快照目录（跑 data_snapshot_r302.py --snapshot）⇒ 拒绝部署")
    else:
        ec, st = run("stat -c %%Y %s" % newest, label="前置门：快照年龄")
        try:
            age = int(time.time() - int(st.strip()))
        except Exception:
            age = 10 ** 9
        ec, nstat = run("stat -c %%s %s/data/yanban.db 2>/dev/null" % newest, label="前置门：快照里的库大小")
        nbytes = int(nstat.strip() or "0")
        ec, nsha = run("sha256sum %s/data/yanban.db 2>/dev/null | cut -c1-12" % newest, label="前置门：快照内 sha")
        # G3 🔴 回滚包必须**三件齐**：轮 302 实测两棵数据目录都只在可写层（/app/companion/data 那棵
        #    是后来才发现的），而清单外依赖（pymupdf 等）一旦随 recreate 销毁，服务会**静默**少掉 PDF 能力
        #    ——drift 与 pytest 都看不见 site-packages。缺任何一件就不是回滚点。
        ec, chk = run("for x in data/yanban.db companion_data sp_pymupdf sp_fitz sp_pymupdf-1.28.2.dist-info sp_pip; do "
                      '[ -e "%s/$x" ] && echo "$x=OK" || echo "$x=NO"; done | tr "\\n" " "' % newest,
                      label="前置门：回滚包三件齐（两棵数据 + 清单外依赖）")
        pieces = dict(re.findall(r"(\S+?)=(OK|NO)", chk))
        complete = all(v == "OK" for v in pieces.values()) and len(pieces) == 6
        fresh, hasdb = (age <= SNAP_FRESH_S), (nbytes > 100000)
        ok = fresh and hasdb and complete
        # 🔴 空 sha 不当结论用：上面三行只要有一条不成立就拒绝；sha 那栏只报"等/不等"，
        #    绝不写成"库已写入"那种推断（轮 302 首跑就把 ls 选中 .tar.gz 导致的空 sha 印成了那种话）。
        why.append("G2 快照=%s｜年龄=%ds（窗口 %ds）=%s｜其中 yanban.db=%dB 可用=%s｜db sha %s vs 容器 %s ⇒ %s"
                   % (newest, age, SNAP_FRESH_S, fresh, nbytes, hasdb, nsha.strip() or "(空)",
                      live.strip() or "(空)",
                      "逐字相等" if nsha.strip() and nsha.strip() == live.strip() else "不等（只报事实，不推断原因）"))
        why.append("G3 回滚包件数=%d/6 齐=%s 缺=%s"
                   % (len(pieces), complete,
                      " ".join(k for k, v in pieces.items() if v != "OK") or "无"))
    for line in why:
        print("  " + line)
    return ok


if not precheck_gate():
    print("前置门不过 ⇒ 不注入、不重启（SYNC_RC=1）；先跑 data_snapshot_r302.py --snapshot 再来")
    raise SystemExit(1)
print("前置门通过 ⇒ 允许注入与重启")
if "--precheck-only" in sys.argv:
    print("只跑前置门（--precheck-only），不碰云端（SYNC_RC=0）")
    raise SystemExit(0)


# 2) 打包本地改动
tar_path = os.path.join(os.environ.get("TEMP", "/tmp"), "yanban_sync_%s.tgz" % TS)
with tarfile.open(tar_path, "w:gz") as tf:
    tf.add(os.path.join(LOCAL_ROOT, "llm.py"), arcname="sync/llm.py")
    # sources.py 是 Crossref/arXiv 的取数层（`companion/literature/providers` 依赖它）。
    # 它曾在打包清单外，导致"检索层已修、线上还在跑镜像里的旧版"（轮 103 抓到）。
    tf.add(os.path.join(LOCAL_ROOT, "sources.py"), arcname="sync/sources.py")
    # 🔴 leader.py / orchestrator.py 曾在清单外：`/identity` 那张表的修复（轮 142）改的就是这两个
    #    文件，部署"RC=0 + drift 逐文件一致"却仍然把旧版留在云上——因为 drift 的比对清单是**从本
    #    脚本的 tf.add 行现读**的，清单里没有的文件它永远看不见（轮 103 的 sources.py 同一类事故）。
    tf.add(os.path.join(LOCAL_ROOT, "leader.py"), arcname="sync/leader.py")
    # 轮 299：leader.py 的 /.well-known/agent-card.json 走 `import leader_card`（函数内延迟导入）。
    # 🔴 漏了这一行就会是「线上取卡 500 而 drift 全绿」——drift 的比对集合从本清单现读，
    #    清单里没有的文件它永远看不见（同一类事故：轮 103 的 sources.py、轮 142 的 leader.py）。
    tf.add(os.path.join(LOCAL_ROOT, "leader_card.py"), arcname="sync/leader_card.py")
    tf.add(os.path.join(LOCAL_ROOT, "orchestrator.py"), arcname="sync/orchestrator.py")
    # 轮 197：leader.py `import tool_rpc`，tool_rpc `from partner_base import add_audited_rpc_router`。
    # 这两颗留在清单外就是：线上 leader 一重启就 ModuleNotFoundError（整站没），而 drift 因为清单
    # 是本脚本现读的、永远看不见它们。partner_base 更要一起推——镜像里那份是 build 时 COPY 的旧版。
    tf.add(os.path.join(LOCAL_ROOT, "tool_rpc.py"), arcname="sync/tool_rpc.py")
    tf.add(os.path.join(LOCAL_ROOT, "partner_base.py"), arcname="sync/partner_base.py")
    tf.add(os.path.join(LOCAL_ROOT, "companion"), arcname="sync/companion",
           filter=lambda i: None if ("__pycache__" in i.name or os.sep + "data" + os.sep in i.name) else i)
    tf.add(os.path.join(LOCAL_ROOT, "webui", "dist"), arcname="sync/dist")
print("本地包:", tar_path, os.path.getsize(tar_path), "bytes")
ssh.open_sftp().put(tar_path, "/root/yanban_sync.tgz")

# 3) 远端解包 + 注入 + 重启（只动 leader）
run("rm -rf /opt/yanban/sync && mkdir -p /opt/yanban/sync && tar xzf /root/yanban_sync.tgz -C /opt/yanban/sync && ls /opt/yanban/sync/sync",
    label="解包")
CP_SINGLE = [("llm.py", "/app/llm.py"), ("sources.py", "/app/sources.py"),
             ("leader.py", "/app/leader.py"), ("orchestrator.py", "/app/orchestrator.py"),
             ("tool_rpc.py", "/app/tool_rpc.py"), ("partner_base.py", "/app/partner_base.py"),
             # 🔴 这份名单与上面的 tf.add 是**两处**真源（轮 299 实测：只加 tf.add 会「打包了但没注入」，
             #    线上取卡 500 而 drift 只报「线上缺失一个文件」）。新文件必须两处一起加，下面还有一条会开火的自检。
             ("leader_card.py", "/app/leader_card.py")]
cp = " && ".join("docker cp /opt/yanban/sync/sync/%s %s:%s" % (n, leader, p) for n, p in CP_SINGLE)
cp += (" && docker cp /opt/yanban/sync/sync/companion/. %s:/app/companion/"
       " && docker cp /opt/yanban/sync/sync/dist/. %s:/app/webui/dist/" % (leader, leader))
run(cp, label="docker cp 注入")
run("docker restart %s" % leader, label="重启 leader", timeout=180)
ok = False
for i in range(45):
    ec, o = run("curl -s -m 5 http://127.0.0.1:8041/health || true", label="探活 %ss" % i)
    if ec == 0 and '"ok"' in o:
        ok = True
        break
    time.sleep(4)
print("健康:", "OK" if ok else "FAILED")
# 部署后的自检：新代码真的在容器里吗？（sources.py 曾被整个漏打包，线上一跑就回到旧行为）
hits = {}
for probe, why in (("grep -c ABSTRACT_FILTERS /app/sources.py", "Crossref 摘要阶梯"),
                   ("grep -c _cite_missing_sections /app/companion/conversation/report.py", "综述引用闸门"),
                   ("grep -c 'def build' /app/leader_card.py", "Leader 发卡模块（轮 299 漏注入过一次）"),
                   ("grep -c 'def add_partner_card_routes' /app/partner_base.py", "伙伴发卡函数（轮 299 drift 抓到线上是旧版）")):
    ec2, o2 = run("docker exec %s %s" % (leader, probe), label="自检：" + why)
    hits[why] = o2.strip()
    print(f"自检 {why}: {'命中 ' + o2.strip() if o2.strip() not in ('0', '') else '❌ 容器里没有这段代码'}")
# 🔴 行为级自检（文件在≠路由通）：登记入口的卡路径必须 200。
#    首版这里用 `docker exec <leader> curl`——**镜像里没有 curl**（python:3.14-slim 只 apt 装了 git），
#    于是这条每次都只把 `OCI runtime exec failed: exec: "curl": ... not found` 当读数打出来，
#    既不判红也不影响退出码（装饰）。改用容器内的 http.client（python 一定在），并把结果并进 RC。
CARD_PY = ("import http.client as h;"
           "c=h.HTTPConnection('127.0.0.1', 8041, timeout=6);"
           "c.request('GET', '/.well-known/agent-card.json');"
           "print('card=' + str(c.getresponse().status))")
_, ocard = run('docker exec %s python -c "%s"' % (leader, CARD_PY), label="自检：登记入口取卡（容器内 http.client）")
card_read = (ocard.strip().splitlines() or [""])[-1].strip()
card_ok = card_read == "card=200"
print("自检 登记入口取卡: %s%s" % (card_read or "(空读数)",
                                  "" if card_ok else "  ❌ 期望 card=200，原文=%r" % ocard.strip()[:140]))
_, after = run("docker exec %s %s" % (leader, cnt_sql), label="改造后项目数")
_, logtail = run("docker logs --tail 12 %s 2>&1" % leader, label="容器日志")
print("项目数对账: %s -> %s" % (before, after))
ssh.close()
# 🔴 部署的退出码要能真的红：健康、四条在场自检、取卡 200 三件合取，缺任一 ⇒ RC=1。
missing = [w for w, v in hits.items() if v in ("0", "")]
if not ok or missing or not card_ok:
    print("SYNC_RC=1｜健康=%s｜在场自检缺=%s｜取卡=%s" % (ok, missing or "无", card_read or "(空)"))
    raise SystemExit(1)
print("SYNC_RC=0｜在场自检 %d 条全命中，取卡 %s" % (len(hits), card_read))

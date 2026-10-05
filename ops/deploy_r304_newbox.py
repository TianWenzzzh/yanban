# -*- coding: utf-8 -*-
"""轮 304 S4：在新机（同学那台 2GiB）把研伴**零 build** 部署起来，并逐项对账。

为什么这个形状（每条都对着 输出/_logs 里的现读）：
  · 镜像来自老机 `docker commit` 现役容器 → `save`（含可写层里注入过的代码与 pymupdf），
    新机只 `docker load` ⇒ 全程不 build（那台 2GiB 的机器 build 会重演轮 303 的整机失联）。
  · 路径与项目名**照抄老机**：compose 放 `/opt/yanban/yanban/`，于是卷名是
    `yanban_leader-data` / `yanban_leader-companion-data` / `yanban_shared-logs`，
    容器名是 `yanban-leader-1` … ⇒ 现有仪器（recover_check／verify_r299／data_snapshot）不改就能用。
  · 灌数据排在**容器启动之前**（轮 302 挂卷那次立的规矩：空卷先被线上流量写脏就没法还原了）。

步进（--step，状态存 /root/yanban_migration/r304_deploy_state.json）：
  load     docker load 两份 tar 的镜像包；retag `yanban-<svc>:mig304` → `:latest`（compose 认 latest）
  place    解数据包 → compose/.env 落到 /opt/yanban/yanban/；证书与 caddy 配置落回 /opt（不启用 caddy，见判线）
  volumes  只创建三颗命名卷，不起容器
  restore  快照目录 → 卷（同一条通道回读对账 T3）；审计 jsonl → shared-logs 卷
  start    docker compose up -d（7 颗）
  verify   判线全量现读（见下）
判线（跑前写死）：三张表逐项等于基线 **890/3852/2709** ∧ companion_data 文件数 **=29** ∧
  审计行数 **≥117** ∧ leader /health 与 /.well-known/agent-card.json **=200** ∧ 在册伙伴 literature 同两项 =200 ∧
  `import pymupdf`/`fitz` 无 FAIL ∧ companion 树 **47 个 .py** ∧ 两棵数据都在卷上（Mounts 里 volume 型）。
  任一项不满足 ⇒ RC=1 并打印该回退哪一步（新机不需要回退老机：老机仍在跑，验收前不下线）。
🔴 caddy/443 这次**不启用**：北京节点上按未备案域名的 80/443 会被边缘拦（未决 67），
   而登记给平台的 URL 走 8041 直连是放行路径（轮 302 实测外部 8041=200）；证书文件照搬进盘但不跑容器。
退出码：0=该步通过｜1=判据不满足｜2=通道/工具坏了。
"""
import argparse
import base64
import json
import os
import sys
import time

sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
import paramiko

HOST = "47.95.252.83"
KEY = "E:/AIC智能体迁移包/输出/_scratch/keys/r304_newbox_ed25519"
MIG = "/root/yanban_migration"
PKG = MIG + "/pkg"
CTXC = "/opt/yanban/yanban"
SERVICES = ["leader", "literature", "experiment", "analysis", "writing", "review", "mcp-gateway"]
BASE = {"projects": 890, "papers": 3852, "messages": 2709, "companion_data": 29, "audit_min": 117,
        "companion_py": 47}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True,
                    choices=["load", "place", "volumes", "restore", "start", "verify"])
    a = ap.parse_args()
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(HOST, username="root", key_filename=KEY, timeout=30,
                  allow_agent=False, look_for_keys=False)
    except Exception as e:  # noqa: BLE001
        print("🔴 SSH 连不上 %r ⇒ DEPLOY_RC=2" % (e,))
        return 2

    def r(cmd, to=900):
        b = base64.b64encode(cmd.encode()).decode()
        _, o, er = c.exec_command("echo " + b + " | base64 -d | bash", timeout=to)
        txt = o.read().decode("utf-8", "replace").strip()
        e2 = er.read().decode("utf-8", "replace").strip()
        # 🔴 上一版只在 stdout 为空时才带 stderr ⇒ stdout 一有内容就把真实报错吞了，
        #    于是「compose 语法没过」只剩一个 False，查不到为什么。stderr 一律拼回来并标 E:。
        return txt + (("  ⏎E:" + e2.replace("\n", " ⏎")) if e2 else ""), o.channel.recv_exit_status()

    def load():
        o, _ = r("cat " + MIG + "/r304_deploy_state.json 2>/dev/null")
        return json.loads(o) if o.startswith("{") else {}

    def save(d):
        ch = c.get_transport().open_session()
        ch.exec_command("cat > " + MIG + "/r304_deploy_state.json")
        ch.sendall(json.dumps(d, ensure_ascii=False, indent=1).encode())
        ch.shutdown_write()
        return ch.recv_exit_status()

    st = load()

    if a.step == "load":
        o, rc = r("docker load -i " + MIG + "/mig304_images.tar 2>&1 | tail -9", to=1800)
        print("L1 docker load rc=%d\n    %s" % (rc, o.replace("\n", "\n    ")[:600]))
        if rc != 0:
            return 2
        o2, _ = r("for s in " + " ".join(SERVICES) + "; do docker tag yanban-$s:mig304 yanban-$s:latest && echo \"retag $s OK\"; done; "
                  "docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E 'yanban' | sort | head -20")
        print("L2 retag→latest\n    " + o2.replace("\n", "\n    "))
        n = len([x for x in o2.splitlines() if ":latest" in x and "yanban-" in x])
        print("判读｜7 张 latest 就位=%d/7 ⇒ DEPLOY_RC=%d" % (n, 0 if n >= 7 else 1))
        st.update({"loaded_at": time.strftime("%F %T"), "latest_n": n})
        save(st)
        return 0 if n >= 7 else 1

    if a.step == "place":
        o, rc = r("mkdir -p " + PKG + " && tar -xzf " + MIG + "/mig304_data.tar.gz -C " + PKG + " && "
                  "ls -1 " + PKG + " | head -8; echo SNAPS=$(ls -1d " + PKG + "/yanban_data_* 2>/dev/null | wc -l)", to=600)
        print("P1 解包 rc=%d\n    %s" % (rc, o.replace("\n", " | ")[:300]))
        if rc != 0:
            return 2
        # 🔴 `ls -1 <dir>` 打的是**裸目录名**，上一版拿 `PKG + "/yanban_data_"` 去 startswith ⇒ 永远匹配不到，
        #    于是把一次成功的解包判成「没有快照目录」（RC=2）。改成认裸名再自己拼全路径。
        names = [x.strip() for x in o.splitlines() if x.strip().startswith("yanban_data_")]
        if not names:
            print("🔴 解包里没有 yanban_data_* 目录 ⇒ DEPLOY_RC=2")
            return 2
        snap = [PKG + "/" + names[-1]]
        o2, rc2 = r("mkdir -p /opt/yanban && cp -a " + PKG + "/yanban /opt/yanban/ && "
                    "test -f " + CTXC + "/docker-compose.yml && test -f " + CTXC + "/.env && echo CFG_OK; "
                    "cp -a " + PKG + "/opt/caddy /opt/ 2>/dev/null; cp -a " + PKG + "/opt/yanban/certs /opt/yanban/ 2>/dev/null; "
                    "ls -1 /opt/yanban | head -6; grep -c 'GLM_API_KEY' " + CTXC + "/.env")
        print("P2 配置落位 rc=%d\n    %s" % (rc2, o2.replace("\n", " | ")[:300]))
        # 🔴 上面只 grep 了 .env 里键名出现次数，没有 cat 它——密钥不进日志。
        ok = "CFG_OK" in o2
        st.update({"snap": snap[0], "cfg_ok": ok})
        save(st)
        print("判读｜compose/.env 就位=%s｜快照目录=%s ⇒ DEPLOY_RC=%d" % (ok, snap[0], 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "volumes":
        o, rc = r("cd " + CTXC + " && docker compose config --quiet && echo COMPOSE_VALID; "
                  "for v in yanban_leader-data yanban_leader-companion-data yanban_shared-logs; do "
                  "docker volume create $v >/dev/null && echo VOL=$v; done; docker volume ls | grep yanban | head -6", to=300)
        print("V1 %s" % o.replace("\n", " | "))
        ok = "COMPOSE_VALID" in o and o.count("VOL=") >= 3
        print("判读｜compose 语法过+三颗卷就位=%s ⇒ DEPLOY_RC=%d" % (ok, 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "restore":
        snap = st.get("snap", "")
        if not snap:
            print("🔴 状态里没有快照目录（先跑 --step place）⇒ DEPLOY_RC=2")
            return 2
        # 🔴 不用 `docker run alpine` 当拷贝助手：这台机连不上 docker hub
        #    （实测 `registry-1.docker.io … dial tcp: i/o timeout`）。命名卷本来就落在
        #    /var/lib/docker/volumes/<卷>/_data，我们是 root，直接 cp -a 即可，且此刻还没有容器在用它。
        VD = "/var/lib/docker/volumes"
        pairs = [("%s/data" % snap, "yanban_leader-data"),
                 ("%s/companion_data" % snap, "yanban_leader-companion-data")]
        allok = True
        for src, vol in pairs:
            o, rc = r("test -d %s && cp -a %s/. %s/%s/_data/ && echo COPIED; "
                      "echo SRC_N=$(find %s -type f | wc -l) DST_N=$(find %s/%s/_data -type f | wc -l)"
                      % (src, src, VD, vol, src, VD, vol), to=900)
            kv = dict(__import__("re").findall(r"(SRC_N|DST_N)=(\d+)", o))
            same = kv.get("SRC_N") == kv.get("DST_N") and kv.get("SRC_N") not in (None, "0")
            print("R1 %s → %s：%s｜文件数 源=%s 卷=%s 等=%s"
                  % (src, vol, "COPIED" if "COPIED" in o else ("🔴 " + o[:160]),
                     kv.get("SRC_N"), kv.get("DST_N"), same))
            allok = allok and "COPIED" in o and same
        o2, rc2 = r("cp -a %s/yanban_shared-logs/_data/. /var/lib/docker/volumes/yanban_shared-logs/_data/ && echo LOGS_OK; "
                    "cat /var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_*.jsonl 2>/dev/null | wc -l" % PKG, to=300)
        audit = o2.splitlines()[-1].strip() if o2 else ""
        print("R2 审计账本：%s｜行数=%s（基线 ≥%d）" % ("LOGS_OK" if "LOGS_OK" in o2 else "🔴" + o2[:120], audit, BASE["audit_min"]))
        allok = allok and "LOGS_OK" in o2 and audit.isdigit() and int(audit) >= BASE["audit_min"]
        st.update({"restored_at": time.strftime("%F %T"), "audit_after_restore": audit})
        save(st)
        print("判读｜三块都灌好且账本达标=%s ⇒ DEPLOY_RC=%d" % (allok, 0 if allok else 1))
        return 0 if allok else 1

    if a.step == "start":
        o, rc = r("cd " + CTXC + " && docker compose up -d 2>&1 | tail -10; sleep 12; "
                  "docker ps --format '{{.Names}} {{.Status}}' | grep yanban | sort", to=900)
        print("S1 compose up rc=%d\n    %s" % (rc, o.replace("\n", "\n    ")[:700]))
        n = len([x for x in o.splitlines() if x.startswith("yanban-") and "Up" in x])
        print("判读｜在跑的 yanban 容器=%d/7 ⇒ DEPLOY_RC=%d" % (n, 0 if n >= 7 else 1))
        st.update({"started_at": time.strftime("%F %T"), "up_n": n})
        save(st)
        return 0 if n >= 7 else 1

    if a.step == "verify":
        py = ("import sqlite3, glob, os, importlib, json\n"
              "out = {}\n"
              "c = sqlite3.connect('file:/app/data/yanban.db?mode=ro', uri=True)\n"
              "out['counts'] = {t: c.execute('select count(*) from ' + t).fetchone()[0] for t in " + json.dumps(list(BASE)[:3]) + "}\n"
              # 🔴 必须用与基线同一把尺：老机那 29 是 `find -type f | wc -l`（递归文件数），
              #    上一版这里用 os.listdir 数**顶层条目**得到 2（matrix/ 与 papers/ 两个目录），
              #    于是把一次正确的迁移判成"数据少了"。派生物不核对取数口径就会自欺。
              "out['companion_data'] = sum(len(fs) for _, _, fs in os.walk('/app/companion/data')) if os.path.isdir('/app/companion/data') else -1\n"
              "out['companion_py'] = len(glob.glob('/app/companion/**/*.py', recursive=True))\n"
              "out['audit'] = sum(1 for f in glob.glob('/app/logs/amp_access_*.jsonl') for _ in open(f, errors='replace'))\n"
              "bad = []\n"
              "for m in ['pymupdf', 'fitz']:\n"
              "    try:\n"
              "        importlib.import_module(m)\n"
              "    except Exception as ex:\n"
              "        bad.append(m + ':' + type(ex).__name__)\n"
              "out['mods_fail'] = bad or 'none'\n"
              "print(json.dumps(out, ensure_ascii=False))\n")
        b = base64.b64encode(py.encode()).decode()
        o, rc = r("echo " + b + " | base64 -d | docker exec -i yanban-leader-1 python3 -", to=300)
        print("K1 leader 容器内现读（只读连接 mode=ro）rc=%d\n    %s" % (rc, o[:500]))
        try:
            d = json.loads(o.strip().splitlines()[-1])
        except Exception:
            print("🔴 读数解析失败 ⇒ DEPLOY_RC=2")
            return 2
        o2, _ = r("docker exec yanban-leader-1 sh -c 'for p in /health /.well-known/agent-card.json; do "
                  "printf \"%s=\" $p; python3 -c \"import http.client as h; k=h.HTTPConnection(\\\"127.0.0.1\\\",8041,timeout=8); "
                  "k.request(\\\"GET\\\",\\\"'$p'\\\"); print(k.getresponse().status)\" 2>&1 | tail -1; done'; "
                  "docker exec yanban-literature-1 sh -c 'python3 -c \"import http.client as h; "
                  "k=h.HTTPConnection(\\\"127.0.0.1\\\",8031,timeout=8); k.request(\\\"GET\\\",\\\"/.well-known/agent-card.json\\\"); "
                  "print(\\\"lit_card=\\\", k.getresponse().status)\"' 2>&1 | tail -1", to=300)
        print("K2 服务面\n    %s" % o2.replace("\n", " | ")[:400])
        o3, _ = r("docker inspect -f '{{range .Mounts}}{{.Destination}}({{.Type}});{{end}}' yanban-leader-1")
        checks = {
            "三张表逐项等于基线": d.get("counts") == {k: BASE[k] for k in ("projects", "papers", "messages")},
            "companion_data 29 项": d.get("companion_data") == BASE["companion_data"],
            "companion 树 47 个 .py": d.get("companion_py") == BASE["companion_py"],
            "审计行数不减": int(d.get("audit") or 0) >= BASE["audit_min"],
            "pymupdf/fitz 可用": d.get("mods_fail") == "none",
            "leader health=200": "200" in (o2.split("/health=")[1][:6] if "/health=" in o2 else ""),
            "leader card=200": "200" in (o2.split("agent-card.json=")[1][:6] if "agent-card.json=" in o2 else ""),
            "在册伙伴 card=200": "lit_card= 200" in o2 or "lit_card=200" in o2,
            "两棵数据都在卷上": "/app/data(volume)" in o3 and "/app/companion/data(volume)" in o3,
        }
        for k, v in checks.items():
            print("   %-26s %s" % (k, "✅" if v else "🔴"))
        ok = all(checks.values())
        print("判读｜新机部署 %d/%d 项过 ⇒ DEPLOY_RC=%d%s"
              % (sum(checks.values()), len(checks), 0 if ok else 1,
                 "" if ok else "  ⇒ 别动老机，先修新机这一侧"))
        st.update({"verify": {k: bool(v) for k, v in checks.items()}, "verify_raw": d, "at": time.strftime("%F %T")})
        save(st)
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

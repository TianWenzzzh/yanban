# -*- coding: utf-8 -*-
"""轮 302 S6：拿新镜像做一次**真实 recreate 演练**——先非在册伙伴，再在册伙伴，最后 leader。

为什么必须演练而不是只 build：build 绿只证明镜像能构建，不证明「recreate 之后服务还在、数据还在、
审计还在长」。轮 301 那次线上故障就是「单文件 cp 进旧依赖树」这种没演练过的动作造成的。
挂卷之后 leader 的 recreate 第一次变得可承受——本脚本顺手把这条也验一遍（这是持久性的终验）。

步进（--step，状态存 /root/backup/r303_recreate_state.json）：
  preflight  现读该服务的镜像/健康/关键读数（伙伴：health＋card＋可 import；leader：五张表行数＋
             companion_data 文件数＋审计行数），并确认 `yanban-<svc>:r302prev` 锚点在
  apply      把测试镜像 retag 成 `yanban-<svc>:latest` → `docker compose -f docker-compose.yml
             up -d --no-deps --force-recreate <svc>`（🔴 必须 --no-deps：leader depends_on 四颗，
             不带它会把别的伙伴一起卷进来）
  postcheck  与 preflight 逐项对账；任一不满足 ⇒ 打印「走 rollback」并 RC=1
  rollback   retag `r302prev` 回 latest → 再 recreate → 复读（回滚本身也要出证据）
判线（跑前写死）：
  · 伙伴：health=200 ∧ card=200（在册那颗）∧ `/app/companion` 树 47 个 .py ∧ `import pymupdf` OK
    ∧ 审计行数 ≥ 基线（同一份 shared-logs 卷，不该减）
  · leader：projects/papers/messages 三张表行数**逐项等于基线** ∧ companion_data 文件数等于基线
    ∧ health/card=200 ∧ 审计不减 ⇒ 这才算「挂卷真的兜住了 recreate」
退出码：0=该步通过｜1=判据不满足（提示走 rollback）｜2=通道/工具坏了。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_snapshot_r302 as ds  # noqa: E402

COMPOSE_DIR = "/opt/yanban/yanban"
COMPOSE = COMPOSE_DIR + "/docker-compose.yml"
STATE = "/root/backup/r303_recreate_state.json"
TEST_TAG = "yanban-partner-r302test"
TABLES = ["projects", "papers", "messages"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True, choices=["preflight", "apply", "postcheck", "rollback"])
    ap.add_argument("--svc", required=True, choices=["leader", "literature", "writing", "experiment", "analysis", "review"])
    a = ap.parse_args()
    svc = a.svc
    ctr = "yanban-%s-1" % svc
    try:
        c = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("🔴 通道不可用 %r ⇒ RECREATE_RC=2" % (e,))
        return 2

    def r(cmd, to=420):
        _, o, e = c.exec_command(cmd, timeout=to)
        out = o.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        return out, e.read().decode("utf-8", "replace").strip(), rc

    def load():
        o, _, rc = r("cat " + STATE + " 2>/dev/null")
        return json.loads(o) if rc == 0 and o.startswith("{") else {}

    def save(d):
        ch = c.get_transport().open_session()
        ch.exec_command("cat > " + STATE)
        ch.sendall(json.dumps(d, ensure_ascii=False, indent=1).encode())
        ch.shutdown_write()
        return ch.recv_exit_status()

    st = load()
    per = st.setdefault(svc, {})

    def in_ctr(py, to=120):
        b = base64.b64encode(py.encode()).decode()
        return r("echo " + b + " | base64 -d | docker exec -i " + ctr + " python3 -", to=to)

    def codes(port, paths):
        py = ("import http.client as h\n"
              "for p in %r:\n"
              "    try:\n"
              "        k = h.HTTPConnection('127.0.0.1', " + str(port) + ", timeout=8)\n"
              "        k.request('GET', p)\n"
              "        print(p, k.getresponse().status)\n"
              "    except Exception as ex:\n"
              "        print(p, 'ERR', type(ex).__name__)\n" % (paths,))
        o, _, _ = in_ctr(py)
        return o.replace("\n", " | ")

    def counts():
        py = ("import sqlite3\n"
              "c = sqlite3.connect('file:/app/data/yanban.db?mode=ro', uri=True)\n"
              "out = []\n"
              "for t in " + json.dumps(TABLES) + ":\n"
              "    out.append(t + '=' + str(c.execute('select count(*) from ' + t).fetchone()[0]))\n"
              "print(' '.join(out))\n")
        o, _, rc = in_ctr(py)
        return o if rc == 0 and "=" in o else "(取不到 rc=%d)" % rc

    def audit_total():
        o, _, _ = r("cat /var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_*.jsonl 2>/dev/null | wc -l")
        return o or "0"

    def tree_n():
        o, _, _ = r("docker exec " + ctr + " sh -c 'cd /app/companion 2>/dev/null && find . -name \"*.py\" | wc -l'")
        return o

    def mods():
        py = ("import importlib\n"
              "for m in ['pymupdf', 'fitz']:\n"
              "    try:\n"
              "        importlib.import_module(m)\n"
              "        print(m, 'OK')\n"
              "    except Exception as ex:\n"
              "        print(m, 'FAIL', type(ex).__name__)\n")
        o, _, _ = in_ctr(py)
        return o.replace("\n", " | ")

    if a.step == "preflight":
        o, _, _ = r("docker inspect -f 'img={{.Image}} running={{.State.Running}} started={{.State.StartedAt}}' " + ctr)
        print("P0 %s" % o)
        o2, _, _ = r("docker images --format '{{.Repository}}:{{.Tag}}' | grep -E 'yanban-%s:(r302prev|latest)$' | tr '\\n' ' '" % svc)
        print("P1 镜像标签=%s（r302prev 必须在，否则不许动）" % (o2 or "(只有 latest)"))
        port = {"leader": 8041, "literature": 8031}.get(svc, {"writing": 8034, "experiment": 8032,
                                                             "analysis": 8033, "review": 8035}[svc])
        print("P2 端口 %d：%s" % (port, codes(port, ["/health", "/.well-known/agent-card.json"])))
        print("P3 companion 树=%s 个 .py｜P4 依赖=%s" % (tree_n(), mods()))
        base = {"audit": audit_total()}
        if svc == "leader":
            base["counts"] = counts()
            o3, _, _ = r("docker exec " + ctr + " sh -c 'find /app/companion/data -type f | wc -l'")
            base["companion_data"] = o3
            o4, _, _ = r("docker inspect -f '{{range .Mounts}}{{.Destination}}{{end}}' " + ctr)
            base["mounts"] = o4
        print("P5 基线=%s" % json.dumps(base, ensure_ascii=False))
        has_prev = "yanban-%s:r302prev" % svc in o2
        ok = has_prev and base.get("audit", "0") != "0"
        per.update({"base": base, "port": port, "has_prev": has_prev})
        save(st)
        print("判读｜preflight=%s ⇒ RECREATE_RC=%d" % (ok, 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "apply":
        if not per.get("has_prev"):
            print("🔴 没有 r302prev 回滚锚点 ⇒ 不动这个服务（先跑 --step anchor）")
            return 1
        o, e, rc = r("docker tag %s yanban-%s:latest && echo TAG_OK" % (TEST_TAG, svc))
        print("A1 retag rc=%d %s" % (rc, (o + e)[:80]))
        if rc:
            return 2
        o2, e2, rc2 = r("cd " + COMPOSE_DIR + " && docker compose -f " + COMPOSE +
                        " up -d --no-deps --force-recreate " + svc + " 2>&1 | tail -6", to=600)
        print("A2 compose up rc=%d\n    %s" % (rc2, (o2 + e2).replace("\n", "\n    ")[:400]))
        time.sleep(8)
        o3, _, _ = r("docker inspect -f 'running={{.State.Running}} img={{.Image}} started={{.State.StartedAt}}' " + ctr)
        print("A3 现状=%s" % o3)
        per.update({"recreated_at": time.strftime("%F %T")})
        save(st)
        return 0 if rc2 == 0 and "running=true" in o3 else 1

    if a.step == "postcheck":
        base = per.get("base", {})
        port = per.get("port", 8041 if svc == "leader" else 8031)
        cd = codes(port, ["/health", "/.well-known/agent-card.json"])
        print("K1 端口 %d：%s" % (port, cd))
        print("K2 companion 树=%s（基线 47）｜K3 依赖=%s" % (tree_n(), mods()))
        print("K4 审计行数：基线=%s 现在=%s" % (base.get("audit"), audit_total()))
        checks = {"health=200": "200" in cd.split("/health")[-1][:8] if "/health" in cd else False,
                  "card=200": "200" in cd.split("agent-card.json")[-1][:8] if "agent-card" in cd else False,
                  "companion 树 47": tree_n() == "47",
                  "pymupdf 在镜像里": "pymupdf OK" in mods(),
                  "审计不减": int(audit_total() or 0) >= int(base.get("audit") or 0)}
        if svc == "leader":
            cur = counts()
            print("K5 表行数：基线[%s] 现在[%s]" % (base.get("counts"), cur))
            o3, _, _ = r("docker exec " + ctr + " sh -c 'find /app/companion/data -type f | wc -l'")
            print("K6 companion/data 文件数：基线=%s 现在=%s" % (base.get("companion_data"), o3))
            o4, _, _ = r("docker inspect -f '{{range .Mounts}}{{.Destination}}({{.Type}});{{end}}' " + ctr)
            print("K7 挂载面=%s" % o4)
            checks["三张表逐项等于基线"] = cur == base.get("counts")
            checks["companion_data 文件数等于基线"] = o3 == base.get("companion_data")
            checks["两棵数据都在卷上"] = "/app/data(volume)" in o4 and "/app/companion/data(volume)" in o4
        for k, v in checks.items():
            print("   %-34s %s" % (k, "✅" if v else "🔴"))
        ok = all(checks.values())
        print("判读｜%s postcheck %d/%d ⇒ RECREATE_RC=%d%s"
              % (svc, sum(checks.values()), len(checks), 0 if ok else 1,
                 "" if ok else "  ⇒ 走 --step rollback"))
        return 0 if ok else 1

    if a.step == "rollback":
        o, e, rc = r("docker tag yanban-%s:r302prev yanban-%s:latest && cd %s && docker compose -f %s "
                     "up -d --no-deps --force-recreate %s 2>&1 | tail -4" % (svc, svc, COMPOSE_DIR, COMPOSE, svc), to=600)
        print("X1 回滚 rc=%d %s" % (rc, (o + e).replace("\n", " ")[:220]))
        time.sleep(8)
        o2, _, _ = r("docker inspect -f 'running={{.State.Running}} img={{.Image}}' " + ctr)
        print("X2 回滚后=%s（镜像应为 r302prev 那个 id）" % o2)
        print("X3 读数：health/card=%s｜companion 树=%s｜审计=%s"
              % (codes(per.get("port", 8041), ["/health"]), tree_n(), audit_total()))
        return 0 if "running=true" in o2 else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

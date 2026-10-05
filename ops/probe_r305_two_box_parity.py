# -*- coding: utf-8 -*-
"""轮 305 只读对账：迁移之后**两台机同时在跑**，这里量它们还不同源、有没有在分客流。

为什么要这一台仪器：轮 304 把整面研伴搬到新机（同学那台 2GiB）并验到 9/9，但老机没有下线——
于是线上第一次出现"同一份数据两个活副本"。切机（未决 66）要拍板，依据不能是"应该一样吧"：
① 两边三张表逐项相等吗（数据有没有分叉）；② 两边的审计台账各多少行（访客有没有真被分掉，
这决定老机是"闲置副本"还是"还在接流量的生产机"）；③ 字节面 db sha 相等吗 ⇒ **只申报不判红**：
新机 8041 对外可达后任何一次真实写入都会让它合法地不等，把"sha 相等"钉成判据就是拿仪器去赌世界的巧合。
④ 新机有没有周期快照（耐久性与老机齐平，这是本轮装 cron 的回读证据，不靠"我记得装了"）。

全程只读：SQLite 一律 `mode=ro`；不 `docker cp`、不写 /root、不动 crontab、不 restart 任何容器。
退出码：0=两边都取到且硬判据全等｜1=取到但判据不满足（数据已分叉或耐久性不齐）｜2=任一边取不到（测不了≠没问题）。
"""
import base64
import json
import sys

sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
import paramiko  # noqa: E402

BOXES = [
    ("老机", None, None),
    ("新机", "47.95.252.83", "E:/AIC智能体迁移包/输出/_scratch/keys/r304_newbox_ed25519"),
]
CTR = "yanban-leader-1"
TABLES = ["projects", "papers", "messages"]

# 容器内一次 python 调用取字节面 + 表行数：sha 只读打开、sqlite 走 mode=ro，不碰产品的连接工厂
PY = ("import hashlib, json, sqlite3\n"
      "out = {}\n"
      "f = open('/app/data/yanban.db', 'rb')\n"
      "out['db_sha'] = hashlib.sha256(f.read()).hexdigest()[:12]\n"
      "f.close()\n"
      "c = sqlite3.connect('file:/app/data/yanban.db?mode=ro', uri=True)\n"
      "for t in " + repr(TABLES) + ":\n"
      "    out[t] = c.execute('select count(*) from ' + t).fetchone()[0]\n"
      "print(json.dumps(out))\n")


def open_box(host, key):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    if key:
        c.connect(host, username="root", key_filename=key, timeout=30,
                  allow_agent=False, look_for_keys=False)
    else:
        from run_blind_eval import HOST, password
        c.connect(HOST, username="root", password=password(), timeout=40,
                  banner_timeout=180, auth_timeout=90)
    return c


def first(tok):
    return tok.split()[0] if tok.split() else "?"


def read_box(name, host, key):
    c = open_box(host, key)

    def r(cmd, to=120):
        _, o, er = c.exec_command(cmd, timeout=to)
        txt = o.read().decode("utf-8", "replace").strip()
        e2 = er.read().decode("utf-8", "replace").strip()
        return txt + (("  ⏎E:" + e2.replace("\n", " ⏎")) if e2 else ""), o.channel.recv_exit_status()

    b = base64.b64encode(PY.encode()).decode()
    o, rc = r("echo " + b + " | base64 -d | docker exec -i " + CTR + " python3 -")
    try:
        d = json.loads(o.splitlines()[-1])
    except Exception:  # noqa: BLE001 — 取不到就是取不到，交回调用方判 RC=2
        d = {"_raw": o[:160]}
    d["comp_files"] = first(r("docker exec " + CTR + " sh -c 'find /app/companion/data -type f | wc -l'")[0])
    d["comp_py"] = first(r("docker exec " + CTR +
                           " sh -c 'cd /app/companion 2>/dev/null && find . -name \"*.py\" | wc -l'")[0])
    d["audit"] = first(r("cat /var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_*.jsonl 2>/dev/null "
                         "| wc -l")[0])
    d["n_yanban"] = first(r("docker ps --format '{{.Names}}' | grep -c '^yanban-'")[0])
    d["snap"] = first(r("crontab -l 2>/dev/null | grep -c yanban_data_snapshot.sh")[0])
    d["snap_dir"] = first(r("ls -1d /root/backup/yanban_data_* 2>/dev/null | grep -v tar.gz | tail -1")[0])
    d["avail_mb"] = first(r("awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo")[0])
    d["since"] = first(r("docker inspect -f '{{.State.StartedAt}}' " + CTR)[0])
    d["_rc"] = rc
    c.close()
    return d


def main() -> int:
    rows = {}
    for name, host, key in BOXES:
        try:
            rows[name] = read_box(name, host, key)
        except Exception as e:  # noqa: BLE001
            print("🔴 %s 通道/读数不可用 %r ⇒ PARITY_RC=2" % (name, e))
            return 2
    a, b = rows["老机"], rows["新机"]
    keys = ["db_sha"] + TABLES + ["comp_files", "comp_py", "audit", "n_yanban",
                                  "snap", "avail_mb", "since"]
    print("%-12s %-22s %-22s %s" % ("读数", "老机 47.114.38.125", "新机 47.95.252.83", "同/异"))
    for k in keys:
        va, vb = str(a.get(k)), str(b.get(k))
        print("%-12s %-22s %-22s %s" % (k, va, vb, "=" if va == vb else "≠"))
    if a.get("_rc") or b.get("_rc"):
        print("🔴 容器内取数返回非零（老 rc=%s 新 rc=%s，原文 %r / %r）⇒ PARITY_RC=2"
              % (a.get("_rc"), b.get("_rc"), a.get("_raw"), b.get("_raw")))
        return 2

    checks = {
        "三张表逐项相等（数据未分叉）": all(a[t] == b[t] for t in TABLES),
        "companion_data 文件数相等": a["comp_files"] == b["comp_files"],
        "companion 树 47 个 .py 两边一致": a["comp_py"] == b["comp_py"] == "47",
        "两边 yanban 容器数都是 7": a["n_yanban"] == b["n_yanban"] == "7",
        "新机已装周期快照（cron 计数=1）": b["snap"] == "1",
        "新机有快照目录落盘": b["snap_dir"].startswith("/root/backup/yanban_data_"),
    }
    for k, v in checks.items():
        print("   %-38s %s" % (k, "✅" if v else "🔴"))
    ok = all(checks.values())
    print("申报｜db sha 两边%s（%s vs %s）⇒ 只登记不判红；"
          "审计行数 老=%s 新=%s（各记本机自己的台账，不等不等于分叉）"
          % ("相等" if a["db_sha"] == b["db_sha"] else "不等", a["db_sha"], b["db_sha"], a["audit"], b["audit"]))
    print("判读｜硬判据 %d/%d ⇒ PARITY_RC=%d" % (sum(checks.values()), len(checks), 0 if ok else 1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

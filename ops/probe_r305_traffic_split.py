# -*- coding: utf-8 -*-
"""轮 305 只读申报：两台机各自的审计台账**最近还在不在长**——这是切机（未决 66）的时间证据。

为什么单开一台：轮 305 的对账尺量到"老机 126 行 / 新机 117 行"，两个数本身不说明谁在被调用
（117 只是迁移那一刻的抄本）。要判"老机是闲置副本还是还在接流量的生产机"，看的是**每行自己的时间戳**：
同一台机上"最后一行距今多久 + 最近 6/24 小时各几行"才是流量归属，跨机比行数不是。

台账真实形状（这一版是先量过形状才写的尺子；第一版按 `time`/`caller`/`method` 取，两台都取到 0 行、
只印出"未测"——没量过形状就写判据必然这样，故把形状钉在这里）：
  `/var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_<service>.jsonl` 一颗服务一个文件
  每行一个 JSON：`schema_version` / `log_id` / `log_type` / `timestamp`（ISO-8601 带 Z，**键名不是 time/ts**）
  / `aic` / `body.request.{method,url,route}` / `body.durationMs` ⇒ 调用方身份在**文件名**里，行内没有 caller。

只读：`glob` + 逐行 `json.loads`，只取 `timestamp` 一个字段，其余（aic、log_id、route、将来新增的键）
一律不外带 ⇒ 台账里若出现凭据类内容也不会被打印。不写、不 restart、不碰容器。
判读=**申报制**：这台仪器不出"该不该下线老机"的结论，只出时间分布，拍板在人那边
（所以没有"红"的分支，只有"取到 / 取不到"；两台机各读各的时钟，跨机不直接比绝对时刻）。
退出码：0=两边都取到（无论分布长什么样）｜2=任一边通道或台账不可读。
"""
import json
import sys
import time

sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
import paramiko  # noqa: E402

BOXES = [
    ("老机 47.114.38.125", None, None),
    ("新机 47.95.252.83", "47.95.252.83", "E:/AIC智能体迁移包/输出/_scratch/keys/r304_newbox_ed25519"),
]
LEDGER = "/var/lib/docker/volumes/yanban_shared-logs/_data"
PY_SRC = """
import calendar, glob, json, os, time
now = time.time()
out = {"now": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "files": [], "bad_lines": 0}
for p in sorted(glob.glob(__GLOB__)):
    svc = os.path.basename(p)[len("amp_access_"):-len(".jsonl")]
    ts = []
    recent = {}
    n = 0
    for ln in open(p, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            out["bad_lines"] += 1
            continue
        n += 1
        t = d.get("timestamp")
        if isinstance(t, str) and len(t) >= 19:
            try:
                e = calendar.timegm(time.strptime(t[:19], "%Y-%m-%dT%H:%M:%S"))
            except Exception:
                continue
            ts.append(e)
            if now - e <= 24 * 3600:
                who = "%s|%s" % (str(d.get("aic"))[:26], str(((d.get("body") or {}).get("request") or {}).get("route")))
                recent[who] = recent.get(who, 0) + 1
    f = {"svc": svc, "n": n, "no_ts": n - len(ts), "recent": sorted(recent.items())}
    if ts:
        mx = max(ts)
        f.update(last=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(mx)),
                 age_h=round((now - mx) / 3600.0, 1),
                 h6=sum(1 for x in ts if now - x <= 6 * 3600),
                 h24=sum(1 for x in ts if now - x <= 24 * 3600))
    else:
        f.update(last=None, age_h=None, h6=0, h24=0)
    out["files"].append(f)
out["total"] = sum(f["n"] for f in out["files"])
print(json.dumps(out))
"""

PY = PY_SRC.replace("__GLOB__", repr(LEDGER + "/amp_access_*.jsonl"))


def open_box(host, key):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    if key:
        c.connect(host, username="root", key_filename=key, timeout=30, allow_agent=False, look_for_keys=False)
    else:
        from run_blind_eval import HOST, password
        c.connect(HOST, username="root", password=password(), timeout=40, banner_timeout=180, auth_timeout=90)
    return c


def main() -> int:
    got = {}
    for name, host, key in BOXES:
        try:
            c = open_box(host, key)
        except Exception as e:  # noqa: BLE001
            print("🔴 %s 连不上 %r ⇒ TRAFFIC_RC=2" % (name, e))
            return 2
        ch = c.get_transport().open_session()
        ch.exec_command("cat > /tmp/r305_t.py")
        ch.sendall(PY.encode())
        ch.shutdown_write()
        ch.recv_exit_status()
        _, o, er = c.exec_command("python3 /tmp/r305_t.py; ec=$?; rm -f /tmp/r305_t.py; exit $ec", timeout=120)
        txt = o.read().decode("utf-8", "replace")
        err = er.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        c.close()
        if rc != 0 or not txt.strip():
            print("🔴 %s 台账取不到 rc=%d %r ⇒ TRAFFIC_RC=2" % (name, rc, (txt + " " + err)[:200]))
            return 2
        try:
            got[name] = json.loads(txt.splitlines()[-1])
        except Exception as e:  # noqa: BLE001
            print("🔴 %s 返回不是预期 JSON %r (%r) ⇒ TRAFFIC_RC=2" % (name, e, txt[:160]))
            return 2

    for name, d in got.items():
        print("── %s｜台账 %d 行 / %d 颗服务｜该机时钟 %s｜JSON 解析失败 %d 行｜无时间戳 %d 行"
              % (name, d["total"], len(d["files"]), d["now"], d["bad_lines"],
                 sum(f["no_ts"] for f in d["files"])))
        print("   %-16s %6s %-22s %8s %5s %5s" % ("service(=文件名)", "行数", "最后一行", "距今h", "6h", "24h"))
        for f in sorted(d["files"], key=lambda x: x["svc"]):
            print("   %-16s %6s %-22s %8s %5s %5s"
                  % (f["svc"], f["n"], f["last"] or "(无)",
                     "-" if f["age_h"] is None else f["age_h"], f["h6"], f["h24"]))
        for f in sorted(d["files"], key=lambda x: x["svc"]):
            for who, cnt in f["recent"]:
                print("     近24h落账 %-16s <- aic=%-26s route=%s × %d 次"
                      % (f["svc"], who.split("|")[0], who.split("|")[1] or "(空)", cnt))
        ages = [f["age_h"] for f in d["files"] if f["age_h"] is not None]
        print("   小结：最近一次落账距今 %s 小时｜近 24 小时新增 %d 行｜近 6 小时新增 %d 行"
              % (("%.1f" % min(ages)) if ages else "未测",
                 sum(f["h24"] for f in d["files"]), sum(f["h6"] for f in d["files"])))
    print("申报｜以上只出时间分布，不出「该不该下线老机」的结论；两台机时钟各读各的 ⇒ TRAFFIC_RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

r"""轮 299 伙伴容器字节核对：本地仓里的 partner 代码 vs **容器里真在跑的那份**（只读，零改动）。

为什么必须有这台（现读）：`check_cloud_drift.py` 的比对集合从 `sync_cloud.py` 的打包清单解析，
只覆盖 leader；伙伴容器（literature/experiment/…）的代码是 `Dockerfile.partner` 里 `COPY` 进镜像的，
本轮为了让登记入口发卡用的是 `docker cp` + `docker restart`（与 leader 同款通道）。
⇒ 后果写死在这里：**任何一次 `docker compose up -d`/recreate 都会把容器退回镜像里的旧字节**，
   而 leader 侧的 drift 全绿不会告诉我们。这台核对器就是那条缺失的哨兵。

判据（跑前写死）：
  D1 逐容器现读 `/app/<file>` 的 sha256 前 12，与本地仓同名文件比对，按容器分组报「一致 n/m」。
  D2 只读：`docker exec sha256sum`（不 cp、不写、不重启）；容器不在场单独报 `GONE`（不并入分母）。
  D3 判线：任一个**在册智能体**（当前＝literature，见平台发现证据）的容器与本地不一致 ⇒ RC=1
     （线上不是仓里那份，读数一律要带这条）；非在册伙伴不一致只申报不判红（RC=0）——
     🔴 不为了全绿把范围放宽：把"在册"那颗单独钉住才是打分相关的那一格。
  D4 顺带申报脆弱性：每次运行都打印「cp 通道＝recreate 会退回镜像版」这一句，防止下次忘记。
D5 🔴 悬崖申报（轮 299 实测；措辞已被备份台 E3 与资产台 W2 **改口**过一次，别再抄回旧那句）：
   leader 的 `/app/data` 整棵**只活在容器可写层**——现读 17M：`yanban.db` 13,332,480 字节
   （sha c6c4bf659cd8）+ `-wal` 0 + `-shm` 32,768 + `knowledge/` 757 项 3.3M，`docker inspect
   yanban-leader-1` 的 Mounts 却只有 `yanban_shared-logs -> /app/logs`。
   🔴 而**镜像里根本没有 /app/data**（资产台 W2 现读 `NO_DATA_DIR`；build context 现算出
   `/opt/yanban`，其中 `yanban/data` 不存在，且 `/opt/yanban` 不是 git 仓 ⇒ 仓里被跟踪的
   `data/yanban.db` 从没进过镜像）。⇒ 一次 `--force-recreate` 的后果**不是**「退回镜像里那份开发库」，
   而是整棵消失，随后 `companion/db.py:107 path.parent.mkdir(parents=True, exist_ok=True)` +
   `:112 conn.executescript(SCHEMA)` 会**静默建一份空库**：890 项目／2,709 消息／3,852 篇全清零，
   而启动日志看着是干净的。每次运行都现读 Mounts 里有没有 `/app/data`，缺就大声报。
   另申报：在册伙伴 `yanban-literature-1` 容器与镜像都**没有** `/app/data`（它不带库），
   它的风险形状是 D4 那种「cp 进去的代码被 recreate 退回镜像版」，与 leader 的「数据整棵消失」不同因。
D6 🔴 companion 树的**集合**对账（轮 302 加，根因来自轮 301 那次线上事故）：逐文件 sha 只盯得住
   「同名文件内容不一样」，盯不住「容器里整棵树少 14 个 .py」——那次 `docker cp` 单个
   `literature_partner.py` 进 33 个文件的旧树，`from companion.intent.extractor import capture_topic`
   直接 ImportError，服务反复重启。⇒ 这台把本地 `companion/**/*.py` 与容器同名集合作差。
退出码（轮 302 拆因，之前"漂移"和"隐患未修"共用 1 会让下一轮误读）：
   0=在册伙伴逐文件一致且无隐患申报｜1=**漂移**：线上字节≠仓里那份（要立刻部署）｜
   3=**隐患未修**：数据面没在卷上或 companion 树有缺口（要的是挂卷/补树，不是部署）｜
   2=通道没连上或读不到挂载表（测不了不是线上坏）。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
WATCH = ["partner_base.py", "gateway_compat.py", "literature_partner.py", "acs/acs-literature.json",
         "companion/intent/extractor.py"]
CONTAINERS = {"yanban-literature-1": ["partner_base.py", "gateway_compat.py", "literature_partner.py",
                                      "acs/acs-literature.json", "companion/intent/extractor.py"],
              "yanban-experiment-1": ["partner_base.py", "gateway_compat.py"],
              "yanban-analysis-1": ["partner_base.py", "gateway_compat.py"],
              "yanban-writing-1": ["partner_base.py", "gateway_compat.py"],
              "yanban-review-1": ["partner_base.py", "gateway_compat.py"],
              "yanban-mcp-gateway-1": ["partner_base.py"]}
LIVE = "yanban-literature-1"   # 平台登记的那颗（discover 证据里的 aic 就住在这）


def main() -> int:
    try:
        import paramiko
        sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
        # 轮 304：目标机唯一权威＝data_snapshot_r302（生产机＝新机），这里不写第二份 IP
        import data_snapshot_r302 as ds
        HOST, KEY = ds.endpoint()
    except Exception as e:
        print("🔴 通道不可用 %r ⇒ PARTNER_DRIFT_RC=2" % (e,))
        return 2
    loc = {}
    for f in WATCH:
        p = REPO / f
        loc[f] = hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.exists() else "ABSENT"
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        kw = {"timeout": 25}
        if KEY:
            kw.update(key_filename=KEY, allow_agent=False, look_for_keys=False)
        else:
            from run_blind_eval import password
            kw["password"] = password()
        c.connect(HOST, username="root", **kw)
    except Exception as e:
        print("🔴 SSH 连不上 %s ⇒ PARTNER_DRIFT_RC=2" % type(e).__name__)
        return 2
    live_bad = 0
    for ctr, files in CONTAINERS.items():
        lst = " ".join("/app/" + f for f in files)
        _, o, e = c.exec_command("docker exec %s sh -c 'for p in %s; do [ -f $p ] && sha256sum $p | cut -c1-12 | tr \"\\n\" \" \" && echo $p || echo \"MISSING $p\"; done'"
                                 % (ctr, lst), timeout=60)
        txt = (o.read().decode("utf-8", "replace") + e.read().decode("utf-8", "replace")).strip()
        got = {}
        if "no such container" in txt.lower() or "not running" in txt.lower():
            print("%-24s GONE（不并入分母）" % ctr)
            continue
        for ln in txt.splitlines():
            parts = ln.split()
            if len(parts) == 2 and parts[0] == "MISSING":
                got[parts[1].replace("/app/", "")] = "MISSING"
            elif len(parts) == 2:
                got[parts[1].replace("/app/", "")] = parts[0]
        same = [f for f in files if got.get(f) == loc.get(f)]
        bad = [f for f in files if got.get(f) != loc.get(f)]
        print("%-24s 一致 %d/%d%s" % (ctr, len(same), len(files),
                                      ("  不一致=" + ",".join(bad)) if bad else ""))
        for f in bad:
            print("      %s 容器=%s 本地=%s" % (f, got.get(f), loc.get(f)))
        if ctr == LIVE and bad:
            live_bad = len(bad)
    _, o, _ = c.exec_command("docker inspect yanban-leader-1 --format '{{json .Mounts}}'", timeout=40)
    raw = o.read().decode("utf-8", "replace").strip()
    try:
        dests = {m.get("Destination") for m in json.loads(raw)}
        if not dests:
            raise ValueError("空 Mounts")
    except Exception as ex:
        # 🔴 读不到挂载表 ⇒ 测不了（RC=2），绝不能让它顺着走到「不在卷上」那条判红里。
        print("D5｜🔴 Mounts 读不到（%s: %r，原文前 120=%r）⇒ PARTNER_DRIFT_RC=2（测不了≠悬崖不存在）"
              % (type(ex).__name__, str(ex)[:80], raw[:120]))
        c.close()
        return 2
    data_on_volume = "/app/data" in dests
    comp_on_volume = "/app/companion/data" in dests
    print("D5｜leader 的 Mounts 目的地=%s ⇒ /app/data 在卷上=%s｜/app/companion/data 在卷上=%s"
          % (sorted(x for x in dests if x), data_on_volume, comp_on_volume))
    if not (data_on_volume and comp_on_volume):
        print("D5｜🔴 悬崖未闭合：`/app/data`（17M：yanban.db 13,332,480 字节 + knowledge/ 757 项）与"
              " 轮 302 新量的 `/app/companion/data`（17M：matrix/ + papers/ 现读 29 个文件）都只在容器**可写层**，"
              "而镜像里**根本没有这两个目录**（W2 现读 NO_DATA_DIR；轮 302 现读同一形状）"
              "⇒ 一次 recreate = 整棵消失，随后 companion/db.py:107/112 mkdir+executescript 静默建空库"
              "（启动日志看着干净）。此项属**隐患未修**（RC=3），与「线上字节≠仓里那份」的漂移（RC=1）分档。")

    # D6 🔴 整棵 companion 树的**集合**对账（轮 301 事故根因：容器里 33 个 .py、本地 47 个，
    #    单文件 cp 一个依赖就 ImportError 反复重启；逐文件 sha 那几台看不见这种缺口）。
    loc_tree = sorted(str(p.relative_to(REPO / "companion")).replace("\\", "/")
                      for p in (REPO / "companion").rglob("*.py"))
    _, o, e = c.exec_command("docker exec %s sh -c 'cd /app/companion 2>/dev/null && find . -name \"*.py\" "
                             "| sed \"s|^\\./||\" | sort'" % LIVE, timeout=90)
    ctr_tree = sorted(x.strip() for x in (o.read().decode("utf-8", "replace") + "\n"
                                          + e.read().decode("utf-8", "replace")).splitlines() if x.strip())
    missing = [f for f in loc_tree if f not in ctr_tree]
    extra = [f for f in ctr_tree if f not in loc_tree]
    print("D6｜%s 的 companion 树：本地 %d 个 .py｜容器 %d 个｜容器缺 %d｜容器多 %d"
          % (LIVE, len(loc_tree), len(ctr_tree), len(missing), len(extra)))
    if missing:
        print("      缺=" + " ".join(missing[:12]) + (" …" if len(missing) > 12 else ""))
    if extra:
        print("      多=" + " ".join(extra[:12]) + (" …" if len(extra) > 12 else ""))
    tree_bad = bool(missing)
    c.close()
    # 🔴 RC 分两档（轮 302 拍板）：漂移与隐患混在一个 1 里，下一轮就分不清"线上又漂了"和
    #    "那格悬崖还没修"——前者要立刻部署，后者要的是那次挂卷。
    hazard = not (data_on_volume and comp_on_volume) or tree_bad
    if live_bad:
        rc = 1
    elif hazard:
        rc = 3
    else:
        rc = 0
    print("PARTNER_DRIFT_RC=%d（漂移 live_bad=%d｜companion 树缺=%d｜隐患=%s 其中数据在卷=%s/%s）"
          % (rc, live_bad, len(missing), hazard, data_on_volume, comp_on_volume))
    return rc



if __name__ == "__main__":
    # 🔴 必须把返回值交给进程：首跑判定行印的是 PARTNER_DRIFT_RC=1，而外层拿到的 RC 是 0
    #    —— 因为 main() 的返回值被丢了。这类「判红但退出码绿」正是本项目 §0.1 要防的。
    raise SystemExit(main())

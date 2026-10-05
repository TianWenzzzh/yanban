# -*- coding: utf-8 -*-
"""轮 302 S5：把「代码面」也变耐久——对齐构建上下文 → build 一张测试镜像 → 逐项自证。

为什么现在做这个：挂卷之后 recreate 不再清零数据，但**代码仍会退回镜像版**，而镜像是
`COPY ${APP_DIR}/ /app/` 从 `/opt/yanban/yanban` 烤的，那份上下文轮 302 现读 6 个关键文件
与本地**逐件不等**（literature_partner／extractor／partner_base／leader／db／orchestrator）
⇒ 今天 build 出来的是旧码。更糟的是 pymupdf 那一族只活在可写层（当年在容器里 pip 装的），
镜像里根本没有，`check_cloud_drift.py`（只比代码包）与 pytest（在本地跑）两边都看不见它。
本脚本一次闭合两块：上下文对齐 + Dockerfile 里钉住 PyMuPDF 并加**构建期 import 断言**。

步进（每步一条命令，状态存 /root/backup/r303_build_state.json）：
  preflight 🔴（轮 303 加）现读 MemAvailable 与「有没有别的 build 在跑」，不够就**拒绝发 build 命令**。
            同一条门还长在 build 分支内部——因为单独的步骤会被跳过：轮 303 那次 16:04 我就是一个前置
            都没跑就把 build 发出去了，把这台 4G 共享试用机的用户态挤干（leader 8041/80/22 全线无响应）。
  anchor    现读 7 颗服务的镜像 ID 并 retag 成 `*:r302prev`（回滚锚点），写进 state
  ctxbackup 把上下文里**将被覆盖的那些路径**先 tar 到宿主机（只备份要动的，不整棵复制）
  sync      上传本地代码面（companion/ 全树 + 顶层 singles + acs/ + webui/dist + Dockerfile.partner）
            ⇒ 逐文件 sha 对账（本地 == 上下文），并断言上下文里**没有** `yanban/data`
  build     `docker build -f yanban/Dockerfile.partner -t yanban-partner-r302test /opt/yanban`
  verify    起一次性容器（不占端口、不接流量）验：pymupdf/fitz 可 import、companion 树 47 个 .py、
            `capture_topic`/`_topic_ok` 在、`/app/data` **不存在**（烤进开发库就是事故）、
            leader/literature_partner 可 import
  clean     删测试镜像（只在 verify 绿之后）
判线（跑前写死）：sync 后任一文件 sha 不等 ⇒ RC=1；上下文出现 `yanban/data` ⇒ **拒绝 build**（RC=1）；
build 失败 ⇒ RC=1 且不动任何现役容器；verify 任一项不过 ⇒ RC=1 且不进 recreate。
🔴 轮 303 追加一条前置门：MemAvailable < 地板 或 已有别的 build 在跑 ⇒ 拒绝发 build 命令（RC=1，并同时申报
「本次没有发出任何 docker build 命令」）；读不到 /proc/meminfo ⇒ RC=2（**测不了不等于放过**）。
地板的来历＝事故起点可用内存的 2×，不是 build 峰值的测量（峰值未测）——见 BUILD_MIN_AVAIL_MB 上方注释；
`--step selftest` 钉的是「699 必红 / 700 必绿」，防这条门退化成恒红。
退出码：0=该步通过｜1=判据不满足｜2=通道/工具坏了。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_snapshot_r302 as ds  # noqa: E402

CTX = "/opt/yanban/yanban"
LOCAL = r"E:\AIC智能体迁移包\code\yanban"
TEST_TAG = "yanban-partner-r302test"
STATE = "/root/backup/r303_build_state.json"
SERVICES = ["leader", "literature", "experiment", "analysis", "writing", "review", "mcp-gateway"]
SINGLES = ["llm.py", "sources.py", "leader.py", "leader_card.py", "orchestrator.py", "tool_rpc.py",
           "partner_base.py", "gateway_compat.py", "literature_partner.py", "Dockerfile.partner"]

# 🔴 build 前置地板（轮 303 加的，起因是我在这台 4G 共享试用机上跑了两次 build、两次把用户态挤干：
#    16:04 那次之后 leader 8041/80/22 全部无响应，值守 40 次判 STILL_DOWN——见 输出/_logs/r303_recovery_watch2.log
#    与 输出/_scratch/r302_incident_block.txt S40–S44）。
#    地板的来历**必须写清楚它不是测量**：健康窗口现读 available=340MB（输出/_logs/r302_host_pressure.log M1，
#    02:25 那次体检），而 build 峰值需求**未测**；16:04 动手前根本没量（这正是要防的那件事）。
#    所以这条的作用是「把这台机器结构性排除」，不是「证明 build 需要 700MB」。取 2× 观测到的健康值，
#    留一个申报：真要在新目标机上 build，先在那台机上量 build 峰值再重定地板。
BUILD_MIN_AVAIL_MB = 700


def build_gate(avail_mb, mem_total_mb, other_builds):
    """纯谓词：这台机器现在能不能发 `docker build`。返回 (红话列表, 退出码)。

    退出码语义（与本项目仪器一致，别压成一个）：0=可以 build｜1=判据拒绝｜2=**读数取不到**
    （取不到绝不能顺着走到「放过」，那是假绿）。
    """
    if avail_mb is None or mem_total_mb is None:
        return (["读不到 /proc/meminfo 的 MemAvailable/MemTotal ⇒ 没测到，不是可以 build"], 2)
    bad = []
    if avail_mb < BUILD_MIN_AVAIL_MB:
        bad.append("MemAvailable=%dMB < 地板 %dMB（MemTotal=%dMB）" % (avail_mb, BUILD_MIN_AVAIL_MB, mem_total_mb))
    if other_builds:
        bad.append("已有 %d 个 docker build 在跑（并发会把用户态挤干）" % other_builds)
    return (bad, 1 if bad else 0)


def _read_build_state(run):
    """现读三项：MemAvailable / MemTotal / 正在跑的 build 数。取不到就返回 (None, None, None)。

    用 base64 喂 stdin：`pgrep -f 'docker build'` 如果写在命令行里，包装 shell 自己的 cmdline 就含
    这串字样，会把自己数进去（这条本项目踩过）。
    """
    script = ("awk '/MemTotal/{t=$2} /MemAvailable/{a=$2} END{print t+0, a+0}' /proc/meminfo; "
              "pgrep -f 'docker build' | wc -l\n")
    o, e, rc = run("echo " + base64.b64encode(script.encode()).decode() + " | base64 -d | sh")
    lines = [x.strip() for x in (o or "").splitlines() if x.strip()]
    if rc != 0 or len(lines) < 2:
        return None, None, None
    try:
        f = lines[0].split()
        total_mb, avail_mb = int(f[0]) // 1024, int(f[1]) // 1024
        nbuild = int(lines[1].split()[0])
    except (IndexError, ValueError):
        return None, None, None
    return avail_mb, total_mb, nbuild



def local_sha(p):
    fp = os.path.join(LOCAL, *p.split("/"))
    return hashlib.sha256(open(fp, "rb").read()).hexdigest()[:12] if os.path.exists(fp) else "ABSENT"


def selftest() -> int:
    """前置门自己会不会红：植入四组读数，逐组断言它**只在名下那件事上**翻面。

    为什么必须跑（零通道、纯谓词，本机就能跑）：这条门是「拒绝动作」型闸门，
    最坏的失败形状是恒红（于是没人再信它，或者有人为了跑通把地板改小）。
    所以这里同时钉两头：699 必须红、700 必须绿——差 1MB 就翻面才说明它有分辨力。
    """
    cases = [
        ("P1 健康窗口实测值 340MB（< 地板）⇒ 拒", (340, 3623, 0), 1, "MemAvailable"),
        ("P2 边沿下 699MB ⇒ 拒", (BUILD_MIN_AVAIL_MB - 1, 3623, 0), 1, "MemAvailable"),
        ("P3 边沿上 700MB ⇒ 放（说明 P1/P2 不是因为恒红）", (BUILD_MIN_AVAIL_MB, 3623, 0), 0, ""),
        ("P4 内存够但有并发 build ⇒ 拒（第二颗牙）", (1500, 3623, 1), 1, "build"),
        ("P5 读不到 meminfo ⇒ RC=2，绝不能顺着走到「放过」", (None, 3623, 0), 2, "meminfo"),
    ]
    bad = 0
    for name, args, want, needle in cases:
        reasons, got_rc = build_gate(*args)
        ok = got_rc == want and (not needle or any(needle in x for x in reasons))
        print("   %-52s 期望 rc=%d 实得 rc=%d 红话=%s %s"
              % (name, want, got_rc, (reasons[0][:60] if reasons else "(无)"),
                 "✅" if ok else "🔴"))
        if not ok:
            bad += 1
    print("判读｜前置门植入 %d/%d 组按预登记开火 ⇒ SELFTEST=%s ⇒ BUILD_RC=%d"
          % (len(cases) - bad, len(cases), "PASS" if not bad else "FAIL", 0 if not bad else 1))
    # 取数那条路也要跑一遍：谓词测的是「拿到读数之后判得对不对」，不测「读数字节解析得对不对」。
    # 首版这里就有一个真错（awk 只打两个字段，代码去取 [1]/[2] ⇒ 永远解析失败 ⇒ 永远 RC=2，
    # 门会「永远拒绝」看着像安全，其实是这台仪器从没量过任何东西）。
    rbad = 0
    for name, fake_run, want in [
        ("R1 awk 两字段 ⇒ avail/total/build 各归位",
         lambda cmd, to=60: ("3708424 356608\n1\n", "", 0), (348, 3621, 1)),
        ("R2 输出坏/空 ⇒ 三个 None（不许读成 0MB 或「放过」）",
         lambda cmd, to=60: ("", "Permission denied", 1), (None, None, None)),
    ]:
        got = _read_build_state(fake_run)
        ok = got == want
        print("   %-52s 期望 %s 实得 %s %s" % (name, want, got, "✅" if ok else "🔴"))
        rbad += 0 if ok else 1
    print("判读｜取数解析 %d/2 组对 ⇒ SELFTEST=%s ⇒ BUILD_RC=%d"
          % (2 - rbad, "PASS" if not (bad or rbad) else "FAIL", 0 if not (bad or rbad) else 1))
    return 0 if not (bad or rbad) else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True,
                    choices=["preflight", "anchor", "ctxbackup", "sync", "build", "verify", "clean", "selftest"])
    a = ap.parse_args()

    if a.step == "selftest":
        return selftest()
    try:
        c = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("🔴 通道不可用 %r ⇒ BUILD_RC=2" % (e,))
        return 2

    def r(cmd, to=600):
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

    if a.step == "preflight":
        avail_mb, total_mb, nbuild = _read_build_state(r)
        reasons, grc = build_gate(avail_mb, total_mb, nbuild)
        print("F1 现读：MemAvailable=%sMB｜MemTotal=%sMB｜在跑的 build=%s｜地板=%dMB"
              % (avail_mb, total_mb, nbuild, BUILD_MIN_AVAIL_MB))
        print("F2 申报：这台机健康窗口的实测天花板是 available=340MB（输出/_logs/r302_host_pressure.log M1）"
              "⇒ 地板 %dMB 在这台 4G 共享试用机上**永远不会满足**，这是有意的：build 要挪到目标机上做，"
              "并且挪过去之前先在那台机上量 build 峰值、按量重定地板（现在这个数是 2× 观测起点，不是测量）。"
              % BUILD_MIN_AVAIL_MB)
        for x in reasons:
            print("   🔴 %s" % x)
        print("判读｜preflight ⇒ BUILD_RC=%d（1=拒绝在这台机上 build｜2=读数取不到｜0=这台机受得起）" % grc)
        return grc

    if a.step == "anchor":
        bad = []
        imgs = {}
        for svc in SERVICES:
            o, e, rc = r("docker inspect -f '{{.Image}}' yanban-%s-1 2>/dev/null" % svc)
            if rc != 0 or not o:
                print("🔴 取不到 %s 的镜像 ⇒ RC=2（没锚点就不许往下走）" % svc)
                return 2
            short = o[:19]
            o2, e2, rc2 = r("docker tag %s yanban-%s:r302prev" % (short, svc))
            o3, _, _ = r("docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}' | grep -c 'yanban-%s:r302prev'" % svc)
            ok = rc2 == 0 and o3 == "1"
            imgs[svc] = {"id": short, "prev_tag": "yanban-%s:r302prev" % svc, "tagged": ok}
            print("   %-13s id=%s retag→%s %s" % (svc, short, "yanban-%s:r302prev" % svc, "OK" if ok else ("FAIL " + e2[:80])))
            if not ok:
                bad.append(svc)
        st.update({"images": imgs, "anchored_at": time.strftime("%F %T")})
        save(st)
        print("判读｜7 颗都留了回滚锚点=%s ⇒ BUILD_RC=%d" % (not bad, 0 if not bad else 1))
        return 0 if not bad else 1

    if a.step == "ctxbackup":
        ts = time.strftime("%Y%m%d%H%M%S")
        paths = " ".join(SINGLES + ["companion", "acs", "webui/dist"])
        o, e, rc = r("cd %s && tar -czf /root/backup/ctx_%s.tgz %s 2>&1 | tail -2; sha256sum /root/backup/ctx_%s.tar.gz 2>/dev/null || sha256sum /root/backup/ctx_%s.tgz | cut -c1-12"
                     % (CTX, ts, paths, ts, ts))
        print("B1 上下文备份=/root/backup/ctx_%s.tgz\n%s" % (ts, o.replace("\n", "\n")[:200]))
        o2, _, _ = r("tar -tzf /root/backup/ctx_%s.tgz | wc -l" % ts)
        ok = rc == 0 and o2.isdigit() and int(o2) > 50
        print("B2 备份内条目=%s 个文件/目录（>50 才算盖住了要动的面）⇒ BUILD_RC=%d" % (o2, 0 if ok else 1))
        st.update({"ctx_backup": "/root/backup/ctx_%s.tgz" % ts, "ctx_entries": o2})
        save(st)
        return 0 if ok else 1

    if a.step == "sync":
        import subprocess
        import tarfile
        tmp = os.path.join(os.environ.get("TEMP", "/tmp"), "r303_ctx.tgz")
        with tarfile.open(tmp, "w:gz") as tf:
            for f in SINGLES:
                lp = os.path.join(LOCAL, *f.split("/"))
                if os.path.exists(lp):
                    tf.add(lp, arcname="ctx/" + f)
            for d in ("companion", "acs"):
                lp = os.path.join(LOCAL, d)
                if os.path.isdir(lp):
                    # 本地 companion/ 里没有 data/（轮 302 现读：`code/yanban/companion/data` 不存在），
                    # 所以这里只排编译缓存；上下文里出现 data 由下面的 S2 断言兜（拒绝 build）。
                    tf.add(lp, arcname="ctx/" + d,
                           filter=lambda ti: None if ("__pycache__" in ti.name or ti.name.endswith(".pyc")) else ti)
            lp = os.path.join(LOCAL, "webui", "dist")
            if os.path.isdir(lp):
                tf.add(lp, arcname="ctx/webui/dist")
        sftp = c.open_sftp()
        sftp.put(tmp, "/tmp/r303_ctx.tgz")
        sftp.close()
        o, e, rc = r("cd /tmp && tar -xzf r303_ctx.tgz && for f in $(cd /tmp/ctx && find . -type f | sed 's|^\\./||'); do "
                     "mkdir -p \"$(dirname %s/$f)\"; cp -a /tmp/ctx/$f %s/$f; done; echo CP_DONE" % (CTX, CTX))
        print("S1 解包覆盖 rc=%d %s" % (rc, (o + e)[:120]))
        # 逐文件 sha 对账：本地 vs 上下文
        cmp_paths = [f for f in SINGLES if local_sha(f) != "ABSENT"]
        bad = []
        for f in cmp_paths:
            o2, _, _ = r("sha256sum %s/%s 2>/dev/null | cut -c1-12" % (CTX, f))
            same = o2 == local_sha(f)
            print("   %-24s 本地=%s 上下文=%s %s" % (f, local_sha(f), o2 or "(无)", "等" if same else "🔴不等"))
            if not same:
                bad.append(f)
        loc_tree = sorted(str(p.relative_to(os.path.join(LOCAL, "companion"))).replace("\\", "/")
                          for p in __import__("pathlib").Path(os.path.join(LOCAL, "companion")).rglob("*.py"))
        o3, _, _ = r("cd %s/companion && find . -name '*.py' | sed 's|^\\./||' | sort" % CTX)
        ctx_tree = sorted(x.strip() for x in o3.splitlines() if x.strip())
        miss = [x for x in loc_tree if x not in ctx_tree]
        print("   companion 树：本地 %d 个 .py｜上下文 %d 个｜缺 %d%s"
              % (len(loc_tree), len(ctx_tree), len(miss), ("  " + ",".join(miss[:6])) if miss else ""))
        has_data, _, _ = r("test -e %s/data && echo YES || echo NO" % CTX)
        print("S2 上下文里有没有 yanban/data=%s（YES 就必须拒绝 build：那会把开发库烤进镜像）" % has_data)
        ok = (not bad) and (not miss) and has_data == "NO"
        st.update({"synced_at": time.strftime("%F %T"), "ctx_has_data": has_data})
        save(st)
        print("判读｜上下文与本地逐件一致且无 data=%s ⇒ BUILD_RC=%d" % (ok, 0 if ok else 1))
        return 0 if ok else 1

    if a.step == "build":
        if st.get("ctx_has_data") != "NO":
            print("🔴 上下文里有 yanban/data（或还没跑 sync 步）⇒ 拒绝 build")
            return 1
        # 🔴 前置门：先量这台机器现在受不受得起一次 build，再决定发不发命令。
        #    放在 build 分支**内部**而不是另开一步——单独的步骤会被跳过，今天就是这么发生的。
        avail_mb, total_mb, nbuild = _read_build_state(r)
        bad, grc = build_gate(avail_mb, total_mb, nbuild)
        print("U0 前置门｜MemAvailable=%sMB MemTotal=%sMB 在跑的 build=%s（地板 %dMB）"
              % (avail_mb, total_mb, nbuild, BUILD_MIN_AVAIL_MB))
        if grc != 0:
            for x in bad:
                print("   🔴 %s" % x)
            print("判读｜前置门拒绝 ⇒ 本次**没有发出任何 docker build 命令** ⇒ BUILD_RC=%d" % grc)
            return grc
        print("U1 docker build（可能要几分钟，pip 走阿里云镜像）…")
        o, e, rc = r("cd /opt/yanban && docker build -f yanban/Dockerfile.partner --build-arg APP_DIR=yanban "
                     "-t %s . 2>&1 | tail -25" % TEST_TAG, to=1800)
        print((o + "\n" + e)[-1400:])
        o2, _, _ = r("docker images --format '{{.Repository}}:{{.Tag}} {{.ID}} {{.Size}}' | grep %s | head -1" % TEST_TAG)
        ok = rc == 0 and TEST_TAG in o2
        print("U2 镜像=%s｜build rc=%d ⇒ BUILD_RC=%d" % (o2 or "(没建出来)", rc, 0 if ok else 1))
        st.update({"test_image": o2, "build_rc": rc})
        save(st)
        return 0 if ok else 1

    if a.step == "verify":
        py = ("import importlib, os, glob\n"
              "out = []\n"
              "for m in ['pymupdf', 'fitz', 'leader', 'literature_partner', 'partner_base', 'orchestrator']:\n"
              "    try:\n"
              "        importlib.import_module(m); out.append(m + '=OK')\n"
              "    except Exception as ex:\n"
              "        out.append(m + '=FAIL:' + type(ex).__name__)\n"
              "try:\n"
              "    from companion.intent.extractor import capture_topic, _topic_ok\n"
              "    out.append('capture_topic=OK:' + str(capture_topic('检索多智能体协作方向的文献，给 5 篇')))\n"
              "except Exception as ex:\n"
              "    out.append('capture_topic=FAIL:' + type(ex).__name__)\n"
              "out.append('companion_py=%d' % len(glob.glob('/app/companion/**/*.py', recursive=True)))\n"
              "out.append('app_data=' + ('EXISTS!!' if os.path.isdir('/app/data') else 'absent(对)'))\n"
              "out.append('ctx_tree_files=%d' % sum(len(f) for _, _, f in os.walk('/app')))\n"
              "print(' '.join(out))\n")
        b = base64.b64encode(py.encode()).decode()
        o, e, rc = r("echo " + b + " | base64 -d | docker run --rm -i --entrypoint python3 " + TEST_TAG + " -", to=300)
        print("V1 一次性容器（不占端口不接流量）rc=%d：\n    %s" % (rc, (o or e).replace("\n", "\n    ")[:900]))
        toks = dict(x.split("=", 1) for x in o.split() if "=" in x)
        checks = {
            "pymupdf 可 import": toks.get("pymupdf") == "OK",
            "fitz 可 import": toks.get("fitz") == "OK",
            "capture_topic 在且抽出主题": (toks.get("capture_topic", "").startswith("OK")),
            "companion 树 47 个 .py": toks.get("companion_py") == "47",
            "/app/data 不存在（没烤进开发库）": toks.get("app_data", "").startswith("absent"),
            "leader/literature_partner 可 import": toks.get("leader") == "OK" and toks.get("literature_partner") == "OK",
        }
        for k, v in checks.items():
            print("   %-38s %s" % (k, "✅" if v else "🔴"))
        ok = all(checks.values()) and rc == 0
        print("判读｜测试镜像 %d/%d 项过 ⇒ BUILD_RC=%d（%s）"
              % (sum(checks.values()), len(checks), 0 if ok else 1,
                 "可以进 recreate 演练" if ok else "不过就别动现役容器，先修镜像"))
        st.update({"verify": {k: bool(v) for k, v in checks.items()}, "verify_raw": o})
        save(st)
        return 0 if ok else 1

    if a.step == "clean":
        o, e, rc = r("docker rmi %s 2>&1 | tail -2" % TEST_TAG)
        print("C1 %s" % (o + e)[:200])
        return 0 if rc == 0 else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

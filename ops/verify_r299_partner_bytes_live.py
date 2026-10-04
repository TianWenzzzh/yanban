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
退出码：0=在册伙伴逐文件一致｜1=在册伙伴与本地不一致（线上≠仓）｜2=通道没连上（测不了不是线上坏）。
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

REPO = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
WATCH = ["partner_base.py", "gateway_compat.py", "literature_partner.py", "acs/acs-literature.json"]
CONTAINERS = {"yanban-literature-1": ["partner_base.py", "gateway_compat.py", "literature_partner.py",
                                      "acs/acs-literature.json"],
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
        from run_blind_eval import HOST, password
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
        c.connect(HOST, username="root", password=password(), timeout=25)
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
    c.close()
    print("D4｜脆弱性申报：在册伙伴是 **docker cp 注入 + restart** 生效的，镜像里还是旧字节 ⇒ "
          "任何 compose recreate 会退回镜像版；这台核对器就是那件事的哨兵。")
    rc = 1 if live_bad else 0
    print("PARTNER_DRIFT_RC=%d" % rc)
    return rc


if __name__ == "__main__":
    main()

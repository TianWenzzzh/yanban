r"""轮 306：零 build 把两颗文件送进**在册伙伴**容器（yanban-literature-1）并逐字节对账。

为什么单独一台（不复用 `sync_cloud.py`／`deploy_partners_audit.py`）：
  · `sync_cloud.py` 的注入清单只往 leader 那颗容器 `docker cp`，伙伴容器看不见；
  · `deploy_partners_audit.py` 走的是 `docker compose build`——新机 2GiB 且 docker hub 不可达，
    build 是这台机上最不该做的动作（轮 303 在 4G 老机上跑一次 build 就把整机打到失联 2h20m）。
  ⇒ 剩下唯一可用的形状：宿主落文件 → `docker cp` 进容器 → `docker restart`（**不是 recreate**）。

判据（跑前写死）：
  S0 目标机现读 `data_snapshot_r302.target()`（唯一权威，绝不在本文件写死 IP）。
  S1 安置前先取回容器内那两颗文件的**原始字节**存到 `输出/_scratch/r306_partner_backup/<ts>/`，
     并记录 sha256 与 mtime（回滚只用这份，绝不"再插一遍"）。
  S2 SFTP put 到宿主机 `/root/yanban_sync306/` → `docker cp` 进容器 `/app/`。
  S3 `docker restart <容器>`，等 `/health` 回 200（上限 90s）；起不来 ⇒ 立刻按 S1 回滚并再 restart。
  S4 容器内 `sha256sum` 与本地逐文件比 ⇒ 有一颗不等就判红并回滚。
  S5 耐久申报：cp 进去的文件活在**容器可写层**，`--force-recreate` 会退回镜像里那份旧代码 ⇒
     这条由 `verify_r299_partner_bytes_live.py` 当哨兵，本脚本把这句话印出来，不假装它已解决。
退出码：0＝两颗都等且服务健康｜2＝通道/仪器不成立（没连上、取不到原字节）｜3＝上线后不等或起不来（已尝试回滚）。
"""
from __future__ import annotations

import hashlib
import os
import posixpath
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "code", "yanban"))
# 🔴 一颗都不能少：`literature_partner.py` 现在会带 `budget_s=` 去叫 `sources.multi_source_search`，
# 而伙伴镜像里那棵 `sources.py` 是旧的、没有这个参数 —— 只送前两颗的结果是每次检索 TypeError，
# 而且审计照样落账（statusCode 500），从读数上看像"被人调用失败了"而不是"包没送全"。
# 同型事故见轮 301：往陈旧依赖树的伙伴容器只 cp 一个文件 ⇒ ImportError restarting。
# 🔴 同理 `literature_partner` 还 `from companion.intent.extractor import _topic_ok, capture_topic`，
# 而伙伴镜像里有**自己那份 companion 树**（sync_cloud 只往 leader 灌 companion）⇒ 改了主题尺子
# 却只送根文件，线上读数的行为还是旧尺子。所以这里按相对路径送，包含那一条依赖。
FILES = ["partner_base.py", "literature_partner.py", "sources.py",
         os.path.join("companion", "intent", "extractor.py"),
         # 🔴 轮 308c 加：`partner_card()` 会拿这份卡材料里的 aic 与运行时 aic 对账（对不上转 503），
         # 身份迁移时这份必须同车——只送 .py 不送它＝线上卡路由直接 503（比不迁还糟）。
         os.path.join("acs", "acs-literature.json")]
CONTAINER = os.environ.get("YANBAN_PARTNER_CONTAINER", "yanban-literature-1")
HEALTH_PORT = int(os.environ.get("YANBAN_PARTNER_PORT", "8031"))
HOST_DIR = "/root/yanban_sync306"


def cpath(rel: str) -> str:
    """容器里的落点：相对路径映射到 /app/ 下同一棵树。"""
    return "/app/" + rel.replace(os.sep, "/")


def out(s=""):
    print(s, flush=True)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def main() -> int:
    import importlib.util
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    out("S0｜目标机现读：" + ds.target())
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        out("S0|🔴 SSH 通道不可用 %r ⇒ INJECT_RC=2" % (e,))
        return 2

    def r(cmd, to=180):
        _, o, er = conn.exec_command(cmd, timeout=to)
        txt = o.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        return rc, txt, er.read().decode("utf-8", "replace").strip()

    rc, names, err = r("docker ps --format '{{.Names}}'")
    if CONTAINER not in names.split():
        out("S0|🔴 现读没有容器 %s（在跑的：%s）⇒ INJECT_RC=2（仪器假设不成立，不是线上坏）"
            % (CONTAINER, " ".join(names.split())))
        return 2

    local = {f: open(os.path.join(REPO, f), "rb").read() for f in FILES}
    ts = time.strftime("%Y%m%d%H%M%S")
    keep = os.path.join(HERE, "_scratch", "r306_partner_backup", ts)
    os.makedirs(keep, exist_ok=True)
    originals = {}
    for f in FILES:
        rc2, got, e2 = r("docker exec %s sh -c 'base64 %s'" % (CONTAINER, cpath(f)))
        if rc2 != 0 or not got.strip():
            out("S1|🔴 取不到容器内原始字节 %s（%s）⇒ INJECT_RC=2，不许在无回滚点的情况下安置" % (f, e2[:120]))
            return 2
        import base64
        originals[f] = base64.b64decode(got.replace("\n", ""))
        with open(os.path.join(keep, f.replace(os.sep, "_") + ".orig"), "wb") as fh:
            fh.write(originals[f])
        out("S1｜%s 容器内原始 %d 字节 sha=%s（已存 %s）" % (f, len(originals[f]), sha(originals[f]), keep))
        if sha(originals[f]) != sha(local[f]):
            out("S1｜  └ 本地与线上不等：本地 sha=%s（本轮就是要把这颗换上去）" % sha(local[f]))

    sftp = conn.open_sftp()
    r("mkdir -p %s" % HOST_DIR)
    stage = {os.path.basename(f.replace(os.sep, "_")): f for f in FILES}
    for host_name, rel in stage.items():
        sftp.put(os.path.join(REPO, rel), posixpath.join(HOST_DIR, host_name))
    sftp.close()
    for host_name, rel in stage.items():
        rc3, _, e3 = r("docker cp %s/%s %s:%s" % (HOST_DIR, host_name, CONTAINER, cpath(rel)))
        if rc3 != 0:
            out("S2|🔴 docker cp 失败 %s：%s ⇒ INJECT_RC=2（还没 restart，现役进程读的仍是旧字节）" % (f, e3[:160]))
            return 2
    out("S2｜%d 颗已 cp 进 %s:/app/" % (len(FILES), CONTAINER))

    def rollback():
        for f in FILES:
            host_name = f.replace(os.sep, "_")
            p = os.path.join(keep, host_name + ".orig")
            blob = open(p, "rb").read()
            tmp = posixpath.join(HOST_DIR, "rollback_" + host_name)
            with open(tmp, "wb") as fh:
                fh.write(blob)
            r("docker cp %s %s:%s" % (tmp, CONTAINER, cpath(f)))
        r("docker restart %s" % CONTAINER, to=240)
        out("S3|↩︎ 已按 S1 保存的原始字节回滚并重启")

    rc4, _, e4 = r("docker restart %s" % CONTAINER, to=240)
    out("S3｜docker restart rc=%s%s" % (rc4, ("｜" + e4[:120]) if e4 else ""))
    deadline = time.time() + 90
    healthy = False
    while time.time() < deadline:
        rc5, t5, _ = r("docker exec %s python3 -c "
                       "\"import urllib.request,json;"
                       "print(json.loads(urllib.request.urlopen("
                       "'http://127.0.0.1:%d/health',timeout=8).read())['agent'])\""
                       % (CONTAINER, HEALTH_PORT), to=40)
        if rc5 == 0 and t5.strip():
            healthy = True
            out("S3｜/health 回来，agent=%s（等待 %ds）" % (t5.strip(), int(90 - (deadline - time.time()))))
            break
        time.sleep(5)
    if not healthy:
        out("S3|🔴 90s 内 /health 没回来 ⇒ 判红并回滚（起不来的伙伴容器会让平台侧调用全部失败）")
        rollback()
        return 3

    bad = []
    for f in FILES:
        rc6, got, _ = r("docker exec %s sha256sum %s" % (CONTAINER, cpath(f)))
        online = (got.split() or [""])[0][:12]
        want = hashlib.sha256(local[f]).hexdigest()[:12]
        out("S4｜%s 线上 sha=%s 本地 sha=%s ⇒ %s" % (f, online, want, "等" if online == want else "不等"))
        if online != want:
            bad.append(f)
    if bad:
        out("S4|🔴 这些文件上线后不等：%s ⇒ 回滚，INJECT_RC=3" % " ".join(bad))
        rollback()
        return 3
    out("S5｜申报耐久：这几颗文件现在活在**容器可写层**，`docker compose ... --force-recreate` 会退回镜像里那份旧代码"
        "⇒ 哨兵＝`verify_r299_partner_bytes_live.py`（recreate 之后它会判红，不会静默）")
    out("判读｜✅ %d 颗文件逐字节等于本地、服务健康 ⇒ INJECT_RC=0" % len(FILES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

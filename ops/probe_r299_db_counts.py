r"""轮 299 部署前后对账：线上 SQLite 三张表计数＋原件字节自证（物理只读、零模型、零产品代码）。

用途：这轮碰了产品代码（Leader 发卡），部署是 externally-visible 动作。§0.4 要求部署前已备份，
本台补的是另一头：**部署后数据没变少**。判据只有一条硬键——`projects/messages/papers` 三张表的
行数与 `kind=='deliver'` 的 assistant 行数，部署后任一项**下降**即判红（不解释成「正常波动」）。
读数一律现读；原件 sha256/mtime_ns/size 跑前跑后逐字相等，并申报 `-wal`/`-shm` 旁证。
退出码：0=四组计数都取到｜2=尺子/只读坏了｜3=库不在场。
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sqlite3
import sys

TABLES = ("projects", "messages", "papers")


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ CNT_RC=%d" % (msg, code))
    sys.exit(code)


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
    except Exception as e:
        die(2, "import companion.db 失败 %r" % (e,))
    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(3, "库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side = {s: (os.path.exists(src + s)) for s in ("-wal", "-shm")}
    out("C0｜%s sha=%s mtime_ns=%d size=%d｜旁证=%s" % (src, sha0, mt0, sz0, side))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r299_write(x)")
            die(2, "RO 自证失败：当场 CREATE 竟然成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("C1｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        cnt = {t: ro.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in TABLES}
        cols = {r[1] for r in ro.execute("PRAGMA table_info(messages)")}
        if "meta_json" not in cols:
            die(2, "messages 现读列名缺 meta_json ⇒ 分母口径不成立")
        deliver = rows = asst = 0
        for (meta,) in ro.execute("SELECT meta_json FROM messages WHERE role='assistant'"):
            rows += 1
            try:
                if (json.loads(meta) if meta else {}).get("kind") == "deliver":
                    deliver += 1
            except Exception:
                pass
        asst = rows
    except Exception as e:
        die(2, "只读取数失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    out("C2｜计数 projects=%d messages=%d papers=%d｜assistant 行=%d 其中 kind=deliver=%d"
        % (cnt["projects"], cnt["messages"], cnt["papers"], asst, deliver))
    out("C2｜CSV %d,%d,%d,%d,%d" % (cnt["projects"], cnt["messages"], cnt["papers"], asst, deliver))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("C3｜原件跑后 sha=%s 逐字等于跑前 ⇒ 这台只读没写线上库" % sha1)
    out("CNT_RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

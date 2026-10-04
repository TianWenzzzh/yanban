"""轮 242 的第二把尺（零模型调用、只读）：HTTP 响应里的 reply == 库里那条交付正文吗？

为什么要这一格：`probe_r242_search_round_live.py` 的 P2 判的是**响应体**里的正文。响应体可以等于交付版，
也可能不是（前端流式收尾、二次清洗、或响应拼的是中间态）。§0.9 那条硬规矩在这里的同款应用：
**要说"交付版合格"，得指到被测那一侧真正落库的那份字节**。所以这里按 pid 用只读连接把库里最新一条
assistant 正文取回来，与响应逐字对账，并同时核对 papers 数与角标号集。

判据（跑前写死，跑完不许放宽）：
  W1 身份：每个 pid 在库里必须**恰好命中 1 行** assistant 正文（任一 != 1 ⇒ 整份 RC=2，不读结论）。
  W2 逐字：库里正文 == 响应 reply（逐字相等才算"响应量的就是交付版"）。
  W3 依据数：该 pid 库里 `papers` 行数 == 响应 papers 数。
  W4 角标：两边各自数出的角标号集必须相等（`[n]`／`【n】`／`#paper-n`）。
  W5 分辨力自证（合成，不是真数据）：三把比较各包成一个函数，每把都要求**正反两半同时成立**
     （相同输入判等、改一个字／一个数／一个号判不等）。
     🔴 第一版这里犯过两个错：①夹具写成 `len+1 != len` 这种算术恒真，等于没自证；
     ②`marks_live` 的基准取自**库里那行正文**——W1 不成立时它是空集，`same_marks([], [])` 与
     `not same_marks([], [9999])` 双双通过 ⇒ 一次"没牙却报过"的假绿。现基准改取**响应正文**的角标集
     （与 W1 成不成立无关），并保留一条同样的越界判别。
  W6 连库方式（轮 280 S1 加，未决 48）：内层**物理只读**三件齐——`?mode=ro` ＋ `PRAGMA query_only=ON`
     ＋当场 `CREATE TABLE` 必须被拒（打印 `RO_SELFTEST=OK`），库路径从产品常量 `companion.db.DB_PATH` 现读。
     🔴 形状自证轮 280 就有（派生自 `probe_r234_table_share.py:26-39`，分档由 `probe_r274_instrument_tiers.py --round 280` 现读）；
     **「线上真的拒写」轮 283 第一次实测**：批次 n=8 落盘后在容器里跑通，打印 `RO_SELFTEST=OK`（读数 `输出/_logs/r242_db_vs_response.log`，
     同轮 DBRESP_RC=0）。🔴 上面的 W1–W6 判据一字未动，改的只是这句状态；证据与天花板见 `docs/UNDERMIND_BORROW.md` 的「## 轮 283 追加」。
  主判读：W1–W4 全过 ⇒ **DBRESP_RC=0**（P2 那格量的确实就是库里交付版，可以按「交付版」措辞写）；
     仅 W2 不等而 W3/W4 等 ⇒ RC=4（响应是中间态，措辞收窄成「响应版」）；
     W3/W4 不等 ⇒ RC=3（两把尺量的不是同一份东西，本轮不据响应下结论）。
退出码：0 一致｜2 够不着或 W1 身份不成立（也不读产品结论）｜3 依据/角标对不上或尺子没牙｜4 正文不等。
用法：`cd E:/AIC智能体迁移包 && PYTHONUTF8=1 /d/anaconda/python -u 输出/scripts/probe_r242_db_vs_response.py`
     （paramiko 只装在系统 Python；容器里跑内层脚本用镜像自带的 python）
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path("E:/AIC智能体迁移包/输出/scripts")))
import paramiko
from run_blind_eval import HOST, password

PKG = Path("E:/AIC智能体迁移包")
RAW = PKG / "输出" / "_scratch" / "tmp_r242_live"
OUT = PKG / "输出" / "_logs" / "r242_db_vs_response.log"
MARK_SRC = r"\[(\d{1,3})\]|【(\d{1,3})】|#paper-(\d{1,3})"


def marks(text: str) -> list[int]:
    return sorted({int(next(g for g in grp if g)) for grp in re.findall(MARK_SRC, text or "")})


def collect() -> list[dict]:
    out = []
    for p in sorted(RAW.glob("r242_s*.json"),
                    key=lambda x: int(re.search(r"_s(\d+)", x.name).group(1))):
        d = json.loads(p.read_text(encoding="utf-8"))
        out.append(dict(sample=p.stem.split("_")[-1], file=p.name, pid=d.get("project_id"),
                        reply=d.get("reply") or "", papers=len(d.get("papers") or []),
                        state=d.get("state")))
    return out


INNER = r'''
import json, re, sqlite3, sys
MAN = json.loads(r"""__MANIFEST__""")
MARK = re.compile(r"\[(\d{1,3})\]|【(\d{1,3})】|#paper-(\d{1,3})")


def marks(t):
    return sorted({int(next(g for g in grp if g)) for grp in MARK.findall(t or "")})


def same_text(a, b):
    return a == b


def same_papers(a, b):
    return a == b


def same_marks(a, b):
    return sorted(set(a)) == sorted(set(b))


# 🔴 轮 280 S1（未决 48）：三件一起＝物理只读，形状逐字派生自现役模板 probe_r234_table_share.py:26-39。
#    改前只有 mode=ro 而**没有 query_only**（URI 一拼错就静默退回写连接），且库路径写死
#    /app/data/yanban.db ⇒ 改成从产品常量 companion.db.DB_PATH 现读；只读连不上就退出，
#    绝不「顺手」退回写连接（sys.path 那一行照 probe_r243_zero_mark_bucket.py:60 的现役形状）。
sys.path.insert(0, "/app")
from companion import db as _dbmod
conn = sqlite3.connect("file:" + str(_dbmod.DB_PATH).replace("\\", "/") + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
try:
    conn.execute("CREATE TABLE _r280_ro_guard(x)")
    print("RO_SELFTEST=FAIL（写居然成功了 ⇒ 这台不是只读，不读任何结论）")
    raise SystemExit(2)
except sqlite3.OperationalError:
    print("RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + str(_dbmod.DB_PATH))
conn.row_factory = sqlite3.Row
out = []
for m in MAN:
    rows = conn.execute(
        "SELECT m.id, m.content FROM messages m JOIN conversations c ON m.conversation_id=c.id"
        " WHERE c.project_id=? AND m.role='assistant' ORDER BY m.id", (m["pid"],)).fetchall()
    papers = conn.execute("SELECT COUNT(*) n FROM papers WHERE project_id=?",
                          (m["pid"],)).fetchone()["n"]
    one = rows[0]["content"] if len(rows) == 1 else None
    dm = marks(one)
    out.append(dict(sample=m["sample"], pid=m["pid"], n_rows=len(rows),
                    db_len=len(one or ""), resp_len=len(m["reply"]),
                    text_ok=same_text(one, m["reply"]),
                    db_papers=papers, resp_papers=m["papers"],
                    papers_ok=same_papers(papers, m["papers"]),
                    db_marks=dm, resp_marks=marks(m["reply"]),
                    marks_ok=same_marks(dm, marks(m["reply"]))))
# W5：三把比较各喂"相同输入"与"改一处输入"，两半都要对（缺一半就是恒真/恒假）
r0 = marks(MAN[0]["reply"]) if MAN else []
fix = dict(text_pos=same_text("甲。", "甲。") and not same_text("甲。", "甲。。"),
           papers_pos=same_papers(5, 5) and not same_papers(5, 6),
           marks_pos=same_marks([1, 2], [2, 1]) and not same_marks([1, 2], [1, 2, 9]),
           marks_resp=same_marks(r0, list(r0)) and not same_marks(r0, sorted(set(r0) | {9999})))
print("DBRESP_FIX=" + json.dumps(fix, ensure_ascii=False))
print("DBRESP_JSON=" + json.dumps(out, ensure_ascii=False))
'''


def main() -> int:
    man = collect()
    if not man:
        print(f"🔴 {RAW}/ 下还没有 r242_s*.json（批次没跑完）⇒ RC=2，不读任何结论")
        return 2
    if len(man) < 8:
        print(f"🔴 只数到 {len(man)} 份样本响应（预登记 n=8）⇒ RC=2，这份对账不充当读数")
        return 2
    print(f"清单 {len(man)} 份样本响应（来自 {RAW.name}/）")
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)

    def sh(cmd, timeout=300):
        _i, o, e = c.exec_command(cmd, timeout=timeout)
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    ps, _ = sh("docker ps --format '{{.Names}}|{{.Ports}}'")
    cname = next((ln.split("|")[0] for ln in ps.splitlines() if "8041" in ln), "")
    if not cname:
        print("🔴 没找到监听 8041 的容器 ⇒ RC=2（够不着，不是线上坏）")
        return 2
    inner = INNER.replace("__MANIFEST__",
                          json.dumps(man, ensure_ascii=False).replace('"""', '\\"\\"\\"'))
    p = PKG / "输出" / "_scratch" / "r242_inner_db_vs_response.py"
    p.write_text(inner, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(p), "/tmp/r242_inner.py")
    sftp.close()
    o, e = sh("docker cp /tmp/r242_inner.py " + cname + ":/tmp/r242_inner.py && "
              "docker exec " + cname + " python /tmp/r242_inner.py; echo RC=$?")
    OUT.write_text("容器=" + cname + "\n" + o + ("\n[stderr]\n" + e if e.strip() else ""),
                   encoding="utf-8")
    line = next((l for l in o.splitlines() if l.startswith("DBRESP_JSON=")), "")
    fix_line = next((l for l in o.splitlines() if l.startswith("DBRESP_FIX=")), "")
    if not line:
        print("🔴 容器探针没出读数 ⇒ RC=2（够不着）\n" + o[-600:])
        return 2
    rows = json.loads(line[len("DBRESP_JSON="):])
    fix = json.loads(fix_line[len("DBRESP_FIX="):]) if fix_line else {}
    print(f"容器={cname} 对账 {len(rows)} 行")
    print("W5 夹具自证（四对全须 True）：" + json.dumps(fix, ensure_ascii=False))
    if not fix or not all(fix.values()):
        print("判读：W5 有一处没过 ⇒ 这把尺没牙（或恒真），DBRESP_RC=3（真数据那格不读结论）")
        return 3
    for r in rows:
        print("  样本%s pid=%s 库内助手行数=%d｜库字数=%d 响应字数=%d 逐字相等=%s｜"
              "papers 库=%d 响应=%d 等=%s｜角标 库=%s 响应=%s 等=%s"
              % (r["sample"], r["pid"], r["n_rows"], r["db_len"], r["resp_len"], r["text_ok"],
                 r["db_papers"], r["resp_papers"], r["papers_ok"],
                 r["db_marks"], r["resp_marks"], r["marks_ok"]))
    bad_w1 = [r for r in rows if r["n_rows"] != 1]
    if bad_w1:
        print("判读：W1 身份不成立（%d 行库内助手行数 != 1）⇒ DBRESP_RC=2，整份对账作废" % len(bad_w1))
        return 2
    w2 = [r for r in rows if not r["text_ok"]]
    w3 = [r for r in rows if not r["papers_ok"]]
    w4 = [r for r in rows if not r["marks_ok"]]
    print("W2 逐字不等=%d｜W3 papers 不等=%d｜W4 角标不等=%d" % (len(w2), len(w3), len(w4)))
    if not w2 and not w3 and not w4:
        print("判读：W1–W4 全过 ⇒ DBRESP_RC=0（P2 那格量的确实就是库里交付版，可以按「交付版」措辞写）")
        return 0
    if w2 and not w3 and not w4:
        print("判读：正文逐字不等但依据数与角标都等 ⇒ 响应量的不是最终交付版 ⇒ DBRESP_RC=4"
              "（措辞收窄成「响应版」，P2 那格不能写成「交付版」）")
        return 4
    print("判读：依据数或角标对不上 ⇒ DBRESP_RC=3（两把尺量的不是同一份东西，本轮不据响应下结论）")
    return 3


if __name__ == "__main__":
    code = main()
    print("DBRESP_RC=%d" % code)
    sys.exit(code)

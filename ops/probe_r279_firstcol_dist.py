"""轮 279 只读探针（未决 50 第二格）：现网 markdown 表格**首列**的长度分布，给 6em 一个实测依据。

背景：轮 277 把 `.report-prose` 里所有表格改成定宽布局，并给首列定了 `width:6em`——它当时的取值依据是
**夹具 3 字＋机械上界**，从没量过线上（未决 50 第二格登记的就是这一格）。本轮补这一格。

派生自 `输出/scripts/probe_r234_table_share.py`（那支在容器里跑通过、判据形状照用），只换测量对象：
不再问「形状回合里有没有表格」，而是问「表格的第一列到底有多长」。

判线（跑前写死在本段，先于任何取数代码）：
  E1 **判线派生自产品常量，不钉字面量**：6em 这个数从盘上 `code/yanban/webui/src/index.css` 现读
     （正则取 `.report-prose td:first-child { width: <N>em }` 里的 N）。读不到 ⇒ **RC=2，不猜边沿**。
  E2 分母门槛：**含表格的 assistant 消息 ≥10 条**才出分布结论；不足 ⇒ **RC=3 独立退出码**
     （这份分布不充当读数，既不读成「6em 够」也不读成「6em 不够」）。
  E3 尺子自证（四格，期望值全部跑前写死，任一不过 ⇒ 分布作废 RC=2）：
     (a) 表头与正文**都要量**且分开计数：夹具 `| 形状 | 内容 |` ＋分隔行＋`| 一句话 | … |`
         ⇒ 表头首列字符数集 == [2]、正文首列字符数集 == [3]（轮 276 的教训：只量表头会漏正文）。
     (b) **分隔行不许进读数**：同一夹具的读数枚数必须是 [表头 1, 正文 1]；分隔行被当正文会数成 [1, 2]。
         🔴 不能用「有没有长度 3 的格」来判——正文那一格本身就是 3 字，同形会假红（本轮自检抓到）。
     (c) 非表格正文（纯句子）⇒ 首列读数 0 条。
     (d) **牙·长不可断串**：夹具把 URL 塞在**首列**（6em 约束的就是首列）⇒ 期望「整格字符数 == 最长无空格片段」
         且这一格明显超过 E1 那个 N（证明尺子只在空白处断，不会把 `.`／`/` 当断点）。
         🔴 期望值里的长度由本地自检用 `len()` 现算，不手打数字（本轮自检第一次就把 32 手算成 31）。
  E4 结论形状（只出分布，不改产品代码）：分「表头首列」「正文首列」各报 n／中位数／p90／最大值／
     超过 E1 那个 N 的枚数与占比；再按列数分档（2 列 vs ≥3 列）各算一遍。
     判读：p90 ≤ N ⇒ 「6em 与现网分布相符」；p90 > N ⇒ 「6em 与现网分布不符，登记并交回拍板」。
     🔴 两种都不构成改 CSS 的授权（改不改要人拍板，本轮只补分母）。

只读怎么落实（§0.4＋轮 276 那套）：连库三件一起——`mode=ro`＋`uri=True`＋`PRAGMA query_only=ON`＋
**当场试一次 `CREATE TABLE` 必须被 SQLite 拒写**（拒了才印 RO_SELFTEST=OK）；库路径取自产品模块
`companion.db.DB_PATH`，不写死。跑之前先 `docker cp` 备份 db/-wal/-shm 到容器 /tmp 带时间戳目录，
跑完再量**备份目录里实际存在的那些件**的 sha256 与跑前逐字相等（不等 ⇒ RC=2，读数作废；
容器里没有 `-wal/-shm` 就如实印「只比了 N 件」，🔴 不声称三件相等——轮 279 首跑的判定行就犯过这个，
它对着只有一件的备份目录印了「db/-wal/-shm 逐字相等」，而同一份日志的 `ls` 明写着只有一件）。
SQL 只有 SELECT。零模型调用、零真检索。

天花板（跑前就写死）：① 现网语料绝大多数是历次仪器留下的对话（探针项目按 §5.6 不删）⇒ 分布读成
「模型在这类提问下生成的表格首列习惯」，不读成「真实用户遇到的频率」；② 量的是 markdown 源里的
字符数，`6em` 约束的是渲染后的宽度——中文字宽≈1em 成立，**纯英文/数字格会偏乐观**（所以 E3(d) 那格
牙专门量最长无空格片段）；③ 本轮不改任何产品代码，也不新建闸门。
"""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

ROOT = Path("E:/AIC智能体迁移包")
CSS = ROOT / "code/yanban/webui/src/index.css"
OUT = ROOT / "输出/_logs/r279_firstcol.log"
JSON_OUT = ROOT / "输出/_scratch/r279_firstcol.json"

INNER = r'''
import json, re, statistics, sqlite3
from companion import db as _dbmod

conn = sqlite3.connect("file:" + str(_dbmod.DB_PATH).replace("\\", "/") + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
try:
    conn.execute("CREATE TABLE _r279_ro_guard(x)")
    print("RO_SELFTEST=FAIL（写居然成功了 ⇒ 这台不是只读，不读任何结论）")
    raise SystemExit(2)
except sqlite3.OperationalError:
    print("RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + str(_dbmod.DB_PATH))

rows = conn.execute("SELECT id, conversation_id, role, content FROM messages ORDER BY id ASC").fetchall()
SEP = re.compile(r"^\|?[\s:|-]+\|[\s:|-]*$")


def first_col(body):
    """返回 (表头首列读数, 正文首列读数)，每条是 (字符数, 最长无空格片段长, 列数)。

    表格块＝连续以 | 开头的行；块内第一行是表头，第二行若是分隔行则**不计入读数**，其余是正文行。
    """
    head, data = [], []
    block = []
    for ln in list(body.splitlines()) + [""]:
        if ln.strip().startswith("|"):
            block.append(ln)
            continue
        if block:
            cells_of = lambda s: [c.strip() for c in s.strip().strip("|").split("|")]
            cols = len(cells_of(block[0]))
            for k, ln2 in enumerate(block):
                if k >= 1 and SEP.match(ln2.strip()):
                    continue
                cs = cells_of(ln2)
                if not cs or not cs[0]:
                    continue
                run = max([len(t) for t in re.split(r"\s+", cs[0])] or [0])
                (head if k == 0 else data).append((len(cs[0]), run, cols))
            block = []
    return head, data


heads, datas = [], []
n_msgs = 0
for r in rows:
    if r[2] != "assistant":
        continue
    body = (r[3] or "").strip()
    if body.count("|") < 4:
        continue
    h, d = first_col(body)
    if h or d:
        n_msgs += 1
        heads += h
        datas += d

# E3 尺子自证：夹具必须与真实文本同形（表头/正文/分隔行/URL 四种形状各一格）
F1 = "| 形状 | 内容 |\n| --- | --- |\n| 一句话 | 图神经网络常用 KDD Cup 99。 |"
F2 = "这是一句普通的话，没有表格。"
F3 = "| 链接 | 说明 |\n| --- | --- |\n| https://arxiv.org/abs/2401.01234 | 论文 |"
h1, d1 = first_col(F1)
h2, d2 = first_col(F2)
h3, d3 = first_col(F3)
sc = {
    "a_head_chars": sorted(x[0] for x in h1),
    "a_body_chars": sorted(x[0] for x in d1),
    "b_readings_count": [len(h1), len(d1)],
    "c_no_table_readings": len(h2) + len(d2),
    "d_url_pair": [d3[0][0], d3[0][1]] if d3 else [-1, -1],
}


def pct(vals, q):
    if not vals:
        return None
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def summarize(items, n_em):
    if not items:
        return {"n": 0}
    chars = [x[0] for x in items]
    runs = [x[1] for x in items]
    return {"n": len(items),
            "chars_median": statistics.median(chars), "chars_p90": pct(chars, 0.9),
            "chars_max": max(chars),
            "chars_over_em": sum(1 for c in chars if c > n_em),
            "run_median": statistics.median(runs), "run_p90": pct(runs, 0.9), "run_max": max(runs),
            "run_over_em": sum(1 for r in runs if r > n_em)}


by_cols = {}
for k in sorted({x[2] for x in heads + datas}):
    by_cols[str(k)] = {"head": summarize([x for x in heads if x[2] == k], 0) or {},
                       "data": summarize([x for x in datas if x[2] == k], 0) or {}}

print("PROBE_JSON=" + json.dumps({
    "n_table_msgs": n_msgs,
    "n_head_cells": len(heads), "n_data_cells": len(datas),
    "head": summarize(heads, 0), "data": summarize(datas, 0),
    "by_cols": by_cols,
    "head_hist": {str(k): sum(1 for x in heads if x[0] == k) for k in sorted({x[0] for x in heads})},
    "data_hist": {str(k): sum(1 for x in datas if x[0] == k) for k in sorted({x[0] for x in datas})},
    "selfcheck": sc,
    "sample_longest": sorted(datas, key=lambda x: -x[0])[:6],
}, ensure_ascii=True))
'''


def sha_of(txt: str) -> str:
    return txt.strip().split()[0] if txt.strip() else ""


def main() -> int:
    css = CSS.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\.report-prose td:first-child\s*\{\s*width:\s*([0-9.]+)em", css)
    if not m:
        print("🔴 E1 从产品 CSS 里读不到首列的 em 数 ⇒ RC=2（不猜边沿）")
        return 2
    n_em = float(m.group(1))
    print(f"E1 判线现读自 `webui/src/index.css`：首列 width = {n_em:g}em（不是写死的字面量）")

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)

    def sh(cmd, timeout=300):
        _i, o, e = c.exec_command(cmd, timeout=timeout)
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    ps, _ = sh("docker ps --format '{{.Names}}|{{.Ports}}'")
    cname = next((ln.split("|")[0] for ln in ps.splitlines() if "8041" in ln), "")
    if not cname:
        print("🔴 没找到监听 8041 的容器 ⇒ RC=2（够不着，不判产品）")
        return 2
    print(f"容器（按端口 8041 现认）：{cname}")

    dbp, _ = sh(f"docker exec {cname} python -c "
                "\"from companion import db; print(db.DB_PATH)\"")
    dbp = dbp.strip()
    if not dbp:
        print("🔴 取不到容器里的 DB_PATH ⇒ RC=2")
        return 2
    ts = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    bak = f"/tmp/r279_bak_{ts}"
    sh(f"mkdir -p {bak}")
    for suf in ("", "-wal", "-shm"):
        sh(f"docker cp {cname}:{dbp}{suf} {bak}/ 2>/dev/null; true")
    ls, _ = sh(f"ls -l {bak}")
    print(f"§0.4 备份目录（容器 /tmp）：{bak}\n{ls.rstrip()}")
    pre, _ = sh(f"cd {bak} && sha256sum * 2>/dev/null")
    print("跑前三件 sha：\n" + pre.rstrip())

    inner = ROOT / "输出/_scratch/r279_inner_firstcol.py"
    inner.write_text(INNER, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner), "/tmp/r279_inner_firstcol.py")
    sftp.close()
    o, e = sh("docker cp /tmp/r279_inner_firstcol.py "
              f"{cname}:/tmp/r279_inner_firstcol.py && "
              f"docker exec {cname} python /tmp/r279_inner_firstcol.py; echo RC=$?")
    post, _ = sh(f"cd {bak} && sha256sum * 2>/dev/null")
    c.close()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    body = (f"# 容器备份目录：{bak}\n# 跑前三件 sha：\n{pre}# 跑后三件 sha：\n{post}"
            f"\n{e.strip() and '[stderr]\n' + e or ''}{o}")
    OUT.write_text(body, encoding="utf-8")

    print("跑后三件 sha：\n" + post.rstrip())
    if pre.strip() != post.strip() or not pre.strip():
        print("🔴 备份目录里盘上存在的那些件跑前跑后不一致（或没量到）⇒ RC=2（只读没成立，读数作废）")
        return 2
    got = [ln.split()[-1] for ln in pre.strip().splitlines()]
    print("✅ 跑前跑后逐字相等的文件共 %d 件：%s｜🔴 这只对**备份目录里实际存在**的件成立；"
          "容器里没有的 -wal/-shm＝没量过，不声称它们相等" % (len(got), ", ".join(got)))

    line = next((l for l in o.splitlines() if l.startswith("PROBE_JSON=")), "")
    if not line or "RO_SELFTEST=OK" not in o:
        print(f"🔴 探针没出读数或只读自证没印出来 ⇒ RC=2\n{o[-500:]}")
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    JSON_OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"逐值已落 {JSON_OUT}")

    sc = d["selfcheck"]
    checks = [("E3a 表头首列字符数集 == [2]", sc["a_head_chars"] == [2], str(sc["a_head_chars"])),
              ("E3a 正文首列字符数集 == [3]", sc["a_body_chars"] == [3], str(sc["a_body_chars"])),
              ("E3b 夹具读数枚数 == [表头 1, 正文 1]（分隔行没被当正文）", sc["b_readings_count"] == [1, 1], str(sc["b_readings_count"])),
              ("E3c 非表格正文读出 0 条", sc["c_no_table_readings"] == 0, str(sc["c_no_table_readings"])),
              ("E3d 牙·首列那格 URL：无空格片段 == 整格字符数 且 > 首列宽",
               sc["d_url_pair"][0] == sc["d_url_pair"][1] and sc["d_url_pair"][1] > n_em, str(sc["d_url_pair"]))]
    bad = [f"{n}（读到 {v}）" for n, ok, v in checks if not ok]
    for n, ok, v in checks:
        print(("✓ " if ok else "🔴 ") + n + f"｜{v}")
    if bad:
        print("🔴 E3 尺子自证不过 ⇒ 分布作废 RC=2：" + "；".join(bad))
        return 2

    n = d["n_table_msgs"]
    print(f"E2 分母：含表格的 assistant 消息 {n} 条（门槛 ≥10）｜首列读数 表头 {d['n_head_cells']} ＋ 正文 {d['n_data_cells']} 枚")
    if n < 10:
        print(f"判读：分母不足（{n} < 10）⇒ RC=3 独立退出码，这份分布不充当读数")
        return 3

    def show(tag, s):
        if not s or s.get("n", 0) == 0:
            print(f"  {tag}：0 枚（这一档没有样本）")
            return
        print(f"  {tag}：n={s['n']}｜字符数 中位={s['chars_median']} p90={s['chars_p90']} 最大={s['chars_max']} "
              f"｜超 {n_em:g}em 的 {s['chars_over_em']} 枚（{s['chars_over_em'] / s['n']:.2f}）"
              f"｜最长无空格片段 中位={s['run_median']} p90={s['run_p90']} 最大={s['run_max']} "
              f"超 {n_em:g} 的 {s['run_over_em']} 枚")

    print(f"E4 分布（判线 N={n_em:g}）：")
    show("表头首列", d["head"])
    show("正文首列", d["data"])
    for k in sorted(d["by_cols"], key=lambda x: int(x)):
        show(f"{k} 列表·正文首列", d["by_cols"][k]["data"])
    print(f"  表头字符数直方={d['head_hist']}")
    print(f"  正文字符数直方={d['data_hist']}")
    print("  最长的 6 枚正文首列（字符数,无空格片段,列数）：" + json.dumps(d["sample_longest"], ensure_ascii=False))

    p90 = max([x.get("chars_p90") or 0 for x in (d["head"], d["data"])])
    rp90 = max([x.get("run_p90") or 0 for x in (d["head"], d["data"])])
    if p90 <= n_em and rp90 <= n_em:
        v = f"与 {n_em:g}em 相符（字符 p90={p90}、无空格片段 p90={rp90} 都不超）⇒ 未决 50 第二格可收，措辞只写「分布相符」不写「已验证最优」"
    else:
        v = f"与 {n_em:g}em 不符（字符 p90={p90}、无空格片段 p90={rp90}）⇒ 登记并交回拍板，🔴 本轮不自动改 CSS"
    print(f"判读：现网首列长度分布{v}｜FIRSTCOL_RC=0")
    print("🔴 天花板：语料多为历次仪器留下（不是真实用户频率）；字符数≈em 只对中文成立，英文/数字格已另量无空格片段；本轮零产品代码。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

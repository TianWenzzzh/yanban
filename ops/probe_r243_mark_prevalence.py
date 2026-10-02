"""轮 243 Step 1：**全库只读**量两件事——①合并形态角标 `[1, 2, 3]` 在"手里真有 papers"的助手正文里占多少；
②宽尺下**悬空角标**（号集不 ⊆ 1..papers）占多少。零模型调用、零写入。

为什么先量这个：轮 242 那两格都只有 n=8（一次带检索批），而未决 32 的三条处置里，
①「四处加宽」与③「只补仪器计数」的取舍**取决于占比**（§4 step 3：阈值/优先级要来自线上量到的分布，
不是拍脑袋；未决 24 那次也是先量再选）。同一批里"有卡零引用"那一格也需要一个全库分母。

预登记（跑前写死，跑完不许改口）：
  FIX 尺子自证（任一不过 ⇒ RC=2，分布作废）：
    F1 合并形态只新尺认得：`[1, 2, 3]` ⇒ 宽尺 [1,2,3] ∧ 窄尺 []
    F2 千分位不得当角标：`27,875 个节点` ⇒ 两把尺都是 []
    F3 宽尺有牙：papers=3、`见 [2, 5]` ⇒ 宽尺越界 [5] ∧ 窄尺越界 []
    F4 单号等价：`见[2]与【5】与#paper-9` ⇒ 两把尺逐字相同
  种群（现读，不猜）：`messages` 里 role='assistant' 的正文，**且**该 conversation 的 project 在 `papers`
    表里 ≥1 行（有卡场景才谈得上"角标指不指得回去"）。取最近 LIMIT 行（默认 400，按 id 倒序）。
  读数（四态互斥 + 两格独立）：
    A 形态分布：无角标 / 只单号 / 含合并形态（≥1 颗）/ 只有《篇名》痕迹（宽尺 0 而闸门认）
    B 悬空角标（宽尺号集 ⊄ 1..papers 的行数，逐例印 pid 与号集，最多印 12 例）
    C 时间集中度（§0.13）：有日期列就按日桶，没有就按 id 十等分（**明说是哪一种**），
      并印「合并形态行数落在最近三分之一的比例」
    D 有卡零角标（宽尺 0 颗）行数——未决 32 与"有卡零引用"那格共用的分母
  N：有效行 < 60 ⇒ RC=4（这份分布不充当读数，既不读成"没问题"也不读成"有问题"）
退出码：0=自证全过且 B=0｜2=够不着/表或列对不上/自证不过｜3=B ≥1（逐例印出）｜4=样本不足
用法：PYTHONUTF8=1 /d/anaconda/python.exe -u 输出/scripts/probe_r243_mark_prevalence.py [--limit=400]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
sys.path.insert(0, str(Path(__file__).resolve().parent))
LOG = ROOT / "输出" / "_logs" / "r243_mark_prevalence.log"
DB = "/app/data/yanban.db"
MIN_N = 60

SEQ = r"\d{1,3}(?:\s*[,，、]\s*\d{1,3})*"
NARROW = re.compile(r"\[(\d{1,3})\]|【(\d{1,3})】|#paper-(\d{1,3})")
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(" + SEQ + r")】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")

INNER = r'''
import json, re, sqlite3
DB = "__DB__"
LIMIT = __LIMIT__
NARROW = re.compile(r"\[(\d{1,3})\]|【(\d{1,3})】|#paper-(\d{1,3})")
SEQ = r"\d{1,3}(?:\s*[,，、]\s*\d{1,3})*"
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(\d{1,3})】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")

def m_narrow(t):
    return [int(next(g for g in gr if g)) for gr in NARROW.findall(t or "")]

def m_wide(t):
    out = []
    for a, b, c in WIDE.findall(t or ""):
        for p in SEP.split(a or b or c):
            if p.strip():
                out.append(int(p.strip()))
    return out

conn = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)   # 只读打开：物理上不可能写
conn.execute("PRAGMA query_only=ON")
cols = {t: [r[1] for r in conn.execute("PRAGMA table_info(" + t + ")")] for t in ("messages", "conversations", "papers")}
print("SCHEMA=" + json.dumps(cols, ensure_ascii=False))
for need in ("messages", "conversations", "papers"):
    if need not in cols:
        print("INNER_RC=2"); raise SystemExit(2)
date_col = next((c for c in cols["messages"] if re.search(r"creat|time|_at$|^ts", c)), "")
role_col = "role" if "role" in cols["messages"] else ""
proj_col = "project_id" if "project_id" in cols["conversations"] else ""
pid_col = "id" if "id" in cols["conversations"] else cols["conversations"][0]
if not role_col or not proj_col:
    print("INNER_RC=2"); raise SystemExit(2)
sel = ("SELECT m.id, c." + proj_col + " pid, m." + role_col + " role, m.content"
       + (", m." + date_col if date_col else "")
       + " FROM messages m JOIN conversations c ON m.conversation_id=c." + pid_col
       + " ORDER BY m.id DESC LIMIT " + str(LIMIT * 6))
rows = []
for r in conn.execute(sel):
    rid, pid, role, content = r[0], r[1], r[2], r[3] or ""
    stamp = r[4] if date_col else ""
    if role != "assistant":
        continue
    n = conn.execute("SELECT COUNT(*) FROM papers WHERE project_id=?", (pid,)).fetchone()[0]
    if n < 1:
        continue
    rows.append(dict(id=rid, pid=pid, n=n, text=content, stamp=str(stamp)))
    if len(rows) >= LIMIT:
        break
print("DATE_COL=" + (date_col or "无"))
out = []
for r in rows:
    mn, mw = m_narrow(r["text"]), m_wide(r["text"])
    dang = sorted({x for x in mw if not (1 <= x <= r["n"])})
    out.append(dict(id=r["id"], pid=r["pid"], n=r["n"], stamp=r["stamp"],
                    narrow=mn, wide=mw, dang=dang, book=bool(re.search(r"《", r["text"]))))
print("ROWS=" + json.dumps(out, ensure_ascii=False))
print("INNER_RC=0")
'''


def sh(line: str) -> None:
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def marks_narrow(t):
    return [int(next(g for g in gr if g)) for gr in NARROW.findall(t or "")]


def marks_wide(t):
    out = []
    for a, b, c in WIDE.findall(t or ""):
        for p in SEP.split(a or b or c):
            if p.strip():
                out.append(int(p.strip()))
    return out


def fixtures() -> tuple[bool, list[str]]:
    merged = "依据 [1, 2, 3]。"
    f1 = marks_wide(merged) == [1, 2, 3] and marks_narrow(merged) == []
    t2 = "包含27,875个节点和1,679个类别。"
    f2 = marks_wide(t2) == [] and marks_narrow(t2) == []
    f3 = (sorted({x for x in marks_wide("见 [2, 5]。") if not (1 <= x <= 3)}) == [5]
          and [x for x in marks_narrow("见 [2, 5]。") if not (1 <= x <= 3)] == [])
    t4 = "见[2]与【5】与#paper-9"
    f4 = marks_wide(t4) == marks_narrow(t4) == [2, 5, 9]
    return f1 and f2 and f3 and f4, [
        f"F1 合并形态只新尺认得：宽={marks_wide(merged)} 窄={marks_narrow(merged)} ⇒ {f1}",
        f"F2 千分位不当角标：宽={marks_wide(t2)} 窄={marks_narrow(t2)} ⇒ {f2}",
        f"F3 宽尺有牙（papers=3）：⇒ {f3}",
        f"F4 单号等价：宽={marks_wide(t4)} 窄={marks_narrow(t4)} ⇒ {f4}"]


def cloud() -> tuple[str, str]:
    from run_blind_eval import HOST, password   # 地址与口令取法沿用既有仪器同一入口
    return HOST, password()


def authored_pids() -> tuple[set[str], int]:
    """我自己在批量里造的项目 pid：只认「〔样本 N〕pid=」这种逐样本记账行（来源可指名）。"""
    pat = re.compile(r"〔样本 ?\d+〕pid=([0-9a-f]{12})")
    hits: set[str] = set()
    files = 0
    for f in sorted((ROOT / "输出" / "_logs").glob("*.log")):
        txt = f.read_text(encoding="utf-8", errors="replace")
        found = pat.findall(txt)
        if found:
            files += 1
            hits.update(found)
    return hits, files


def main() -> int:
    limit = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), "400"))
    ok, notes = fixtures()
    for n in notes:
        sh("  " + n)
    sh(f"=== 轮 243 全库只读：合并形态角标与悬空角标的占比（种群=有卡助手正文，最近 {limit} 行）===")
    if not ok:
        sh("判读：尺子自证不过 ⇒ RC=2，分布作废")
        return 2
    import paramiko
    host, pw = cloud()
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(host, username="root", password=pw, timeout=30)

    def run(cmd, t=240):
        _i, o, e = c.exec_command(cmd, timeout=t)
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    ps, _ = run("docker ps --format '{{.Names}}'")
    cname = next((ln for ln in ps.splitlines() if ln.startswith("yanban-") and "leader" in ln), "")
    if not cname:
        sh("🔴 没找到 yanban-leader 容器 ⇒ RC=2（够不着）")
        return 2
    inner = INNER.replace("__LIMIT__", str(limit)).replace("__DB__", DB)
    assert "__LIMIT__" not in inner and "__DB__" not in inner, "占位符没被替换 ⇒ 送进容器的脚本是半成品"
    sftp = c.open_sftp()
    with sftp.open("/tmp/r243_inner.py", "w") as f:
        f.write(inner)
    sftp.close()
    o, e = run("docker cp /tmp/r243_inner.py " + cname + ":/tmp/r243_inner.py && "
               "docker exec " + cname + " python /tmp/r243_inner.py; echo IRC=$?")
    if "IRC=0" not in o:
        sh(f"🔴 容器内探针没跑完（{o[-300:]} {e[-200:]}）⇒ RC=2")
        return 2
    schema = json.loads(next(x for x in o.splitlines() if x.startswith("SCHEMA="))[len("SCHEMA="):])
    sh(f"  容器={cname}｜messages 列={schema['messages']}｜日期列={next((x for x in o.splitlines() if x.startswith('DATE_COL=')), 'DATE_COL=?')}")
    rows = json.loads(next(x for x in o.splitlines() if x.startswith("ROWS="))[len("ROWS="):])
    if len(rows) < MIN_N:
        sh(f"🔴 有卡助手正文只取到 {len(rows)} 行（下限 {MIN_N}）⇒ RC=4，这份分布不充当读数")
        return 4

    none_single = sum(1 for r in rows if not r["wide"])
    # 合并形态＝宽尺读到 ≥1 颗而窄尺一颗都读不到（两把尺的差集就是这一族）
    merged = [r for r in rows if r["wide"] and not r["narrow"]]
    single_only = [r for r in rows if r["wide"] and r["narrow"]]
    book_only = [r for r in rows if not r["wide"] and r["book"]]
    dang = [r for r in rows if r["dang"]]
    n = len(rows)
    sh(f"A 形态分布（n={n}）：无任何角标 {none_single}（{none_single/n:.3f}）｜"
       f"含合并形态 {len(merged)}（{len(merged)/n:.3f}）｜只单号 {len(single_only)}（{len(single_only)/n:.3f}）｜"
       f"其中只有《篇名》痕迹 {len(book_only)}（{len(book_only)/n:.3f}）")
    sh(f"D 有卡却零角标（宽尺 0 颗）：{none_single}/{n}＝{none_single/n:.3f}（未决 32 与『有卡零引用』共用的分母）")
    sh(f"B 宽尺下悬空角标：{len(dang)}/{n}" + ("（最多印 12 例）" if dang else ""))
    for r in dang[:12]:
        sh(f"    id={r['id']} pid={str(r['pid'])[:12]} papers={r['n']} 宽尺={r['wide']} 越界={r['dang']}")

    dated = all(r["stamp"] and re.match(r"^\d{4}-\d{2}-\d{2}", r["stamp"]) for r in rows)
    if dated:
        from collections import Counter
        # E 采样窗本身的时间集中度：种群 400 行落在哪几天（§0.13——分母是不是"一段长时段"要能核对）
        pdays = Counter(r["stamp"][:10] for r in rows)
        ptop = ", ".join(f"{d}:{k}" for d, k in sorted(pdays.items(), key=lambda t: (-t[1], t[0]))[:8])
        top_d, top_k = sorted(pdays.items(), key=lambda t: (-t[1], t[0]))[0]
        pids = {str(r["pid"]) for r in rows}
        sh(f"E 采样窗（种群 n={n}）跨度 {len(pdays)} 天｜不同项目 {len(pids)} 个｜"
           f"最大单日 {top_d} 占 {top_k}/{n}＝{top_k/n:.3f}｜按日 top8 = {ptop}")
        zdays = Counter(r["stamp"][:10] for r in rows if not r["wide"])
        sh(f"  其中零角标的按日分布 top6 = "
           f"{', '.join(f'{d}:{k}' for d, k in sorted(zdays.items(), key=lambda t: (-t[1], t[0]))[:6])}")
        days = Counter(r["stamp"][:10] for r in merged)
        top = ", ".join(f"{d}:{k}" for d, k in sorted(days.items(), key=lambda t: -t[1])[:6])
        sh(f"C 时间集中度（按日）：合并形态行日期分布 top6 = {top or '无'}")
    else:
        ids = sorted((r["id"] for r in rows), reverse=True)
        cut = ids[len(ids) // 3] if ids else 0
        recent = sum(1 for r in merged if r["id"] >= cut)
        sh(f"C 时间集中度（无可用日期列 ⇒ 按 id 最近三分之一）：合并形态 {recent}/{len(merged)} 落在最近段")
    if merged:
        ex = merged[0]
        sh(f"  合并形态示例 id={ex['id']} pid={str(ex['pid'])[:12]} papers={ex['n']} 宽尺={ex['wide']} 窄尺={ex['narrow']}")

    # F 归因分桶：采样窗里有多少行来自我自己批量造的项目（配对键＝pid 前 12 位，来源可指名）
    mine, n_files = authored_pids()
    if not mine:
        sh("F 归因分桶：本地日志里没有「〔样本 N〕pid=」记账行 ⇒ 这一格无人守，不读成\"全是自然流量\"")
    else:
        keys = [str(r["pid"])[:12] for r in rows]
        mine_rows = [r for r, k in zip(rows, keys) if k in mine]
        oth_rows = [r for r, k in zip(rows, keys) if k not in mine]
        zm = sum(1 for r in mine_rows if not r["wide"])
        zo = sum(1 for r in oth_rows if not r["wide"])
        cm = sum(1 for r in mine_rows if r["wide"] and not r["narrow"])
        co = sum(1 for r in oth_rows if r["wide"] and not r["narrow"])
        sh(f"F 归因分桶（自造 pid 来自 {n_files} 份日志、共 {len(mine)} 个；配对键＝pid 前 12 位）："
           f"我造的项目 {len(mine_rows)} 行（零角标 {zm}｜合并 {cm}）｜"
           f"其它项目 {len(oth_rows)} 行（零角标 {zo}｜合并 {co}）")
        if oth_rows:
            sh(f"  ⇒ 扣掉自造流量后：合并形态 {co}/{len(oth_rows)}＝{co/len(oth_rows):.3f}｜"
               f"零角标 {zo}/{len(oth_rows)}＝{zo/len(oth_rows):.3f}"
               f"（注意『零角标』是项目级有卡口径，不等于这一轮有可引依据）")
    if dang:
        sh(f"判读：尺子自证 4/4 过，但宽尺抓到悬空角标 {len(dang)} 例 ⇒ RC=3")
        return 3
    sh(f"判读：尺子自证 4/4 过、悬空角标 0 例（n={n}）⇒ RC=0；合并形态 {len(merged)}/{n}＝{len(merged)/n:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

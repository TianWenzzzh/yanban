"""轮 234 只读探针（未决 24 的"先量再选"）：现网形状回合里 markdown 表格出现的占比。

模板是 `probe_r227_shape_volume.py`（那支量的是句数分布、判读行钉在未决 20），本支只换判据对象：
学生点了形状的那些回合里，助手正文含「以 `|` 开头的表格行」占多少 —— 这型既不带终止标点分行、
也不命中清单标记，所以现有 over_shape 的 terse 那一族数不到它（轮 234 样本 7/8 屏面判"接住"）。

判线（跑前写死，bands 沿用轮 227 那三档，不新造尺度）：
  D1 样本量：形状回合 n_pairs ≥ 10 才出分布结论；不足 ⇒ **RC=3 独立退出码**（这份分布不充当读数）
  D2 占比：表格占比 ≥0.5 ⇒ 系统性；<0.2 ⇒ 偶发；0.2—0.5 ⇒ 中间态（两个下一步都做，不假装已决）。
     另数「句数 ≤2 且含表格」那一格 —— 这才是"仪器看得见而闸门看不见"的种群，决策②要看它。
  D3 尺子自证：表格尺对真表格夹具 ≥1、对纯句子夹具 0、对编号清单夹具 0；分句尺对一句话 1、三句 3。
     任一不过 ⇒ 分布作废（RC=2）。
只读自证：SQL 只有 SELECT；探针只落 /tmp（宿主机 + 容器各一份）。零模型调用。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

OUT = Path("E:/AIC智能体迁移包/输出/_logs/r234_table_share.log")

INNER = r'''
import json, re, statistics, sqlite3
from companion import db as _dbmod
SHAPE = re.compile("(一句话|简短|简洁|不要展开|别展开|不用展开|三行|两行|几条|列三条|少一点|别太长)")
SENT = re.compile("[。！？!?]+")
# 轮 276 S2（未决 48）：连库方式换成物理只读，三件一起——mode=ro＋query_only＋当场验一次「写被拒」。
# 只读打不开就 RC=2，绝不「顺手」退回写连接；写居然成功 ⇒ 这台不是只读，读数作废。
conn = sqlite3.connect("file:" + str(_dbmod.DB_PATH).replace("\\", "/") + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
try:
    conn.execute("CREATE TABLE _r276_ro_guard(x)")
    print("RO_SELFTEST=FAIL（写居然成功了 ⇒ 这台不是只读，不读任何结论）")
    raise SystemExit(2)
except sqlite3.OperationalError:
    print("RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + str(_dbmod.DB_PATH))
rows = conn.execute(
    "SELECT m.id, c.project_id, m.role, m.content FROM messages m "
    "JOIN conversations c ON c.id = m.conversation_id ORDER BY m.id ASC").fetchall()

def table_lines(body):
    return [ln for ln in body.splitlines() if ln.strip().startswith("|")]

pairs = []
for i, r in enumerate(rows):
    if r[2] != "user":
        continue
    ut = r[3] or ""
    if not SHAPE.search(ut):
        continue
    nxt = rows[i + 1] if i + 1 < len(rows) else None
    if not nxt or nxt[2] != "assistant":
        continue
    body = (nxt[3] or "").strip()
    tl = table_lines(body)
    sents = [s.strip() for s in SENT.split(body) if len(s.strip()) > 1]
    pairs.append({"uid": r[0], "aid": nxt[0], "pid": (r[1] or "")[:8],
                  "tl": len(tl),
                  "cols": max([len(ln.strip().strip("|").split("|")) for ln in tl] or [0]),
                  "sents": len(sents), "chars": len(body), "ut": ut[:40]})

# D3 尺子自证：夹具必须与真实文本同形（每句 ≥2 字，见 r227:53-54 那两条实测注释）
F_TABLE = "| 公开数据集名称 | 适合原因 |\n| --- | --- |\n| KDD Cup 99 | 异常检测常用 |"
F_SENT1 = "图神经网络最常用的公开数据集是 Cora。"
F_SENT3 = "第一句说明范围。第二句给出方法。第三句留下待办。"
F_LIST = "1. 先看数据集\n2. 再看方法\n3. 最后看指标"
sc = {
    "table_on_table": len(table_lines(F_TABLE)),
    "table_on_sentence": len(table_lines(F_SENT1)),
    "table_on_list": len(table_lines(F_LIST)),
    "sent_on_one": len([s for s in SENT.split(F_SENT1) if len(s.strip()) > 1]),
    "sent_on_three": len([s for s in SENT.split(F_SENT3) if len(s.strip()) > 1]),
}
tbl = [p for p in pairs if p["tl"] >= 1]
tbl_terse = [p for p in tbl if p["sents"] <= 2]
print("PROBE_JSON=" + json.dumps({
    "n_pairs": len(pairs), "n_tables": len(tbl),
    "rate_table": (len(tbl) / len(pairs)) if pairs else None,
    "n_table_terse": len(tbl_terse),
    "rate_table_terse": (len(tbl_terse) / len(pairs)) if pairs else None,
    "median_tl": statistics.median([p["tl"] for p in tbl]) if tbl else None,
    "cols_hist": {str(k): sum(1 for p in tbl if p["cols"] == k)
                  for k in sorted({p["cols"] for p in tbl})},
    "n_projects": len({p["pid"] for p in pairs}),
    "selfcheck": sc,
    "sample": tbl[:12],
}, ensure_ascii=True))
'''


def main() -> int:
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
    inner = Path("E:/AIC智能体迁移包/输出/_scratch/r234_inner_table_share.py")
    inner.write_text(INNER, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner), "/tmp/r234_inner_table_share.py")
    sftp.close()
    o, e = sh("docker cp /tmp/r234_inner_table_share.py "
              f"{cname}:/tmp/r234_inner_table_share.py && "
              f"docker exec {cname} python /tmp/r234_inner_table_share.py; echo RC=$?")
    c.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((l for l in o.splitlines() if l.startswith("PROBE_JSON=")), "")
    if not line:
        print(f"🔴 探针没出读数 ⇒ RC=2\n{o[-400:]}\n{e[-300:]}")
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    sc = d["selfcheck"]
    ok = (sc["table_on_table"] >= 1 and sc["table_on_sentence"] == 0
          and sc["table_on_list"] == 0 and sc["sent_on_one"] == 1 and sc["sent_on_three"] == 3)
    print("D3 尺子自证（表格尺 3 格 + 分句尺 2 格）：" + json.dumps(sc))
    if not ok:
        print("🔴 D3 不过 ⇒ 分布作废 RC=2（不读成'没问题'也不读成'有问题'）")
        return 2
    n = d["n_pairs"]
    print(f"D1 样本量：形状回合 n_pairs={n}（门槛 ≥10）｜涉及 project {d['n_projects']} 颗")
    if n < 10:
        print(f"判读：样本不足（{n} < 10）⇒ RC=3 独立退出码，这份分布不充当读数")
        return 3
    rate = d["rate_table"]
    print(f"D2 分布：含表格 {d['n_tables']}/{n} ⇒ 占比 {rate:.2f}"
          f"｜其中「句数≤2 也含表格」（＝仪器判接住那一格）{d['n_table_terse']} 例 "
          f"= 占形状回合 {d['rate_table_terse']:.2f}")
    print(f"        表格行数中位={d['median_tl']}｜列数直方={d['cols_hist']}"
          f"（'一行两列'这类要不要判，看这里）")
    print("样本前 6：" + "；".join(f"#{p['aid']} 表格行{p['tl']} 列{p['cols']} 句{p['sents']} "
                                   f"字{p['chars']}" for p in d["sample"][:6]))
    if rate >= 0.5:
        v = "系统性 ⇒ 处置②（把表格标记并入形状尺）值得做，须配用例＋植入，且给'无从核对上界'留不判的界"
    elif rate < 0.2:
        v = "偶发 ⇒ 处置①（认它合格）证据更强，但未决 24 不收，仍交回拍板"
    else:
        v = "中间态 ⇒ 两个下一步都要做（补线上复现样本 + 起草判据），不假装已决"
    print(f"判读：未决 24 定性为{v}｜MEASURE_RC=0")
    print("🔴 已知限制：现网这份语料绝大多数是历次仪器自己留下的对话（探针项目按 §5.6 不删），"
          "不是真实学生语料 ⇒ 占比读成'模型在这类提问下的形状习惯'，不读成'真实用户遇到的频率'")
    return 0


if __name__ == "__main__":
    sys.exit(main())

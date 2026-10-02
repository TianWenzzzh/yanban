"""轮 243 Step 2：把「有卡却零角标 0.42」这一格从**项目级口径**收到**轮级口径**（全库只读，零模型调用）。

预登记（写死在跑之前，跑完不改判据）
  P0 种群与尺子沿用 Step 1：同一容器 yanban-leader-1、同一库只读（mode=ro + PRAGMA query_only=ON）、
     role='assistant'、所属项目 papers ≥1、按 m.id 倒序取最近 --limit 行（默认 400）。
     角标尺＝宽尺（认 [1, 2, 3] 这种合并形态），与闸门那条窄尺不同源 ⇒ 这一格判据独立（§0.10）。
  P1 每行配「同一会话里 id 严格小于它、role='user' 的最近一条」当这一轮的原话；配不到 ⇒ 单独一桶
     「无前置轮」，**不许**把它当 wants_results=False（那是把"读不到"读成"没要求"）。
  P2 轮型键现取产品函数（在容器内 import 线上那一份，不在这份仪器里抄正则）：
     interview_agent.wants_results(原话) —— 学生是否显式要结果；mentor.shape_requested(原话) —— 是否点了形状。
     这两个都是纯文本函数，零模型调用；它们的语义强度只到"显式说了这类话"，不等于"这一轮有可引依据"。
  P3 轮级依据可读性：量 messages.meta_json 顶层键分布（多少行 NULL/空对象、有哪些键）。
     若库里没有任何轮级 papers/依据键 ⇒ 读数只能是"轮级有依据率不可从库读"，并登记成可追溯轴的一格，
     不许拿项目级 0.42 冒充轮级率。
  P4 交叉表：宽尺零角标率分别按 (a) wants_results 真/假/无前置轮 (b) shape_requested 真/假 报，
     每格都带自己的分母；时间集中度按日报最大单日占比。

退出码语义（不设"合格率"阈值——§4 step 3 要求阈值出处来自线上分布，这里没有可核对的上界就不猜）
  RC=0 尺子自证过 + 种群 ≥ MIN_N + 主格（kind='deliver' ∧ paper_count>0）分母非空且不等于全population
  RC=2 仪器够不着（容器/库/产品模块 import 失败）⇒ 分布作废
  RC=4 种群 < MIN_N ⇒ 不充当读数
  RC=3 主格没分辨力（某一只桶吃掉全部行）⇒ 先修尺子，不写率

轮 243 Step 2b 修订（跑完第一轮之后加的，第一轮的 RC=3 读数原样留在 r243_zero_mark_bucket_run2_proxyruler.log）
  第一轮实测：代理尺 wants_results 只覆盖 8/400，shape_requested 命中 0/400 ⇒ 代理尺在这份流量上没分辨力，
  判 RC=3 是护栏在做事。同轮 B 那行量出产品**自己**往 meta_json 写了轮级键（400/400 行都在），出处
  `companion/conversation/dialogue_manager.py:421-424` finalize_turn：kind ∈ {clarify, deliver}、
  paper_count=len(turn['papers'])。⇒ 主判据换成这两个键（程序知不知道这一轮有几篇可依），
  wants_results/shape_requested 降级为"代理尺饱和计数"，只申报不参与判定。
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
sys.path.insert(0, str(Path(__file__).resolve().parent))
LOG = ROOT / "输出" / "_logs" / "r243_zero_mark_bucket.log"
DB = "/app/data/yanban.db"
MIN_N = 60

INNER = r'''
import json, re, sqlite3, sys
DB = "__DB__"
LIMIT = __LIMIT__
SEQ = r"\d{1,3}(?:\s*[,，、]\s*\d{1,3})*"
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(" + SEQ + r")】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")

def wide_marks(t):
    out = []
    for a, b, c in WIDE.findall(t or ""):
        for p in SEP.split(a or b or c):
            if p.strip():
                out.append(int(p.strip()))
    return out

sys.path.insert(0, "/app")
try:
    from companion.conversation.interview_agent import wants_results
    from companion.conversation.mentor import shape_requested
except Exception as ex:
    print("IMPORT_ERR=" + repr(ex)); print("INNER_RC=2"); raise SystemExit(2)
print("PRODUCT_SRC=" + repr(wants_results.__module__) + "|" + repr(shape_requested.__module__))

# 尺子自证：产品函数必须是纯文本且在这两条夹具上分开（正/负对照）
FIX_POS = "先给我看看这几篇论文，直接开始吧"
FIX_NEG = "我现在手上有三篇文献，想请你逐条讲一下它们的研究方法差异和各自的局限，写得详细一点。"
fp, fn = bool(wants_results(FIX_POS)), bool(wants_results(FIX_NEG))
sp = bool(shape_requested("回一句话就好，别超过两句"))
print("FIXPOS_wants=%s FIXNEG_wants=%s FIXshape=%s" % (fp, fn, sp))
if not (fp and not fn):
    print("INNER_RC=2"); raise SystemExit(2)

conn = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
cols = {t: [r[1] for r in conn.execute("PRAGMA table_info(" + t + ")")] for t in ("messages", "conversations", "papers")}
missing = [t for t in ("messages", "conversations", "papers") if t not in cols]
if missing:
    print("MISSING_TABLES=" + json.dumps(missing)); print("INNER_RC=2"); raise SystemExit(2)
pid_col = "id" if "id" in cols["conversations"] else cols["conversations"][0]
sel = ("SELECT m.id, m.conversation_id, c.project_id, m.content, m.meta_json, m.created_at"
       " FROM messages m JOIN conversations c ON m.conversation_id=c." + pid_col +
       " WHERE m.role='assistant' ORDER BY m.id DESC LIMIT " + str(LIMIT * 6))
prev_sql = ("SELECT content FROM messages WHERE conversation_id=? AND role='user' AND id<?"
            " ORDER BY id DESC LIMIT 1")
rows = []
for rid, conv, pid, content, meta, stamp in conn.execute(sel):
    n = conn.execute("SELECT COUNT(*) FROM papers WHERE project_id=?", (pid,)).fetchone()[0]
    if n < 1:
        continue
    rows.append(dict(id=rid, conv=conv, pid=str(pid), n=n, text=content or "", meta=meta, stamp=str(stamp)))
    if len(rows) >= LIMIT:
        break
for r in rows:
    one = conn.execute(prev_sql, (r["conv"], r["id"])).fetchone()
    r["turn"] = one[0] if one and one[0] else ""
    r["has_turn"] = bool(one and one[0])
    r["wants"] = (bool(wants_results(r["turn"])) if r["has_turn"] else None)
    r["shape"] = (bool(shape_requested(r["turn"])) if r["has_turn"] else None)
    r["wide"] = wide_marks(r["text"])
    try:
        mj = json.loads(r["meta"]) if r["meta"] else {}
        r["keys"] = sorted(mj.keys()) if isinstance(mj, dict) else ["<非对象>"]
        r["kind"] = (mj.get("kind") if isinstance(mj, dict) else None)
        r["pc"] = (mj.get("paper_count") if isinstance(mj, dict) else None)
        r["changed"] = (mj.get("changed") if isinstance(mj, dict) else None)
    except Exception:
        mj = {}
        r["keys"] = ["<解析失败>"]
        r["kind"] = None
        r["pc"] = None
        r["changed"] = None
    r["nested"] = {}
    if isinstance(mj, dict):
        for k, v in mj.items():
            if isinstance(v, dict):
                r["nested"][k] = sorted(v.keys())
print("ROWS=" + json.dumps([{k: r[k] for k in ("id", "pid", "n", "stamp", "has_turn", "wants", "shape",
                                                "wide", "keys", "nested", "kind", "pc", "changed")} for r in rows], ensure_ascii=False))
print("INNER_RC=0")
'''


def sh(line: str) -> None:
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def cloud() -> tuple[str, str]:
    from run_blind_eval import HOST, password   # 地址与口令取法沿用既有仪器同一入口
    return HOST, password()


def main() -> int:
    limit = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), "400"))
    sh(f"=== 轮 243 Step 2：零角标的轮级分桶（种群同 Step 1，最近 {limit} 行，mode=ro 零模型调用）===")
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
    # 护栏：内层脚本是字符串，外层 py_compile 看不见它的语法 —— 先本地 compile 再上传，
    # 否则语法错要到容器里才暴露（实测第一次跑就是这样：IRC=1 SyntaxError，RC=2 且零读数）。
    try:
        compile(inner, "<inner r243 bucket>", "exec")
    except SyntaxError as ex:
        sh(f"🔴 内层脚本本地 compile 就红：{ex.__class__.__name__}: {ex.msg}@行{ex.lineno} ⇒ RC=2（不送进容器）")
        return 2
    sftp = c.open_sftp()
    with sftp.open("/tmp/r243_bucket.py", "w") as f:
        f.write(inner)
    sftp.close()
    o, e = run("docker cp /tmp/r243_bucket.py " + cname + ":/tmp/r243_bucket.py && "
               "docker exec " + cname + " python /tmp/r243_bucket.py; echo IRC=$?")
    if "IRC=0" not in o:
        sh(f"🔴 容器内探针没跑完（尾：{o[-300:]} {e[-200:]}）⇒ RC=2")
        return 2
    fix = next((x for x in o.splitlines() if x.startswith("FIXPOS_wants=")), "FIXPOS_wants=?")
    src = next((x for x in o.splitlines() if x.startswith("PRODUCT_SRC=")), "PRODUCT_SRC=?")[len("PRODUCT_SRC="):]
    sh(f"  产品函数来源={src}｜尺子自证（容器内现判）：{fix}")
    rows = json.loads(next(x for x in o.splitlines() if x.startswith("ROWS="))[len("ROWS="):])
    n = len(rows)
    if n < MIN_N:
        sh(f"🔴 只取到 {n} 行（下限 {MIN_N}）⇒ RC=4，这份分布不充当读数")
        return 4

    def bucket(label, pred):
        sel_rows = [r for r in rows if pred(r)]
        m = len(sel_rows)
        z = sum(1 for r in sel_rows if not r["wide"])
        sh(f"  {label}：{m} 行｜零角标 {z}" + (f"＝{z/m:.3f}" if m else "（分母为 0）"))
        return m, z

    sh(f"A 轮级主格（键由产品自己写进 meta_json，出处 dialogue_manager.py:421-424；种群 n={n}）：")
    kd = Counter(str(r["kind"]) for r in rows)
    sh("  kind 取值分布：" + "、".join(f"{k}:{v}" for k, v in kd.most_common(8)))
    pc_none = sum(1 for r in rows if r["pc"] is None)
    sh(f"  paper_count 缺失/非整数的行：{pc_none}/{n}")
    main = bucket("主格 kind='deliver' ∧ paper_count>0（这一轮程序手上有依据）",
                  lambda r: str(r["kind"]) == "deliver" and isinstance(r["pc"], int) and r["pc"] > 0)
    no_ev = bucket("对照格 kind='deliver' ∧ paper_count==0（程序自己说这篇没依据）",
                   lambda r: str(r["kind"]) == "deliver" and r["pc"] == 0)
    clar = bucket("对照格 kind='clarify'（反问轮）", lambda r: str(r["kind"]) == "clarify")
    pcs = Counter(str(r["pc"]) for r in rows if isinstance(r["pc"], int))
    sh("  paper_count 取值分布 top8：" + "、".join(f"{k}:{v}" for k, v in pcs.most_common(8)))
    mism = [r for r in rows if isinstance(r["pc"], int) and r["pc"] > r["n"]]
    sh(f"  轮级 paper_count 大于项目级 papers 数的行：{len(mism)}/{n}")
    for r in mism[:6]:
        w = r["wide"]
        over_proj = sorted({x for x in w if x > r["n"]})
        over_turn = sorted({x for x in w if x > r["pc"]})
        sh(f"    id={r['id']} pid={str(r['pid'])[:12]} 轮级 pc={r['pc']} 项目级 papers={r['n']} "
          f"角标={w} 最大={max(w) if w else '无'}"
          f"｜按项目级数越界={over_proj or '无'}｜按轮级数越界={over_turn or '无'}")
    shown = [r for r in rows if str(r["kind"]) == "deliver"
             and isinstance(r["pc"], int) and r["pc"] > 0 and not r["wide"]][:6]
    sh("  例（主格里零角标的前 6 行）："
       + ("；".join(f"id={r['id']} pid={str(r['pid'])[:12]} pc={r['pc']} {r['stamp'][:10]}" for r in shown)
          or "无"))

    sh("B 代理尺饱和计数（第一轮量出来就知道没分辨力，此处只申报、不参与判定）：")
    w1 = bucket("  wants_results=True（显式要结果的轮）", lambda r: r["wants"] is True)
    bucket("  wants_results=False", lambda r: r["wants"] is False)
    bucket("  无前置 user 轮", lambda r: r["wants"] is None)
    bucket("  shape_requested=True（原话里点了形状）", lambda r: r["shape"] is True)

    kc = Counter()
    empty = sum(1 for r in rows if not r["keys"])
    for r in rows:
        for k in r["keys"]:
            kc[k] += 1
    sh(f"D meta_json 顶层键分布（{n} 行里空/NULL {empty} 行）："
       + ("、".join(f"{k}:{v}" for k, v in kc.most_common(14)) or "一个键都没有"))
    nested = Counter()
    for r in rows:
        for k, vs in (r["nested"] or {}).items():
            for v in vs:
                nested[f"{k}.{v}"] += 1
    sh(f"  二级键 top12（只在顶层键是对象时展开）："
       + ("、".join(f"{k}:{v}" for k, v in nested.most_common(12)) or "无对象型二级键"))
    days = Counter(r["stamp"][:10] for r in rows if re.match(r"^\d{4}-\d{2}-\d{2}", r["stamp"]))
    if days:
        top_d, top_k = sorted(days.items(), key=lambda t: (-t[1], t[0]))[0]
        sh(f"C 时间集中度：跨度 {len(days)} 天｜最大单日 {top_d} 占 {top_k}/{n}＝{top_k/n:.3f}")

    degenerate = []
    if main[0] == 0:
        degenerate.append("主格分母为 0（没有 kind='deliver' ∧ paper_count>0 的行）")
    if main[0] == n:
        degenerate.append("主格吃掉全部行（没有任何对照可减）")
    if no_ev[0] + clar[0] == 0:
        degenerate.append("两个对照格都空（kind/paper_count 只长出一个取值）")
    if degenerate:
        sh("判读：" + "；".join(degenerate) + f" ⇒ RC=3（轮级键在这份流量上没分辨力，先修尺子，不写率）")
        return 3
    zall = sum(1 for r in rows if not r["wide"])
    pc0_side = Counter(str(r["kind"]) for r in rows if r["pc"] == 0)
    sh(f"结构：paper_count=0 的行只长在 {'、'.join(f'{k}:{v}' for k, v in pc0_side.items()) or '无'} 那一侧"
       f" ⇒ 『deliver ∧ pc=0』分母为 0 是结构现象，不是这一格没查")
    sh(f"  clarify 侧带角标的行：{clar[0] - clar[1]}/{clar[0]}（反问轮里出现角标，形态上没人判过——只报数不判对错）")
    sh(f"判读：主格（deliver ∧ paper_count>0）零角标 {main[1]}/{main[0]}＝{main[1]/main[0]:.3f}"
       f"｜对照 deliver ∧ pc=0：{no_ev[1]}/{no_ev[0]}｜clarify：{clar[1]}/{clar[0]}"
       f"｜项目级上界 {zall}/{n}（口径不同，不可混读）"
       f"｜代理尺 wants=True 只覆盖 {w1[0]}/{n}（已降级为申报，不参与判定）⇒ RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

r"""轮 301 只读预测 v2：在真实 user 行上比**四种主题取法**，为「partner 换尺」选一个不掐真请求的形状。
零模型调用（`llm_topic` 一台都不碰，只在申报里说明它是产品的兜底通道）。

背景（都是现读，不是设想）：
  · 现尺＝`literature_partner._extract_topic`（剥词正则）：在 1403 条真实 user 行上**100% 非空**，
    于是"我编程还行但没跑过模型"这类整句残片被当主题送进 Crossref，捞回观影/科普类垃圾条目
    并以「主题「…」多源检索结果」交给调用方——这就是未决 64(a) 的形状。
  · 直接换成产品规则通道 `capture_topic`：命中只有 38.6%，会把 61.4% 的输入掐成"请补充主题"
    ⇒ 🔴 已被 v1 的实测否掉，别再拿它当修法。
四种候选（跑前写死，逐条算）：
  A 现尺（剥词正则）——基线
  B `capture_topic`——v1 已判"掐太狠"，留作对照
  C A 再过产品的主题合法性谓词 `_topic_ok`——A 有但 C 空＝被挡
  D `capture_topic` 命中则用；不命中且 A 过 `_topic_ok` 才用 A；都不行＝空（组合，本轮候选）
要回答的问题不是"挡了多少"，而是**挡掉的里面有多少是带真请求词的**：
  P 挡掉比例 = (A 非空 ∧ D 空) / 总数
  Q 真请求误伤 = 挡掉的行里，原文含 LIT_WORDS（论文/文献/检索/查找/搜索/综述/参考文献/paper/reference/引用/选题/方向/课题）之一
  R 改进 = A 非空 ∧ D 非空 ∧ D≠A（主题词被换成更干净的名词短语）
退出码（跑前写死）：0=P<0.30 且 Q==0（没误伤带真请求词的行）｜1=Q>0 或 P≥0.30 ⇒ 这个形状不能上线，先修尺
  2=尺/语料取不到（测不了不是产品坏）｜3=样本<60（分母不足不写率）
"""
from __future__ import annotations

import hashlib
import sqlite3
import sys

DB = "/app/data/yanban.db"
COPY = "/tmp/r301_topic_v2_copy.db"
MIN_N = 60
P_FLOOR = 0.30
LIT_WORDS = ("论文", "文献", "检索", "查找", "搜索", "综述", "参考文献", "paper", "reference",
             "citation", "引用", "选题", "课题", "研究方向")


def out(s):
    print(s, flush=True)


def sha12(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main() -> int:
    import os
    try:
        st0 = os.stat(DB)
    except Exception as e:
        out("🔴 线上库读不到：%s ⇒ TOPIC_V2_RC=2" % str(e)[:120])
        return 2
    before = (sha12(DB), st0.st_mtime_ns, st0.st_size)
    out("S0｜跑前 %s sha=%s mtime_ns=%d size=%d" % (DB, before[0], before[1], before[2]))

    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    s.execute("PRAGMA query_only=ON")
    try:
        s.execute("CREATE TABLE IF NOT EXISTS r301_wprobe (x)")
        out("🔴 这条连接接受了写 ⇒ TOPIC_V2_RC=2（只读不成立）")
        return 2
    except sqlite3.OperationalError as e:
        out("S1｜RO_SELFTEST=OK（当场拒写：%s）" % str(e)[:52])
    d = sqlite3.connect(COPY)
    s.backup(d)
    d.close()
    s.close()
    r = sqlite3.connect("file:%s?mode=ro" % COPY, uri=True)
    rows = [t[0] for t in r.execute("SELECT content FROM messages WHERE role='user' "
                                    "AND length(content) BETWEEN 2 AND 400").fetchall()]
    r.close()
    out("S2｜真实 user 行 %d 条（2–400 字切片）" % len(rows))
    if len(rows) < MIN_N:
        out("判读：分母不足 ⇒ TOPIC_V2_RC=3")
        return 3

    sys.path.insert(0, "/app")
    try:
        from companion.intent.extractor import capture_topic, _topic_ok
        from literature_partner import _extract_topic as A
    except Exception as e:
        out("🔴 尺进不来：%r ⇒ TOPIC_V2_RC=2" % (e,))
        return 2

    na = nb = nc = nd = 0
    blocked, hurt, improved = [], [], 0
    for t in rows:
        a = A(t)
        b = capture_topic(t)
        c = a if (a and _topic_ok(a)) else ""
        dd = b or c
        na += bool(a)
        nb += bool(b)
        nc += bool(c)
        nd += bool(dd)
        if a and not dd:
            blocked.append((t, a))
            if any(w in t.lower() for w in LIT_WORDS):
                hurt.append((t, a))
        if a and dd and a.strip() != dd.strip():
            improved += 1
    p_block = len(blocked) / len(rows)
    out("S3｜非空率：A(现尺)=%d/%d(%.3f) B(capture)=%d(%.3f) C(A∧_topic_ok)=%d(%.3f) D(组合)=%d(%.3f)"
        % (na, len(rows), na / len(rows), nb, nb / len(rows), nc, nc / len(rows), nd, nd / len(rows)))
    out("P｜组合尺相对现尺挡掉 = %d 条（占比 %.3f，地板 %.2f）" % (len(blocked), p_block, P_FLOOR))
    out("Q｜其中原文含真请求词的（**误伤**）= %d 条" % len(hurt))
    out("R｜主题词被换得更干净的 = %d 条" % improved)
    out("逐条｜误伤样本（≤12）：")
    for t, a in hurt[:12]:
        out("   - 现尺词=%r｜原文=%s" % (a[:20], t[:74].replace("\n", " ")))
    out("逐条｜挡掉但不含真请求词的（≤8，这些是本来就该挡的）：")
    for t, a in [x for x in blocked if x not in hurt][:8]:
        out("   - 现尺词=%r｜原文=%s" % (a[:20], t[:74].replace("\n", " ")))
    st1 = os.stat(DB)
    after = (sha12(DB), st1.st_mtime_ns, st1.st_size)
    out("S4｜跑后原件与跑前逐字相等=%s" % (after == before,))
    if hurt or p_block >= P_FLOOR:
        out("判读：🔴 误伤 %d 条 或 挡掉占比 %.3f ≥ 地板 ⇒ 这个形状不能上线，先修尺再动 partner"
            "（改判据就是换测试，本轮不动判线）⇒ TOPIC_V2_RC=1" % (len(hurt), p_block))
        return 1
    out("判读：组合尺 D 可上线——挡掉的 %d 条里没有一条原文含真请求词；这是**分母实测**，"
        "真调用臂要等部署后单独复跑才算效果 ⇒ TOPIC_V2_RC=0" % len(blocked))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

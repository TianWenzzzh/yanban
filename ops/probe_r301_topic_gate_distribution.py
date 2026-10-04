r"""轮 301 只读预测：把 `literature_partner` 的主题提取换成**产品那把尺**（`capture_topic`）之前，
先在真实 user 行上量它会不会把真需求一起掐掉。零模型调用（`llm_topic` 那条兜底通道一台都不碰）。

为什么先量（跑前写死）：换尺的风险不是"漏判垃圾"，是**把真请求也拦下来**——那会把外部调用方
好不容易发来的研究请求读成"没主题"。所以先拿线上真实语料数三件事：
  M1 新尺 `capture_topic(text)` 的命中率（非空比例）；
  M2 老尺（`literature_partner._extract_topic`，剥词正则）与非空分歧：
     分歧分两向——「老尺有、新尺空」＝会被**新拦下**的；「老尺空、新尺有」＝会被**新放行**的；
     🔴 两个方向各打印逐条原文（个位数逐条、十位数以上只报计数），换尺必须看得见被牺牲的那一侧。
  M3 两侧都非空时**抽出词是否相同**的比例（不同＝主题词换了，检索式会跟着变，这条要申报不是判红）。
只读形状：`file:...?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场拒写；查询全部打在 `Connection.backup` 的副本上；
跑前跑后原件 sha/mtime/size 逐字自证。
退出码：0=量到了且「会被新拦下」的占比 < 地板（跑前定 0.30，超过就说明这把尺掐得太狠，**不换**）；
  1=「会被新拦下」占比 ≥ 0.30 ⇒ 这条换尺判红，先修尺再上线；
  2=取不到语料/老尺模块进不来（测不了不是产品坏）；3=样本 < 60 行（分母不足，不写率）。
"""
from __future__ import annotations

import hashlib
import sqlite3
import sys

DB = "/app/data/yanban.db"
COPY = "/tmp/r301_topic_copy.db"
FLOOR_BLOCK = 0.30
MIN_N = 60


def out(s):
    print(s, flush=True)


def sha12(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main() -> int:
    import os
    try:
        src = os.stat(DB)
    except Exception as e:
        out("🔴 线上库读不到：%s ⇒ TOPIC_GATE_RC=2" % str(e)[:120])
        return 2
    before = (sha12(DB), src.st_mtime_ns, src.st_size)
    out("S0｜跑前 %s sha=%s mtime_ns=%d size=%d" % (DB, before[0], before[1], before[2]))

    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    s.execute("PRAGMA query_only=ON")
    try:
        s.execute("CREATE TABLE IF NOT EXISTS r301_write_probe (x)")
        out("🔴 这条连接居然接受了写 ⇒ TOPIC_GATE_RC=2（只读不成立，停止取数）")
        return 2
    except sqlite3.OperationalError as e:
        out("S1｜RO_SELFTEST=OK（当场拒写：%s）" % str(e)[:60])
    d = sqlite3.connect(COPY)
    s.backup(d)
    d.close()
    s.close()

    r = sqlite3.connect("file:%s?mode=ro" % COPY, uri=True)
    cols = [c[1] for c in r.execute("PRAGMA table_info(messages)")]
    if "role" not in cols or "content" not in cols:
        out("🔴 messages 列名=%s 里没有 role/content ⇒ TOPIC_GATE_RC=2" % cols)
        return 2
    rows = [t[0] for t in r.execute(
        "SELECT content FROM messages WHERE role='user' AND length(content) BETWEEN 2 AND 400").fetchall()]
    r.close()
    out("S2｜真实 user 行取到 %d 条（切片 2–400 字）" % len(rows))
    if len(rows) < MIN_N:
        out("判读：分母 %d < %d ⇒ 不写率，TOPIC_GATE_RC=3" % (len(rows), MIN_N))
        return 3

    sys.path.insert(0, "/app")
    try:
        from companion.intent.extractor import capture_topic
    except Exception as e:
        out("🔴 产品尺进不来 capture_topic：%r ⇒ TOPIC_GATE_RC=2" % (e,))
        return 2
    try:
        from literature_partner import _extract_topic as old_topic
        have_old = True
    except Exception as e:
        out("S3｜老尺进不来（%s）⇒ 只报新尺命中，分歧两向记未测" % type(e).__name__)
        have_old = False

    new_hit = [(t, capture_topic(t)) for t in rows]
    n_new = sum(1 for _, x in new_hit if x)
    out("M1｜新尺 capture_topic 非空 = %d/%d（%.3f）" % (n_new, len(rows), n_new / len(rows)))
    if not have_old:
        out("判读：只有新尺一侧有数 ⇒ 换尺代价未测，TOPIC_GATE_RC=3")
        return 3

    blocked, gained, differ = [], [], 0
    n_old = 0
    for t, nv in new_hit:
        ov = old_topic(t)
        if ov:
            n_old += 1
        if ov and not nv:
            blocked.append((t, ov))
        if nv and not ov:
            gained.append((t, nv))
        if ov and nv and ov.strip() != nv.strip():
            differ += 1
    p_block = len(blocked) / len(rows)
    out("M2｜老尺非空 = %d/%d（%.3f）｜会被**新拦下** = %d（占比 %.3f，地板 %.2f）｜会被**新放行** = %d"
        % (n_old, len(rows), n_old / len(rows), len(blocked), p_block, FLOOR_BLOCK, len(gained)))
    out("M3｜两侧都非空但抽出词不同 = %d 条（换了主题词＝检索式跟着变，这条只申报）" % differ)
    out("逐条｜被新拦下的（≤15 条打原文，老尺抽出的词在前）：")
    for t, ov in blocked[:15]:
        out("   - 老尺词=%r｜原文=%s" % (ov[:24], t[:78].replace("\n", " ")))
    out("逐条｜被新放行的（≤15 条打原文）：")
    for t, nv in gained[:15]:
        out("   - 新尺词=%r｜原文=%s" % (nv[:24], t[:78].replace("\n", " ")))

    after = os.stat(DB)
    post = (sha12(DB), after.st_mtime_ns, after.st_size)
    out("S4｜跑后原件=%s ⇒ 与跑前逐字相等=%s" % (str(post), post == before))
    if p_block >= FLOOR_BLOCK:
        out("判读：🔴 换尺会把 %.1f%% 的真实 user 行从「去检索」改成「请补充主题」——掐得太狠，"
            "先修尺再上线 ⇒ TOPIC_GATE_RC=1" % (p_block * 100))
        return 1
    out("判读：被新拦下的占比 %.3f < %.2f ⇒ 换尺可上线（代价已逐条留名）；"
        "🔴 这是**分母实测**，不是效果——真调用臂本轮没重跑 ⇒ TOPIC_GATE_RC=0" % (p_block, FLOOR_BLOCK))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

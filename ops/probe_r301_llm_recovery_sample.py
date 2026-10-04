r"""轮 301 只读预测 v3：产品的 LLM 兜底通道 `llm_topic` 能不能救回被规则通道漏掉的**真请求**。
零检索外呼（不打 Crossref/arXiv），但**会花模型配额**：每行一次 max_tokens=120 的小请求，n 跑前定死。
跑前写死的形状：H = capture_topic(raw) or llm_topic(raw) or (A(raw) 若 _topic_ok(A(raw)) 否则 "")
候选集＝v2 判出的「误伤行」（原文含真请求词、但规则两通道都给不出合法主题），从现读语料里抽 n=40 条。
读数：救回率、抽不出而真空的行、逐条样本（≤12）。
退出码：0=候选集非空且**全部**救回（H 的误伤＝0，可上线）｜1=有救不回来的（⇒ 上线 H 会留下已知误伤，
        必须先扩规则通道或改用问主题的话术，别把误伤洗成"没测"）｜2=尺/模型不可用｜3=n<20。
"""
from __future__ import annotations
import hashlib, sqlite3, sys, os

DB, COPY = "/app/data/yanban.db", "/tmp/r301_v3_copy.db"
LIT = ("论文", "文献", "检索", "查找", "搜索", "综述", "参考文献", "paper", "reference", "引用", "选题", "课题", "研究方向")
N = 40
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main() -> int:
    st = os.stat(DB)
    b0 = (sha(DB), st.st_mtime_ns, st.st_size)
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    s.execute("PRAGMA query_only=ON")
    try:
        s.execute("CREATE TABLE IF NOT EXISTS r301_v3probe (x)")
        print("🔴 只读不成立 ⇒ LLM_RC=2")
        return 2
    except sqlite3.OperationalError:
        pass
    d = sqlite3.connect(COPY)
    s.backup(d)
    d.close()
    s.close()
    r = sqlite3.connect("file:%s?mode=ro" % COPY, uri=True)
    rows = [t[0] for t in r.execute("SELECT content FROM messages WHERE role='user' AND length(content) BETWEEN 2 AND 400")]
    r.close()
    sys.path.insert(0, "/app")
    from companion.intent.extractor import capture_topic, _topic_ok, llm_topic
    import literature_partner as lp
    cand = []
    for t in rows:
        a = lp._extract_topic(t)
        if capture_topic(t) or (a and _topic_ok(a)):
            continue
        if any(w in t.lower() for w in LIT):
            cand.append(t)
    seen, uniq = set(), []
    for t in cand:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    sample = uniq[:N]
    print("S0｜候选（含真请求词且规则通道抽不出合法主题）去重后 %d 条｜本轮抽样 n=%d（跑前定死）" % (len(uniq), len(sample)))
    if len(sample) < 20:
        print("判读：样本不足 ⇒ LLM_RC=3")
        return 3
    rec, miss = [], []
    for t in sample:
        v = llm_topic(t)
        (rec if v else miss).append((t, v))
        print("   - 救回=%r｜原文=%s" % (v[:22], t[:70].replace("\n", " ")))
    print("S1｜救回 %d/%d（%.3f）｜仍空 %d 条" % (len(rec), len(sample), len(rec) / len(sample), len(miss)))
    st2 = os.stat(DB)
    print("S2｜原件跑后与跑前逐字相等=%s" % ((sha(DB), st2.st_mtime_ns, st2.st_size) == b0))
    if len(miss) == 0:
        print("判读：候选集全救回 ⇒ 形状 H 上线后误伤为 0（在 n=%d 上）⇒ LLM_RC=0" % len(sample))
        return 0
    print("判读：🔴 有 %d 条 LLM 通道也救不回 ⇒ 上线 H 会留下**已知**误伤，得先扩规则通道或改问主题话术；"
          "不许把这批读成'没测'⇒ LLM_RC=1" % len(miss))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

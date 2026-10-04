r"""轮 301 v4：对「含真请求词、但规则两通道给不出合法主题」的**全体去重候选**做普查（不抽样、不写比率）。
为什么另立一台而不是改 v3：v3 跑前把 n 定死成 40、判线是「样本 < 20 ⇒ RC=3 不写率」；
去重后候选只有 12 条，那是**总体**而不是样本不足——总体普查的结论形状是「逐条都救回／这 K 条没救回」，
不需要分母。改 v3 的判线就是换测试，所以留 v3 原样（`输出/_logs/r301_a6_llm_recovery.log`，LLM_RC=3），
另开这一台。会花模型配额（每条一次 max_tokens=120 的小请求，零检索外呼）。
判线（跑前写死）：
  0 = 全体候选都被 `llm_topic` 救回 ⇒ 上线形状 H 后「已知误伤」＝ 0 条（逐条点名）
  1 = 有救不回来的 ⇒ 逐条留在读数里，上线 H 就是**已知**误伤，必须先扩规则通道或改问主题话术
  2 = 只读不成立 / 尺或模型进不来 / 候选集为空（没东西可普查＝测不了，不许读成"没有误伤"）
"""
from __future__ import annotations
import hashlib, sqlite3, sys, os

DB, COPY = "/app/data/yanban.db", "/tmp/r301_v4_copy.db"
LIT = ("论文", "文献", "检索", "查找", "搜索", "综述", "参考文献", "paper", "reference", "引用", "选题", "课题", "研究方向")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main() -> int:
    st = os.stat(DB)
    b0 = (sha(DB), st.st_mtime_ns, st.st_size)
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    s.execute("PRAGMA query_only=ON")
    try:
        s.execute("CREATE TABLE IF NOT EXISTS r301_v4probe (x)")
        print("🔴 只读不成立 ⇒ CENSUS_RC=2")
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
    cand, seen = [], set()
    for t in rows:
        a = lp._extract_topic(t)
        if capture_topic(t) or (a and _topic_ok(a)):
            continue
        if any(w in t.lower() for w in LIT) and t not in seen:
            seen.add(t)
            cand.append(t)
    print("S0｜语料 %d 行｜去重候选（总体）= %d 条 ⇒ 这是普查不是抽样" % (len(rows), len(cand)))
    if not cand:
        print("判读：候选集为空 ⇒ 没东西可普查，记未测（不许读成'没有误伤'）⇒ CENSUS_RC=2")
        return 2
    miss = []
    for t in cand:
        v = llm_topic(t)
        print("   - %s 救回=%r｜原文=%s" % ("OK" if v else "🔴空", v[:24], t[:72].replace("\n", " ")))
        if not v:
            miss.append(t)
    st2 = os.stat(DB)
    print("S1｜原件跑后与跑前逐字相等=%s" % ((sha(DB), st2.st_mtime_ns, st2.st_size) == b0))
    print("S2｜普查读数：总体 %d 条｜救回 %d｜救不回 %d" % (len(cand), len(cand) - len(miss), len(miss)))
    if miss:
        print("判读：🔴 上线 H 会留下这 %d 条**已知**误伤（逐条在上方），必须先扩规则通道或改问主题话术"
              " ⇒ CENSUS_RC=1" % len(miss))
        return 1
    print("判读：全体候选都被救回 ⇒ 上线形状 H 之后「已知误伤」为 0 条（普查，不是比率）⇒ CENSUS_RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

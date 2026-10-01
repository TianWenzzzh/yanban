# -*- coding: utf-8 -*-
"""轮 218 线上读数 v2：把「交付轮」（不是澄清轮）的删除链记账读出来，抓 strip_fabricated_search_stats 开火。

为什么这次能读到交付轮：`still_clarifying = compose_interview_reply(intent) is not None
and not wants_results(user_text)`（`companion/conversation/dialogue_manager.py:191`），
而 `WANTS_RESULTS` 认「别问了」「直接给」（`companion/conversation/interview_agent.py:15`）——
所以一句话里同时给足主题并说「直接给结果，别问了」，配上请求体 no_search=true，
一轮就走到 papers=[] 的交付轮，正是未决 19 那张图的场景。判据用产品函数判，不自己写第二把尺。

预登记（跑完不改口）：
  V0 前置门：`wants_results(TURN)` 必须 True（用产品函数判）；False ⇒ RC=2，一条模型调用都不发。
  L1 每个有效样本 `state != CLARIFY`（主角：读到的是交付轮）。
  L2 `intent.extra["clean_deletions"]` 键在场。
  L3 主角：至少一轮该字典含 `strip_fabricated_search_stats` 且删的字数 > 0
     ⇒ 第一次当场抓到「模型写了统计块、闸门把它删掉」，关掉未决 19 的后半截。
  L4 交付轮仍要把「本轮无文献依据」这条诚实提示带出来——它落在**独立字段** `search_note`
     （`companion/conversation/dialogue_manager.py:444`，值是 `NO_SEARCH_NOTE`），不在正文里。
     🔴 本仪器第一版把 L4 写成「正文里要有这句话」，3/3 判红、报了个 RC=3 的假产品结论；
     重读代码后确认那是判据拿错了键（正文本来就不含它），不是交付面坏了。改判字段，并逐样本落原始 JSON。
退出码：0=L1∧L2∧L4 全 ✓ 且 L3 ≥1；2=合格样本但没抓到统计块开火（未决照旧）；
        3=键不在／state 还在 CLARIFY／L4 缺（属产品或部署结论）；4=有效样本 < n（读数作废）。
n=3，逐样本 try/except。零检索 ⇒ 不占检索配额（§0.5 的供给探针不适用，这里写明）。
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "code", "yanban"))
API = "http://47.114.38.125:8041/companion"
N = 3
TURN = ("我在做图神经网络的异常检测，手上没有任何数据集，想找公开的基准数据集做基线。"
        "直接给结果，别问了：用一句话说最常用的那个是什么，不要展开。")
HEAD = "【本轮检索统计"
LOG = os.path.join(ROOT, "输出", "_logs", "r218_delivery_round_live.log")
RAW = os.path.join(ROOT, "输出", "_scratch", "r218_sample_%d.json")

log = open(LOG, "w", encoding="utf-8", newline="\n")


def sh(s):
    line = str(s)
    print(line, flush=True)
    log.write(line + "\n")
    log.flush()


def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    from companion.conversation import interview_agent, dialogue_manager
    sh("=== 轮 218 线上读交付轮的 clean_deletions（零检索，n=%d） ===" % N)
    sh("L4 取的产品字段=search_note，期望值=%r（`dialogue_manager.NO_SEARCH_NOTE`）"
       % dialogue_manager.NO_SEARCH_NOTE)
    v0 = interview_agent.wants_results(TURN)
    sh("V0 wants_results(TURN)=%s（产品函数判，`interview_agent.py:15` 的 WANTS_RESULTS）" % v0)
    if not v0:
        sh("判读：前置门没过——这句话压根不会走到交付轮，发了也只读到澄清轮 ⇒ RC=2，未发模型调用")
        return 2
    ok = fired = bad = 0
    for i in range(1, N + 1):
        try:
            r = post("/chat", {"user_text": TURN, "no_search": True})
        except Exception as e:
            sh("〔样本 %d〕🔴 请求失败：%r ⇒ 不充当读数" % (i, e))
            continue
        open(RAW % i, "w", encoding="utf-8", newline="\n").write(
            json.dumps(r, ensure_ascii=False, indent=1))
        it = r.get("intent") or {}
        extra = it.get("extra") or {}
        cd = extra.get("clean_deletions")
        reply = r.get("reply") or ""
        state = r.get("state")
        note = r.get("search_note")
        l1 = state != "CLARIFY"
        l2 = isinstance(cd, dict)
        l3 = bool(isinstance(cd, dict) and cd.get("strip_fabricated_search_stats", 0) > 0)
        l4 = note == dialogue_manager.NO_SEARCH_NOTE
        ok += 1
        fired += 1 if l3 else 0
        if not (l1 and l2 and l4):
            bad += 1
        sh("〔样本 %d〕state=%s｜papers=%d 篇｜正文=%d 字｜块头 %d 次｜search_note=%r"
          % (i, state, len(r.get("papers") or []), len(reply), reply.count(HEAD), note))
        sh("           clean_deletions=%s" % json.dumps(cd, ensure_ascii=False))
        sh("           正文前 160：%s" % reply[:160].replace("\n", " "))
        sh("           响应顶层键=%s" % ",".join(sorted(r.keys())))
        sh("   L1 交付轮 %s｜L2 键 %s｜L3 统计块被删 %s｜L4 诚实提示字段 %s"
           % ("✓" if l1 else "🔴", "✓" if l2 else "🔴", "✓" if l3 else "—", "✓" if l4 else "🔴"))
    if ok < N:
        sh("判读：有效样本 %d < n=%d ⇒ 读数作废 RC=4" % (ok, N))
        return 4
    if bad:
        sh("判读：%d 个样本没满足 L1/L2/L4（澄清轮没走开、键不在、或交付轮丢了诚实提示）⇒ 产品/部署层结论 RC=3" % bad)
        return 3
    if fired:
        sh("判读：L1∧L2∧L4 全 ✓ 且 %d/%d 轮抓到 strip_fabricated_search_stats 删了字 ⇒ "
           "第一次当场区分「模型没写」与「写了被删」，未决 19 后半截可关。RC=0" % (fired, N))
        return 0
    sh("判读：交付轮读到了、键也在、诚实提示也在，但这 %d 轮没有一轮删过统计块 ⇒ "
       "「模型写了又被删」这一格仍未抓到（开火是概率事件，轮 207 量到四次只中一次），未决 19 后半截照旧。RC=2" % N)
    return 2


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        log.close()
    print("LIVE_RC=%d" % rc)
    sys.exit(rc)

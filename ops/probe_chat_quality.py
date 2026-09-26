"""G4/G5 对话质量门探针：连续多轮语义不同的输入，量化「回复唯一性 / 承接上文 / 一次一问 /
降级率 / 论文不编造 / 流式首字时延」。

用法：
  PYTHONUTF8=1 python probe_chat_quality.py [base_url] [stream]
  默认 base_url=线上，默认打非流式 /companion/chat；给第二个参数 stream 则打 /companion/chat/stream。

改造前基线（2026-09-20 实测线上）：UNIQUE_REPLIES=2/5，MAX_PAIRWISE_SIM=1.000，模板腔命中 5/5。
"""
import difflib
import json
import re
import sys
import time
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://47.114.38.125:8041"
STREAM = len(sys.argv) > 2 and sys.argv[2] == "stream"
PATH = "/companion/chat/stream" if STREAM else "/companion/chat"
INPUTS = ["我想研究钓鱼网站检测，但是第一次做科研",
          "我们实验室在做多智能体协作，帮我理一下能发什么方向",
          "我手头有一批 CSV 实验数据，不知道该从哪里分析起",
          "大模型幻觉这个题目还能怎么做，感觉都被做烂了",
          "老板让我三个月内出一篇 SCI，我完全没思路"]
TEMPLATE_TELLS = ("先跟你对齐两件事", "信息够了，我先按")
DEGRADE_PREFIX = "[降级]"


def cn_bigrams(text):
    return {g for run in re.findall(r"[一-鿿]+", text or "")
            for g in (run[i:i + 2] for i in range(len(run) - 1))}


def norm_title(t):
    return re.sub(r"[\s《》\"'“”‘’.,;:!?()（）\[\]-]", "", (t or "").lower())


def request(payload):
    req = urllib.request.Request(BASE + PATH,
                                 data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read().decode("utf-8"), round(time.time() - t0, 3), t0


def ask(text, pid=None):
    """流式必须边读边计时：早先版本先 r.read() 读完再解析，把 TTFB 错测成了整段响应时间。"""
    payload = {"user_text": text}
    if pid:
        payload["project_id"] = pid
    t0 = time.time()
    if STREAM:
        req = urllib.request.Request(BASE + PATH,
                                     data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        reply, tail, evt, ttfb = "", {}, "", None
        with urllib.request.urlopen(req, timeout=180) as r:
            for raw_line in r:                       # 逐行到达，才能量到真正的首字时间
                line = raw_line.decode("utf-8", "replace").strip()
                if line.startswith("event:"):
                    evt = line[6:].strip()
                elif line.startswith("data:"):
                    data = json.loads(line[5:].strip())
                    if evt == "delta":
                        if ttfb is None:
                            ttfb = round(time.time() - t0, 3)
                        reply += data.get("text", "")
                    else:
                        tail.update(data)
        tail["reply"] = reply
        tail["_ttfb"] = ttfb if ttfb is not None else round(time.time() - t0, 3)
        tail["_total"] = round(time.time() - t0, 3)
        return tail
    raw, total, t0 = request(payload)
    o = json.loads(raw)
    o["_ttfb"] = total
    return o


def _ask_legacy(text, pid=None):
    payload = {"user_text": text}
    if pid:
        payload["project_id"] = pid
    raw, total, t0 = request(payload)
    reply, tail, evt, ttfb = "", {}, "", None
    for line in raw.splitlines():
        if line.startswith("event:"):
            evt = line[6:].strip()
        elif line.startswith("data:"):
            data = json.loads(line[5:].strip())
            if evt == "delta":
                if ttfb is None:
                    ttfb = round(time.time() - t0, 3)
                reply += data.get("text", "")
            else:
                tail.update(data)
    tail["reply"] = reply
    tail["_ttfb"] = ttfb if ttfb is not None else total
    tail["_total"] = total
    return tail


rows, pid, prev_user = [], None, ""
for s in INPUTS:
    o = ask(s, pid)
    pid = o.get("project_id") or pid
    reply = o.get("reply", "")
    degraded = reply.startswith(DEGRADE_PREFIX)
    rows.append({
        "q": s, "reply": reply, "state": o.get("state"), "ttfb": o.get("_ttfb"),
        "conf": (o.get("intent") or {}).get("confidence"),
        "questions": reply.count("？") + reply.count("?"),
        "carries": bool(cn_bigrams(prev_user) & cn_bigrams(reply)) if prev_user else None,
        "degraded": degraded,
        # [降级] 时出现模板是设计内的保底，不计入"模板腔"
        "template": (not degraded) and any(t in reply for t in TEMPLATE_TELLS),
        "inline_no": len(re.findall(r"(?<!\d)[1-3]\s*[\.、）)]\s*[^\s\d]", reply)),
        "error": o.get("error") or o.get("detail") or o.get("llm_error") or "",
    })
    prev_user = s
    print("[%s|首字%.2fs|conf=%s|问号%d|承接=%s|降级=%s] %s\n   %s%s\n" % (
        rows[-1]["state"], rows[-1]["ttfb"], rows[-1]["conf"], rows[-1]["questions"],
        rows[-1]["carries"], rows[-1]["degraded"], s, reply,
        ("  !! 错误:" + rows[-1]["error"]) if rows[-1]["error"] else ""))

replies = [r["reply"] for r in rows]
sims = [difflib.SequenceMatcher(None, a, b).ratio()
        for i, a in enumerate(replies) for b in replies[i + 1:]]
carries = [r["carries"] for r in rows if r["carries"] is not None]

# 防幻觉核对：回复里提到的《论文》必须真在该项目的检索结果里（论文元数据只能来自 Provider）
titles = set()
if pid:
    try:
        with urllib.request.urlopen(BASE + f"/companion/project/{pid}", timeout=60) as r:
            snap = json.loads(r.read().decode("utf-8"))
        titles = {norm_title(p.get("title")) for p in snap.get("papers", []) if p.get("title")}
    except Exception as exc:  # noqa: BLE001 — 取不到快照就把核对标为不可判
        titles = set()
        print("!! 无法读取项目快照做防幻觉核对：%s" % exc)
mentioned = {norm_title(m) for reply in replies for m in re.findall(r"《([^》]{6,200})》", reply)}
invented = [m for m in mentioned
            if m and not any(m in t or t in m for t in titles)] if titles or not mentioned else None

print("=== G4/G5 质量门指标（%s）===" % ("stream" if STREAM else "non-stream"))
print("UNIQUE_REPLIES     = %d/5     (目标 5/5)" % len(set(replies)))
print("MAX_PAIRWISE_SIM   = %.3f      (基线 1.000，目标 ≤0.55)" % max(sims))
print("TEMPLATE_TELLS_HIT = %d/5       (目标 0)" % sum(r["template"] for r in rows))
print("QUESTIONS_PER_TURN = %s  (目标每轮 ≤1)" % [r["questions"] for r in rows])
print("CARRYOVER_RATE     = %d/%d       (目标全过)" % (sum(carries), len(carries)))
print("DEGRADED_RATE      = %d/5       (目标 ≤20%%)" % sum(r["degraded"] for r in rows))
print("INLINE_PAPERS_TURN = %s  (检索轮应内联编号论文)" % [r["inline_no"] for r in rows])
print("TTFB_SECONDS       = %s" % [r["ttfb"] for r in rows])
print("ERRORS             = %s" % [r["error"] for r in rows if r["error"]])
print("HALLUCINATED_PAPERS= %s  (目标 [] —— 论文标题必须来自真实检索)" % ("不可判(无快照)" if invented is None else invented))
empty = sum(1 for r in replies if not r.strip())
print("EMPTY_REPLIES      = %d/5       (目标 0)" % empty)

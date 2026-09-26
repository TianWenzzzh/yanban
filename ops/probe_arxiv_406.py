"""arXiv 一直报 HTTP 406，逐个变量试出到底是哪一步被拒。

已知：provider 注释里写着"默认 python-httpx User-Agent 会被 arXiv 以 406 拒绝（实测）"，
但线上读数仍然全是 406 —— 说明要么 UA 没真的带上，要么 406 另有原因（协议、Accept 头、查询式写法、
或 arXiv 侧对这台出口 IP 的软封）。这条探针把每种组合各打一次，一次跑完就能定因，
不要再靠猜改代码。

容器内跑：python /tmp/probe_arxiv_406.py
"""
from __future__ import annotations

import httpx

Q = {"search_query": "all:multimodal AND all:phishing", "start": 0, "max_results": 3}
VARIANTS = [
    ("https + 自定义 UA", "https://export.arxiv.org/api/query", {"User-Agent": "yanban-research/2.0"}),
    ("https + 无 UA", "https://export.arxiv.org/api/query", {}),
    ("https + UA + Accept atom", "https://export.arxiv.org/api/query",
     {"User-Agent": "yanban-research/2.0", "Accept": "application/atom+xml"}),
    ("http + UA", "http://export.arxiv.org/api/query", {"User-Agent": "yanban-research/2.0"}),
    ("https + 邮箱型 UA", "https://export.arxiv.org/api/query",
     {"User-Agent": "yanban-bot/2.0 (mailto:ops@example.org)"}),
]

ok = 0
for label, url, headers in VARIANTS:
    try:
        r = httpx.get(url, params=Q, headers=headers, timeout=30.0, follow_redirects=True)
        body = (r.text or "").replace("\n", " ")[:110]
        n_feed = body.count("<feed") + body.count("<entry")
        print(f"{label:26s} -> HTTP {r.status_code}  len={len(r.text)}  命中片段={n_feed}")
        print(f"{'':26s}    body: {body}")
        if r.status_code == 200 and "<entry" in r.text:
            ok += 1
    except Exception as exc:  # noqa: BLE001 — 每种组合都要跑完，单个失败不许中断
        print(f"{label:26s} -> 异常 {type(exc).__name__}: {str(exc)[:120]}")
print(f"\n可用组合 {ok}/{len(VARIANTS)}")
if ok == 0:
    print("全部失败：406 不是 UA 能解释的，方向改为出口 IP 被软封或 API 迁移——先看 body 里的提示语。")
elif ok < len(VARIANTS):
    print("部分可用：把 provider 的 BASE/headers 对齐到可用那一组即可（这能少 1/4 的检索面）。")
raise SystemExit(0 if ok else 1)

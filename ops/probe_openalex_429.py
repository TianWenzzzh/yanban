"""OpenAlex 429 到底是「我们自己打太快」还是「出口 IP 被人共用满了」——决定修法是退避还是换路。

`g66c` 读数：唯一带摘要的 Provider（OpenAlex）HTTP 429，S2 也 429，arXiv 406，
Crossref 活着但 24 条里 0 条带摘要。**综述层于是完全没有原文可对**。
429 是可恢复的（退避/限速），429-永久（同 IP 被别人打满）就只能换供给源，
两者修法完全不同，所以先把 Retry-After 与「等 45s 再打一次」的结果拿到。

用法：python /tmp/probe_openalex_429.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

URL = "https://api.openalex.org/works"
KEY_HDRS = ("retry-after", "x-ratelimit-limit", "x-ratelimit-remaining",
            "x-rateLimit-per-interval", "server", "via", "x-openalex-cache")


def one(tag: str) -> dict | None:
    q = urllib.parse.urlencode({"search": "graph anomaly detection survey",
                                "per-page": "8", "mailto": "team@yanban.local",
                                "select": "id,title,abstract_inverted_index"})
    req = urllib.request.Request(f"{URL}?{q}", headers={"User-Agent": "yanban/2.0 (mailto:team@yanban.local)"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
            hdrs = {k: v for k, v in r.headers.items() if k.lower() in KEY_HDRS}
            res = data.get("results", [])
            with_abs = sum(1 for x in res if x.get("abstract_inverted_index"))
            print(f"{tag}: HTTP {r.status}｜{time.time() - t0:.1f}s｜结果 {len(res)} 条"
                  f"｜带摘要 {with_abs} 条｜头 {hdrs}", flush=True)
            return data
    except urllib.error.HTTPError as exc:
        hdrs = {k: v for k, v in exc.headers.items() if k.lower() in KEY_HDRS}
        print(f"{tag}: HTTP {exc.code}｜{time.time() - t0:.1f}s｜头 {hdrs}"
              f"｜体 {exc.read().decode('utf-8', 'ignore')[:160]}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"{tag}: {type(exc).__name__} {str(exc)[:160]}", flush=True)
    return None


print("容器出口 IP：", end="")
try:
    with urllib.request.urlopen("https://api.ipify.org", timeout=20) as r:
        print(r.read().decode())
except Exception as exc:  # noqa: BLE001
    print(f"（读不到：{type(exc).__name__}）")

first = one("第 1 次（单发）")
time.sleep(45)
second = one("等 45s 后")
print("\n判读：单发就 429 且 Retry-After 很大 → 出口 IP 被共用打满，得换供给源（Crossref 补摘要 / "
      "自建行缓存）；等一轮就通 → 是我们自己的并发太高，加限速与退避即可。")

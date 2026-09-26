"""不靠 OpenAlex 还能不能拿到摘要：Crossref 的摘要过滤与逐 DOI 取摘要两条路各测一次。

背景（轮 102）：`g66c` 实测 Crossref 24 条里 0 条带摘要，而唯一给摘要的 OpenAlex 被
共享出口 IP 的每日免费额度打满（`g66d`：Retry-After ≈ 3.4 万秒，9.6 小时）。
综述层现在是「只有标题、没有原文」的状态，任何"每节必须挂引用"的闸门都只会补出对不上
原文的角标。所以先查明供给还有没有别的路：
① `filter=has-abstract:true` 能不能用（能 → 检索层直接只要带摘要的条目）；
② 已入库的 DOI 逐条 `/works/{doi}` 二次取摘要，命中率多少（能 → 补数据不用改检索）。

用法：python /tmp/probe_crossref_abstract_supply.py
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

UA = {"User-Agent": "yanban/2.0 (mailto:team@yanban.local)"}


def get(url: str) -> tuple[int, dict | str]:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "ignore")[:220]
    except Exception as exc:  # noqa: BLE001
        return -1, f"{type(exc).__name__} {str(exc)[:180]}"


def strip_tags(s: str) -> str:
    import re
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


print("=== ① filter=has-abstract:true 是否被接受 ===")
for f in ("has-abstract:true", "full-text:available:true"):
    q = urllib.parse.urlencode({"query.bibliographic": "graph anomaly detection survey",
                                "rows": "5", "filter": f,
                                "select": "DOI,title,abstract"})
    code, body = get(f"https://api.crossref.org/works?{q}")
    if isinstance(body, dict):
        items = body.get("message", {}).get("items", [])
        n_abs = sum(1 for it in items if strip_tags(it.get("abstract", "")))
        print(f"  {f:26s} HTTP {code}｜{len(items)} 条｜带摘要 {n_abs} 条")
    else:
        print(f"  {f:26s} HTTP {code}｜{body}")

print("\n=== ② 拿 6 个真实 DOI 逐条二次取摘要 ===")
q2 = urllib.parse.urlencode({"query.bibliographic": "multi-agent reinforcement learning survey",
                             "rows": "6", "select": "DOI,title"})
code, body = get(f"https://api.crossref.org/works?{q2}")
if not isinstance(body, dict):
    print(f"  基准查询就失败 HTTP {code}｜{body}")
    raise SystemExit(1)
hits = 0
for it in body["message"]["items"]:
    doi = it["DOI"]
    c3, d3 = get(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}")
    ab = strip_tags((d3.get("message", {}) or {}).get("abstract", "")) if isinstance(d3, dict) else ""
    hits += 1 if ab else 0
    print(f"  {doi[:34]:36s} HTTP {c3}｜摘要 {len(ab)} 字"
          f"{'｜' + ab[:46] if ab else ''}")
print(f"\n=== 汇总 ===\n逐 DOI 二次取摘要命中 {hits}/6")
print("判读：①能用就把「有摘要」变成检索层的硬过滤；②命中率高就在入库后补一轮摘要。"
      "两条都不通就只能换供给源（自建 OpenAlex 镜像 / 出版方 OA / PDF 解析），"
      "那 P2 的「补引用」必须等供给，不许先上闸门。")

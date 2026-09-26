"""梧桐平台状态探针（只读）。

用途：核实「研伴」系列智能体在梧桐平台上的注册/审核/可发现状态。
输出：平台可达性、发现接口返回的全部 AIC 清单、命中关键词情况，落盘为 JSON 证据。
"""

from __future__ import annotations

import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://wt.ioa.pub"
DISCOVER = f"{BASE}/discovery/acps-adp-v2/discover"
OUT_DIR = Path(__file__).resolve().parent.parent / "证据"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CTX = ssl.create_default_context()

PROBES = [
    {"type": "explicit", "query": "研伴 科研协作 文献检索", "limit": 20},
    {"type": "explicit", "query": "文献检索 学术综述 arXiv", "limit": 20},
    {"type": "explicit", "query": "科研 数据分析 论文写作 审稿", "limit": 20},
    {"type": "explicit", "query": "a", "limit": 50},
]

KEYWORDS = ["研伴", "yanban", "文献", "科研", "MCP", "网关", "万桥", "协作"]


def post(url: str, payload: dict, timeout: int = 40) -> tuple[int, dict | str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:500]
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}"


def reachable() -> None:
    print("══ 1/2 平台可达性 ══")
    for path in ["/", "/docs.html", "/registry/", "/discovery"]:
        t0 = time.time()
        code, _ = post(f"{BASE}/discovery/acps-adp-v2/discover", {"type": "explicit", "query": "x", "limit": 1}) if path == "/discovery" else (None, None)
        if path != "/discovery":
            try:
                req = urllib.request.Request(BASE + path, method="GET")
                with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
                    code = r.status
            except Exception as e:  # noqa: BLE001
                code = f"{type(e).__name__}"
        print(f"  {path:16} -> {code}  ({time.time() - t0:.1f}s)")
    print()


def probe() -> dict:
    print("══ 2/2 Discovery 查询 ══")
    agents: dict[str, dict] = {}
    raw_log = []
    for p in PROBES:
        code, body = post(DISCOVER, p)
        names = []
        if isinstance(body, dict):
            acs_map = (body.get("result") or {}).get("acsMap") or {}
            for aic, acs in acs_map.items():
                agents[aic] = acs
                names.append(f"{acs.get('name', '?')} [{aic}]")
        raw_log.append({"probe": p, "status": code, "names": names})
        print(f"  [{code}] query={p['query'][:24]!r} 命中 {len(names)} 个")
        for n in names[:12]:
            print(f"        - {n}")
        print()

    print(f"══ 平台在册智能体去重合计：{len(agents)} 个 ══")
    hits = []
    for aic, acs in agents.items():
        blob = json.dumps(acs, ensure_ascii=False)
        matched = [k for k in KEYWORDS if k in blob]
        if matched:
            hits.append({"aic": aic, "name": acs.get("name"), "matched": matched})
    print("关键词命中：")
    for h in hits:
        print(f"  {h['name']}  [{h['aic']}]  命中={h['matched']}")
    if not hits:
        print("  （无）—— 未发现「研伴/yanban/文献检索」相关智能体")

    evidence = {
        "probed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": BASE,
        "probes": raw_log,
        "total_unique_agents": len(agents),
        "agents": [
            {"aic": a, "name": v.get("name"), "active": v.get("active"),
             "endPoints": [ep.get("url") for ep in (v.get("endPoints") or [])]}
            for a, v in agents.items()
        ],
        "yanban_keyword_hits": hits,
        "verdict": "研伴未出现在发现结果中" if not hits else "研伴有命中，需人工核对",
    }
    out = OUT_DIR / f"wutong_discovery_probe_{time.strftime('%Y%m%d_%H%M')}.json"
    out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n证据已落盘：{out}")
    return evidence


if __name__ == "__main__":
    reachable()
    probe()
    sys.exit(0)

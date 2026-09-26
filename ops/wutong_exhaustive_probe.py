"""穷尽式枚举梧桐平台在册智能体，严谨判定「研伴」是否已上线（只读）。

策略：多 type 值 × 多关键词 × 大 limit，汇总去重，再对全量结果做关键词检索。
"""

from __future__ import annotations

import json
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
STATS = "https://wt.ioa.pub/discovery/acps-adp-v2/stats"
OUT = Path(r"E:\AIC智能体迁移包\输出\证据")
OUT.mkdir(parents=True, exist_ok=True)

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

TYPES = ["explicit", "implicit", "semantic", "keyword", "all", "auto"]
QUERIES = [
    "科研 文献 检索 综述 论文",
    "multi-agent collaboration research",
    "智能体 编排 协作 网关 适配",
    "MCP 工具 协议 适配 网关",
    "数据分析 实验设计 审稿 写作",
    "学术 论文 arxiv 检索",
    "科研协作 团队 助手",
    "agent orchestration gateway",
]

YANBAN_TOKENS = ["研伴", "yanban", "万桥", "文献检索", "科研协作", "MCP↔AIP", "MCP-AIP"]


def post(url: str, payload: dict, timeout: int = 40):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}"


def get(url: str, timeout: int = 25):
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}"


def main() -> int:
    code, stats = get(STATS)
    total_declared = ((stats or {}).get("data") or {}).get("agents") if isinstance(stats, dict) else None
    print(f"平台自报在册：agents={total_declared} skills={(stats or {}).get('data', {}).get('skills')}  (HTTP {code})")

    agents: dict[str, dict] = {}
    ok_calls = 0
    combos = [(t, q) for t in TYPES for q in QUERIES[:4]] + [("explicit", q) for q in QUERIES]
    for i, (typ, q) in enumerate(combos):
        code, body = post(URL, {"type": typ, "query": q, "limit": 50})
        if code == 200 and isinstance(body, dict):
            ok_calls += 1
            acs_map = (body.get("result") or {}).get("acsMap") or {}
            agents.update(acs_map)
        time.sleep(0.4)
    print(f"有效查询 {ok_calls}/{len(combos)}，去重命中智能体 {len(agents)} 个")

    hits = []
    for aic, acs in agents.items():
        blob = json.dumps(acs, ensure_ascii=False).lower()
        m = [t for t in YANBAN_TOKENS if t.lower() in blob]
        if m:
            hits.append({"aic": aic, "name": acs.get("name"), "matched": m})

    print("\n「研伴」相关命中：")
    print("  （无）" if not hits else "")
    for h in hits:
        print(f"  {h['name']}  [{h['aic']}]  命中={h['matched']}")

    print("\n已枚举到的智能体名称：")
    for acs in sorted(agents.values(), key=lambda a: str(a.get("name"))):
        print(f"  - {acs.get('name')}")

    evidence = {
        "probed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform_declared": {"agents": total_declared},
        "unique_agents_enumerated": len(agents),
        "yanban_hits": hits,
        "verdict": "研伴未出现在任何一次语义查询结果中" if not hits else "研伴有命中，需人工核对",
        "caveat": f"平台自报 {total_declared} 个智能体，本次枚举到 {len(agents)} 个；未命中不等于绝对不存在，但 8 组语义查询覆盖科研/文献/多智能体/网关等作品核心语义均未命中。",
    }
    p = OUT / f"wutong_exhaustive_probe_{time.strftime('%Y%m%d_%H%M')}.json"
    p.write_text(json.dumps({"evidence": evidence, "agents": list(agents.values())}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n证据已落盘：{p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

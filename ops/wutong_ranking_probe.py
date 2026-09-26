"""探测梧桐平台是否公开"访问频次/排行榜/统计"端点（只读）。

背景：官方附加分第 3 项为「依据梧桐平台智能体访问频次排行榜数据，访问次数最高者得满分」。
若平台有公开端点，可纳入持续监控；若无，则只能由平台后台截图取证。
"""

from __future__ import annotations

import ssl
import urllib.error
import urllib.request

BASE = "https://wt.ioa.pub"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

CANDIDATES = [
    ("GET", "/discovery/ranking"),
    ("GET", "/discovery/stats"),
    ("GET", "/discovery/acps-adp-v2/ranking"),
    ("GET", "/discovery/acps-adp-v2/stats"),
    ("GET", "/registry-server/api/v1/agent/ranking"),
    ("GET", "/registry-server/api/v1/stats"),
    ("GET", "/registry-server/api/v1/agent/stats"),
    ("GET", "/registry-server/api/v1/agents/ranking"),
    ("GET", "/ranking"),
    ("GET", "/leaderboard"),
    ("GET", "/stats"),
    ("GET", "/dingdang/"),
    ("GET", "/discovery/acps-adp-v2/discover"),
]


def probe(method: str, path: str, timeout: int = 20):
    url = BASE + path
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            body = r.read().decode("utf-8", "replace")
            ctype = r.headers.get("Content-Type", "")
            return r.status, ctype, body
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read().decode("utf-8", "replace")[:200]
    except Exception as e:  # noqa: BLE001
        return -1, "", f"{type(e).__name__}: {e}"


print("路径探测（关注 JSON 且非 404 的端点）：\n")
for method, path in CANDIDATES:
    code, ctype, body = probe(method, path)
    is_json = "json" in ctype.lower() or body.lstrip().startswith(("{", "["))
    flag = "✅ JSON" if is_json else ("HTML" if "html" in ctype.lower() else "")
    print(f"[{code:>4}] {flag:8} {method} {path}")
    if is_json and code == 200:
        print(f"        {body[:400]}")

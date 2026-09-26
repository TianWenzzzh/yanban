"""探测梧桐 registry-server 的真实 API 前缀（只读）。

目的：确认能否用本地令牌读回「研伴」的审核状态。
方法：对候选 base+path 组合发 GET，挑出返回 JSON 的组合。
"""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path

TOKEN = Path(r"E:\AIC智能体迁移包\code\yanban-registry\.acps-cli\tokens\registry-user.json")
CTX = ssl.create_default_context()

BASES = [
    "https://wt.ioa.pub/registry-server/api/v1",
    "https://wt.ioa.pub/registry-server",
    "https://wt.ioa.pub/api/v1",
    "https://wt.ioa.pub",
]
PATHS = ["/account/me", "/agent/client"]


def get(url: str, token: str, timeout: int = 25):
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}"


def main() -> None:
    token = json.loads(TOKEN.read_text(encoding="utf-8"))["access_token"]
    for base in BASES:
        for path in PATHS:
            url = base + path
            code, body = get(url, token)
            looks_json = body.lstrip().startswith(("{", "["))
            tag = "JSON ✅" if looks_json else "HTML"
            print(f"[{code}] {tag}  {url}")
            if looks_json:
                print(f"        {body[:500]}")


if __name__ == "__main__":
    main()

"""梧桐注册侧状态核查（只读 + 内存续期，不写回令牌文件、不调用任何写接口）。

流程：refresh-token 续期 → GET /agent/client 列出本账号名下智能体及审核状态。
"""

from __future__ import annotations

import json
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r"E:\AIC智能体迁移包")
TOKEN_FILE = ROOT / "code" / "yanban-registry" / ".acps-cli" / "tokens" / "registry-user.json"
OUT = ROOT / "输出" / "证据" / "wutong_registry_status.json"
API = "https://wt.ioa.pub/registry-server/api/v1"
CTX = ssl.create_default_context()


def req(method: str, url: str, *, token: str | None = None, body: dict | None = None, timeout: int = 30):
    headers = {"Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=CTX) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return -1, f"{type(e).__name__}: {e}"


def jload(raw: str):
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def main() -> int:
    log: dict = {"api_base": API, "steps": []}
    stored = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))

    code, raw = req("POST", f"{API}/auth/refresh-token", body={"refresh_token": stored.get("refresh_token")})
    log["steps"].append({"step": "refresh-token", "status": code, "resp": raw[:400]})
    print(f"[{code}] POST /auth/refresh-token")
    refreshed = jload(raw)
    token = (refreshed or {}).get("access_token")
    if not token:
        print(f"  ❌ 续期失败：{raw[:300]}")
        print("\n结论：本地令牌已失效且无法自动续期 —— 需要人工执行 `acps-cli auth login`。")
        OUT.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1
    print("  ✅ 续期成功（仅内存持有，未写回令牌文件）")

    for path, label in [("/account/me", "账号信息"), ("/agent/client", "名下智能体清单")]:
        code, raw = req("GET", API + path, token=token)
        log["steps"].append({"step": path, "status": code, "resp": raw[:6000]})
        print(f"\n[{code}] GET {path}  —— {label}")
        data = jload(raw)
        if data is None:
            print("  " + raw[:300])
            continue
        print("  " + json.dumps(data, ensure_ascii=False, indent=2)[:2500])

    OUT.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n证据已落盘：{OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

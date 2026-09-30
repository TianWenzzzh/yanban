"""容器内验证：这条 /rpc 到底会不会把一次入站调用记成一条 AMP access 记录，且 caller 是真实调用方。

自包含（不依赖 shell 里拼 python），打印逐条判定与退出码：
  0 = 记录 +≥1 且 caller == 我发出去的 senderId；
  3 = 有响应但没落记录（就是修复前那个失效模式）；
  4 = 落记录了但 caller 不是真实 senderId（归属仍然是写死的）；
  2 = 连不上服务（端口/进程问题，不算产品结论）。
"""
import glob
import json
import os
import socket
import sys
import urllib.error
import urllib.request

SENDER = os.environ.get("CHECK_SENDER", "1.2.156.3088.1.9999.R182CHK.SELFTEST.0001")
CANDIDATE_PORTS = [int(x) for x in (os.environ.get("CHECK_PORTS") or "8031,8032,8033,8034,8035,8036,8040,8060").split(",")]


def count_records():
    tot = {}
    for p in glob.glob("/app/logs/amp_access_*.jsonl"):
        try:
            tot[p] = sum(1 for _ in open(p, encoding="utf-8", errors="replace"))
        except OSError:
            tot[p] = -1
    return tot


def live_port():
    for port in CANDIDATE_PORTS:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=3):
                try:
                    body = urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=6).read()
                    info = json.loads(body)
                    print(f"  端口 {port} /health ->", str(info)[:160])
                    if info.get("aic"):
                        return port, info
                except Exception as exc:  # noqa: BLE001 — 端口开着但不是我们的 health
                    print(f"  端口 {port} 可连但 /health 异常：{type(exc).__name__}")
                    return port, {}
        except OSError:
            continue
    return None, {}


def body() -> bytes:
    return json.dumps({
        "jsonrpc": "2.0", "id": "r182chk", "method": "rpc",
        "params": {"command": {"type": "task-command", "id": "c1",
                               "taskId": "11111111-1111-1111-1111-111111111111",
                               "sentAt": "2026-09-30T13:00:00Z", "senderRole": "partner",
                               "senderId": SENDER, "command": "start",
                               "dataItems": [{"id": "d1", "type": "text", "text": "r182 自测：多模态钓鱼检测"}]},
                   }}).encode("utf-8")


port, info = live_port()
if not port:
    print("判读：没有任何候选端口在听 ⇒ RC=2（服务没起来，别读成'修复无效'）")
    sys.exit(2)

before = count_records()
req = urllib.request.Request(f"http://127.0.0.1:{port}/rpc", data=body(),
                             headers={"Content-Type": "application/json"}, method="POST")
try:
    resp = urllib.request.urlopen(req, timeout=90).read()
    print("  /rpc 响应:", resp[:200].decode("utf-8", "replace"))
except urllib.error.HTTPError as exc:
    print("  /rpc HTTP", exc.code, exc.read()[:160].decode("utf-8", "replace"))
except Exception as exc:  # noqa: BLE001
    print("判读：/rpc 请求失败", type(exc).__name__, str(exc)[:120], "⇒ RC=2")
    sys.exit(2)

after = count_records()
delta = {os.path.basename(p): after[p] - before.get(p, 0) for p in after if after[p] - before.get(p, 0)}
print("  新增记录:", delta or "{}  ⇒ 一条都没多")
if not delta:
    print("判读：有响应但没落 access 记录 ⇒ RC=3（就是修复前的失效模式：被调用数不到）")
    sys.exit(3)

target = [p for p in after if os.path.basename(p).startswith("amp_access_") and after[p] > before.get(p, 0)]
last = ""
if target:
    lines = [x for x in open(target[0], encoding="utf-8", errors="replace") if x.strip()]
    last = lines[-1] if lines else ""
rec = json.loads(last) if last.strip() else {}
caller = ((rec.get("body") or {}).get("caller") or {}).get("aic")
callee = ((rec.get("body") or {}).get("callee") or {}).get("aic")
print(f"  最后一条：caller={caller} callee={callee}")
if caller != SENDER:
    print(f"判读：caller 不是真实 senderId（期望 {SENDER}）⇒ RC=4（归属仍写死）")
    sys.exit(4)
print("判读：RC=0｜一次入站调用 = 一条记录，且记的是真实调用方")
sys.exit(0)

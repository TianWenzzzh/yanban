"""只读体检：注册在梧桐上的这个智能体，入站调用到底会不会被记进 AMP access 日志。

要回答的问题（跑之前写死）：
  T1 进程实际跑的是哪个模块（literature_partner 还是 partner_base 的 build_partner_app）；
  T2 /rpc 这条路由是谁注册的——SDK 的 add_aip_rpc_router **不发** AccessEmitter（已读源码确认），
     partner_base 的自定义端点才发。所以"注册在平台上的那个智能体"如果走前者，被调用也记不到数。
  T3 本地打一次 /health 与一次 /rpc（get 一个不存在的 taskId），看响应形状与是否落一条 access 记录
     （记录条数在调用前后各数一次，差值必须 ≥1 才算"这条路径会计数"）。
"""
import glob
import json
import subprocess
import urllib.request

APP = "/app"


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


print("T1 进程:", sh("ps -eo args | grep -iE 'uvicorn|python' | grep -v grep | head -4"))
for f in ("literature_partner.py", "partner_base.py"):
    p = f"{APP}/{f}"
    if glob.glob(p):
        print(f"   {f}: 存在，行数", sh(f"wc -l < {p}"))
print("   literature_partner 里的路由来源:",
      sh(f"grep -n 'add_aip_rpc_router\\|build_partner_app\\|AccessEmitter' {APP}/literature_partner.py | head -6"))

port = sh("ss -ltnp 2>/dev/null | grep -oE ':80[0-9]{2}' | head -1 | tr -d ':'")
port = port or "8031"
print("T3 端口猜测:", port)
try:
    print("   /health ->", urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=10).read()[:200].decode())
except Exception as exc:
    print("   /health -> 失败", type(exc).__name__, str(exc)[:120])

logs = sorted(glob.glob("/app/logs/amp_access_*.jsonl")) + sorted(glob.glob(f"{APP}/logs/amp_access_*.jsonl"))
before = {p: sum(1 for _ in open(p, encoding="utf-8", errors="replace")) for p in logs}
print("   调用前 access 记录:", json.dumps({p.split('/')[-1]: n for p, n in before.items()}, ensure_ascii=False) or "（一个文件都没有）")

body = json.dumps({"jsonrpc": "2.0", "id": "t3", "method": "get",
                   "params": {"taskId": "00000000-0000-0000-0000-000000000000"}}).encode()
req = urllib.request.Request(f"http://127.0.0.1:{port}/rpc", data=body,
                             headers={"Content-Type": "application/json"}, method="POST")
try:
    print("   /rpc ->", urllib.request.urlopen(req, timeout=20).read()[:260].decode("utf-8", "replace"))
except Exception as exc:
    txt = ""
    try:
        txt = exc.read()[:260].decode("utf-8", "replace")
    except Exception:
        pass
    print("   /rpc -> 失败", type(exc).__name__, str(exc)[:120], txt)

after = {p: sum(1 for _ in open(p, encoding="utf-8", errors="replace")) for p in logs}
delta = {p.split("/")[-1]: after[p] - before.get(p, 0) for p in logs if after[p] - before.get(p, 0)}
print("T2/T3 判定：这次入站调用新增的 access 记录 =", delta or "0 —— 这条 /rpc 路径不写 AMP access 日志")
print("   现有 access 文件清单:", [p.split("/")[-1] for p in logs] or "无")

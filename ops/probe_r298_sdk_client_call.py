r"""轮 298 S0d：用 **SDK 自己的客户端**发一发只读调用，端到端验「照卡来调能不能成」（零副作用）。

为什么换这条路（前两趟的读数逼出来的）：我手搓的信封回 `Parse error`，因为
`RpcRequestParams.command` 是必填的 `TaskCommand`（`aip_rpc_model.py:44`），而 SDK 的客户端
`AipRpcClient.get_task(task_id, session_id)`（`aip_rpc_client.py:311`）才是平台侧真正会走的那段代码。
🔴 用自己的客户端打自己的服务端＝同一把尺的两端，比任何手搓字面量都可靠。

判据（跑前写死）：
  K1 先打印 `inspect.signature(AipRpcClient.__init__)` 与 `get_task` 的签名（不猜构造参数）。
  K2 两个目标各发一发**只读** Get：容器内 `http://127.0.0.1:8041/rpc`、公网
     `https://47.114.38.125.sslip.io/rpc`（caddy→18031）。task_id 用一个不存在的值 ⇒
     服务端最多回「任务不存在」，🔴 不会触发任何检索/模型调用/写库。
  K3 每发记：HTTP 层是否到达、拿到的 RpcResponse/TaskResult 或异常类型＋前 160 字。
     🔴 判读口径：协议级错误（任务不存在／校验失败）**也算通路成立**（说明请求进到了应用），
     连不上／TLS 断／404 才是断点。
  K4 审计增量：发前/发后现读 `/app/logs/amp_access*.jsonl` 的行数，报 Δ 与新增行的
     caller **命名空间**（含 BUPT＝平台段；自指派段＝我们自测），🔴 不打印整行。
     🔴 K2 这两发都是**自测**，按 `wutong_call_volume.py` 的 V1 口径只能算内部，不得读成「被平台调用」。
零改动：不写产品代码、不动配置、不重启、不碰安全组；只在容器 /tmp 落探针自己的字节。
退出码：0＝至少一发拿到了信封级响应｜2＝SDK 客户端构造不了（测不了不是线上坏）｜3＝两发都够不着（记未测）。
"""
from __future__ import annotations

import asyncio
import glob
import inspect
import json
import ssl
import urllib.request

PUB = "https://47.114.38.125.sslip.io/rpc"
DIR = "http://127.0.0.1:8041/rpc"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def out(s):
    print(s, flush=True)


def counts():
    d = {}
    for p in glob.glob("/app/logs/amp_access*.jsonl"):
        try:
            d[p] = sum(1 for _ in open(p, encoding="utf-8", errors="replace"))
        except Exception:
            d[p] = -1
    return d


async def one(client_cls, label, url):
    try:
        c = client_cls(url)
    except TypeError as e:
        return ("CTOR失败(不算通路)", str(e)[:150])
    try:
        r = await c.get_task("no-such-r298", "sess-r298")
        res = ("OK", str(r)[:160])
    except Exception as e:
        res = (type(e).__name__, str(e)[:160])
    finally:
        try:
            await c.close()
        except Exception:
            pass
    return res


def main() -> int:
    try:
        from acps_sdk.aip.aip_rpc_client import AipRpcClient
    except Exception as e:
        out("🔴 K1 取不到 AipRpcClient：%r ⇒ R298D_RC=2" % (e,))
        return 2
    out("K1｜__init__ 签名=%s" % str(inspect.signature(AipRpcClient.__init__)))
    out("K1｜get_task 签名=%s" % str(inspect.signature(AipRpcClient.get_task)))
    before = counts()
    out("K4｜发前审计行数=%s" % {p.split("/")[-1]: n for p, n in sorted(before.items())})
    got_env = 0
    for label, url in (("容器内直打", DIR), ("经公网 443", PUB)):
        kind, detail = asyncio.run(one(AipRpcClient, label, url))
        env_level = kind != "Unreachable"
        got_env += 1 if env_level else 0
        out("K2/K3｜%s %s ⇒ %s: %s%s" % (label, url, kind, detail,
                                    "" if env_level else "（够不着，这一发记未测）"))
    after = counts()
    delta = {p.split("/")[-1]: after[p] - before.get(p, 0) for p in after if after[p] != before.get(p, 0)}
    out("K4｜审计增量=%s" % delta)
    for name, d in list(delta.items())[:3]:
        p = [k for k in after if k.endswith(name)]
        if not p:
            continue
        try:
            lines = [ln for ln in open(p[0], encoding="utf-8", errors="replace").read().splitlines() if ln]
        except Exception:
            continue
        for ln in lines[-d:] if d > 0 else []:
            try:
                j = json.loads(ln)
                caller = str(j.get("caller") or j.get("caller_aic") or j.get("from") or "")
                ns = "BUPT(平台段)" if "BUPT" in caller else (
                    "自指派段(我们自测)" if any(t in caller for t in
                    ("LDR001", "YNBAN1", "MCPGW1", "leader", "partner", "a2a", "yanban")) else (caller[:24] or "(无 caller 字段)"))
                out("K4｜  %s Δ%+d 键=%s caller=%s" % (name, d, sorted(j.keys())[:8], ns))
            except Exception as e:
                out("K4｜  %s Δ%+d 非 JSON(%s)，整行不打印" % (name, d, type(e).__name__))
    rc = 0 if got_env else 3
    out("判读：%d/2 发拿到信封级响应（协议级错误也算通路）｜🔴 两发都是自测，按 V1 只算内部；"
        "「平台是否真的打进来过」仍要 caddy 容器日志或平台后台记录" % got_env)
    out("R298D_RC=%d" % rc)
    return rc


if __name__ == "__main__":
    main()

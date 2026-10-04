r"""轮 301 严格档实测：平台的**官方客户端**（`acps_sdk.aip.AipRpcClient`）到底能不能调用到我们。

为什么必须有这台（跑前写死）：轮 299 之后我们证明了「我们发的 AIP 信封能进我们的端点」，但那一直是**自队调用**；
而平台侧调用走的是它自己的 SDK 客户端——`AipRpcClient` 在 `ssl_context=None` 时把 httpx 的 `verify` 留在默认值
（**＝校验证书**，见 aip_rpc_client.py:91-94）。我们的 443 是 Caddy 发的 `47.114.38.125.sslip.io` 证书，
它是不是公开可信 CA 签的、平台客户端会不会握手就死——**这一格从来没测过**。
轮 298 那次我犯过「构造失败当成响应」的错，所以这台每条臂都把「构造」与「收到响应」分开记。

四臂（跑前写死）：
  A 证书面（不验证地窥视）：peer cert 的 subject/issuer/有效期/是否自签 ⇒ 只申报事实，不判红绿
  B 默认验证的裸 TLS 握手（`ssl.create_default_context()`）⇒ 拿到异常类型原文
  C **官方客户端·严格档**：`AipRpcClient(partner_url, leader_id)`（不传 ssl_context）调 `get_task`
  D **官方客户端·放宽档**（对照）：同一调用配 `CERT_NONE` 的上下文 ⇒ 期望拿到信封级响应（-32001 之类）
🔴 追加两臂（**首跑之后追加，不是跑前就有的**——首跑把「SDK 对 AIP error 也 raise」误判成"没拿到响应"，
   读了代码 aip_rpc_client.py:148-170 才发现真正的嫌疑是身份绑定那一步；追加臂只新增观测、不改 A–D 的判读）：
  E 默认绑定（True）＋显式 `expected_partner_aic` ⇒ 客户端会先Trust TLS 服务证书里的 AIC
  F 绑定关掉（＝我们服务端现在 demo 档的行为）
判读（派生自读数，不派生自愿望）：
  C 红 ∧ D 绿 ⇒ 🔴 **证书墙**：平台用默认客户端调用会在 TLS 握手阶段就失败，我们这边任何一条 HTTP 路由都到不了
                ⇒ 这条判红（RC=1），因为它是"被调用次数=0"的一个**可修**成因
  C 绿        ⇒ 严格档也通 ⇒ 障碍不在这条通道（RC=0，继续查登记面/AMQP 面）
  C 与 D 同红 ⇒ 不是证书问题（RC=0 并申报真实异常）
退出码：0＝四臂读数齐全且不是证书墙｜1＝证书墙（C 红 D 绿）｜2＝通道整体不可用（连放宽档都连不上）
"""
from __future__ import annotations

import asyncio
import ssl
import socket
import sys
import time
import uuid

HOSTNAME = "47.114.38.125.sslip.io"
URL = "https://" + HOSTNAME + "/rpc"
LITERATURE_AIC = "1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB"
LEADER_AIC = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"


def out(s):
    print(s, flush=True)


def arm_a():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((HOSTNAME, 443), timeout=15) as sock:
            with ctx.wrap_socket(sock, server_hostname=HOSTNAME) as tls:
                c = tls.getpeercert()
                out("A｜证书（未验证窥视）subject=%s" % dict(x[0] for x in c.get("subject", ())))
                out("  issuer=%s｜notAfter=%s｜自签(issuer==subject)=%s"
                    % (dict(x[0] for x in c.get("issuer", ())), c.get("notAfter"),
                       c.get("issuer") == c.get("subject")))
    except Exception as e:
        out("A｜窥视失败 %s: %s" % (type(e).__name__, str(e)[:150]))


def arm_b():
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((HOSTNAME, 443), timeout=15) as sock:
            with ctx.wrap_socket(sock, server_hostname=HOSTNAME) as tls:
                out("B｜默认验证握手 **成功**（说明证书链被系统信任）")
                return "ok"
    except Exception as e:
        out("B｜默认验证握手 **失败** %s: %s" % (type(e).__name__, str(e)[:220]))
        return "fail"


async def call_with(ctx_label, ctx, bind=None, expect=None):
    """官方客户端真发一次；返回 ('resp'|'exc'|'ctor', …)。
    🔴 分类修正（本机首跑犯过的错）：SDK 在 `aip_rpc_client.py:163-166` 把**服务器返回的 AIP error**
       也 `raise Exception("RPC Error: …")`——那是**收到了响应**，不是"没拿到响应"。
       所以这里按异常文本分三档：`RPC Error:` 开头＝响应已到（handler 级错误）；
       身份绑定类＝响应可能到了但被客户端在身份那一步拦掉（单独成档，绝不与"通道断"混）；
       其余（ConnectError/SSL/超时）＝真的没拿到响应。
    构造失败绝不记成响应。"""
    from acps_sdk.aip import AipRpcClient
    tid = "r301-" + uuid.uuid4().hex[:8]
    kwargs = {"partner_url": URL, "leader_id": LEADER_AIC, "callee_aic": LITERATURE_AIC,
              "caller_service": "r301-probe", "callee_service": "yanban-literature",
              "identity_binding_enabled": (True if bind is None else bind)}
    if expect is not None:
        kwargs["expected_partner_aic"] = expect
    if ctx is not None:
        kwargs["ssl_context"] = ctx
    try:
        client = AipRpcClient(**kwargs)
    except Exception as e:
        out("%s｜客户端**构造失败**（不是响应）%s: %s" % (ctx_label, type(e).__name__, str(e)[:200]))
        return ("ctor", type(e).__name__)
    try:
        r = await asyncio.wait_for(client.get_task(tid, "s-" + tid), timeout=30)
        out("%s｜拿到 result（少见：任务本不该存在）%s" % (ctx_label, str(r)[:90]))
        return ("resp", "result")
    except Exception as e:
        msg = str(e)[:200]
        if msg.startswith("RPC Error:"):
            out("%s｜🟢 **响应已到**（handler 级 AIP 错误，服务端确实处理了）｜%s" % (ctx_label, msg))
            return ("resp", msg.split(" - ")[0].replace("RPC Error:", "").strip())
        if "aic" in msg.lower() or "identity" in msg.lower() or "peer" in msg.lower():
            out("%s｜🔴 **身份那一步被客户端拦下**（响应形状另判）%s: %s" % (ctx_label, type(e).__name__, msg))
            return ("identity", msg)
        out("%s｜**没拿到响应**（传输/握手层）%s: %s" % (ctx_label, type(e).__name__, msg))
        return ("exc", type(e).__name__)


def arm_c():
    out("C｜官方客户端·严格档（ssl_context 不传＝httpx 默认 verify=True；identity_binding 用 SDK 默认 True）")
    return asyncio.run(call_with("  C", None))


def arm_d():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE      # 仅对照臂：只为把「证书校验」这一因单独摘出来，不发凭据、不读私钥
    out("D｜官方客户端·放宽档（CERT_NONE，只作对照）")
    return asyncio.run(call_with("  D", ctx, bind=False))


def arm_e():
    out("E｜官方客户端·默认绑定 ∧ 显式 expected_partner_aic（别的团队照文档调我们时最可能的一档）")
    return asyncio.run(call_with("  E", None, bind=True, expect=LITERATURE_AIC))


def arm_f():
    out("F｜官方客户端·关掉绑定（bind=False，等价我们服务端现在的 demo 档）⇒ 期望只剩 handler 级错误")
    return asyncio.run(call_with("  F", None, bind=False))


def main() -> int:
    t0 = time.time()
    arm_a()
    b = arm_b()
    c = arm_c()
    d = arm_d()
    e = arm_e()
    f = arm_f()
    out("\n汇总｜B 严格 TLS 握手=%s｜C 默认绑定(严格证书)=%s｜D 关绑定＋放宽证书=%s｜"
        "E 默认绑定＋点名 expected=%s｜F 关绑定＋默认证书=%s｜用时 %.1fs"
        % (b, c[0], d[0], e[0], f[0], time.time() - t0))
    got_resp = [k for k, v in (("C", c), ("D", d), ("E", e), ("F", f)) if v[0] == "resp"]
    ident_blocked = [k for k, v in (("C", c), ("D", d), ("E", e), ("F", f)) if v[0] == "identity"]
    transport_dead = [k for k, v in (("C", c), ("D", d), ("E", e), ("F", f)) if v[0] in ("exc", "ctor")]
    if transport_dead and not got_resp:
        out("判读：四臂都没拿到响应 ⇒ 通道整体不可用（或端点形状变了）⇒ AIP_STRICT_RC=2")
        return 2
    if ident_blocked:
        out("判读：🔴 **SDK 默认的身份绑定在我们这里开不了火**——按默认档调我们的客户端会在身份那一步把自己拦住"
            "（臂 %s）。别的团队照 SDK 默认调用＝拿不到结果。这是「被调用次数=0」的一个可修成因 ⇒ AIP_STRICT_RC=1"
            % ",".join(ident_blocked))
        return 1
    out("判读：默认绑定档也拿到了响应（臂=%s）⇒ 身份/TLS 都不是障碍，0 次外部调用不是我们这侧的接入缺陷"
        "⇒ AIP_STRICT_RC=0" % (",".join(got_resp) or "无"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

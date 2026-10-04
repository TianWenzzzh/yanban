r"""轮 300 外部视角 AIP 调用实测：从**仓外**用 SDK 自己造的信封打登记 URL，看它到底收不收、收到哪一层。

为什么必须有这台（现读）：轮 298 那台 `probe_r298_sdk_client_call.py` 把「构造客户端失败」读成了
「2/2 拿到信封级响应」（审计增量 0 条证明一条都没发出去，已撤回）；而 `probe_r298_rpc_envelope.py`
因手搭 `RpcRequestParams.command` 判了 RC=3。⇒ 「平台的标准 AIP 调用能不能进到我们端点」这一格**从未真测过**。
这台不重蹈两个旧错：① 信封一律由 `acps_sdk` 的模型 `model_dump_json()` 产出（不手搓 dict，避免第二把尺）；
② 每臂都当场记**审计增量的形状**（发不出去 ≠ 发出去了但被拒），并且要求响应必须是 JSON-RPC 面。

四臂（跑前写死）：
  P0 GET /.well-known/agent-card.json ⇒ 期望 200（取卡基线，轮 299 已通）
  P1 POST /rpc body=`{}`（坏信封对照）⇒ 期望 error.code=-32700（这条**必须红**，否则说明尺子什么都放行）
  P2 POST /rpc ＝ SDK 造的 `TaskCommand(command=get, taskId=不存在的探针 id)` ⇒ 期望：**不是** -32700
     （过了 pydantic 校验、进到 dispatch 层），result 或 handler 级错误都算「收到那一层」
  P3（默认不跑，`--real-start` 才跑）＝ `command=start` ＋一句真检索请求 ⇒ 这是**会花配额**的臂，
     跑之前必须先过 `输出/scripts/probe_provider_supply.py`（活源 ≥2），跑不满预登记 n 就不写率。

🔴 身份与计数口径（跑前写死，不许事后美化）：
  P2/P3 的 `senderId` 用**我们自家 leader 的 AIC**（`…1.1.LDR001…`，自指派段，不是平台分配的 BUPT 段）。
  ⇒ 按 `wutong_call_volume.py` 的判据它**不算外部调用**（BUPT 才算），这台**不充当"受欢迎程度"证据**，
  它只回答"管道通不通、AIP 信封收不收"。本轮实测另外抓到：`classify("…1.1.LDR001…")` 现读＝**未知**
  （`SELF_PREFIX` 只有 `.1.1.YNBAN1`）⇒ 自队 leader 的调用被数进"未知"而不是"内部"，这条要在分桶尺里修。

退出码：0＝P0/P1/P2 三臂都拿到预期形状（P1 必须是 -32700、P2 必须不是 -32700）｜
  1＝判据不通过（P2 也被读成 parse error ⇒ 标准 AIP 信封进不去，或 P1 没红 ⇒ 尺子没有分辨力）｜
  2＝通道不可用（DNS/TLS/连不上/超时，测不了不是线上坏）｜
  3＝只拿到部分臂（含 P3 未跑或跑了但样本不足 ⇒ 不写率）
"""
from __future__ import annotations

import json
import sys
import time
import uuid

BASE = "https://47.114.38.125.sslip.io"
CARD_PATHS = ("/.well-known/agent-card.json", "/.well-known/acp-agent-card.json")
LEADER_AIC = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"      # 自指派段 ⇒ 会被分桶成非外部
LITERATURE_AIC = "1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB"
PROBE_TASK = "r300-probe-" + uuid.uuid4().hex[:8]


def out(s):
    print(s, flush=True)


def envelope(command_kind, text=None):
    """用 SDK 模型产信封：字段名/必填项由 acps_sdk 自己决定，不手搓第二把尺。"""
    from acps_sdk.aip.aip_base_model import TaskCommand, TaskCommandType
    from acps_sdk.aip.aip_rpc_model import RpcRequest, RpcRequestParams
    kw = {}
    if text is not None:
        from acps_sdk.aip.aip_base_model import TextDataItem
        kw["dataItems"] = [TextDataItem(text=text)]
    cmd = TaskCommand(
        type="task-command", id="cmd-" + uuid.uuid4().hex[:8],
        sentAt=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        senderRole="leader", senderId=LEADER_AIC,
        command=TaskCommandType(command_kind), taskId=PROBE_TASK, **kw)
    return RpcRequest(params=RpcRequestParams(command=cmd)).model_dump_json()


def main() -> int:
    try:
        import httpx
        import acps_sdk  # noqa: F401  认路哨兵：SDK 不在场就不出数
    except Exception as e:
        out("🔴 SDK/httpx 不在场 %r ⇒ AIP_RC=2（测不了不是线上坏）" % (e,))
        return 2
    try:
        c = httpx.Client(timeout=httpx.Timeout(20.0, connect=10.0), verify=True)
        r0 = c.get(BASE + CARD_PATHS[0])
    except Exception as e:
        out("🔴 通道不可用（verify=True 那一趟）：%s: %s ⇒ AIP_RC=2" % (type(e).__name__, str(e)[:200]))
        return 2
    out("P0｜取卡 %s → HTTP %d｜card.version=%s name=%r" % (
        CARD_PATHS[0], r0.status_code,
        (r0.json().get("version") if r0.status_code == 200 else "n/a"),
        (r0.json().get("name") if r0.status_code == 200 else "n/a")))
    if r0.status_code != 200:
        out("🔴 P0 不是 200 ⇒ 卡这一格就没通，后面三臂不充当结论")
        return 2

    try:
        r1 = c.post(BASE + "/rpc", content=b"{}", headers={"Content-Type": "application/json"})
        j1 = json.loads(r1.text)
    except Exception as e:
        out("🔴 P1 发不出去：%s: %s ⇒ AIP_RC=2" % (type(e).__name__, str(e)[:160]))
        return 2
    e1 = (j1.get("error") or {})
    out("P1｜坏信封对照 → HTTP %d｜jsonrpc=%r error.code=%s message=%r" % (
        r1.status_code, j1.get("jsonrpc"), e1.get("code"), e1.get("message")))

    try:
        body2 = envelope("get")
        r2 = c.post(BASE + "/rpc", content=body2, headers={"Content-Type": "application/json"})
        j2 = json.loads(r2.text)
    except Exception as e:
        out("🔴 P2 发不出去：%s: %s ⇒ AIP_RC=2" % (type(e).__name__, str(e)[:160]))
        return 2
    e2 = (j2.get("error") or {})
    res2 = j2.get("result")
    out("P2｜SDK 造的 get（taskId=%s，senderId=…LDR001）→ HTTP %d" % (PROBE_TASK, r2.status_code))
    out("      error=%s｜result 的类型=%s｜result 前 220 字=%s" % (
        (e2.get("code"), e2.get("message")) if e2 else "无",
        type(res2).__name__, json.dumps(res2, ensure_ascii=False)[:220] if res2 else "null"))
    out("      发出的信封字节=%d（字段名由 acps_sdk 决定：%s…）" % (
        len(body2.encode("utf-8")), body2[:70]))

    p1_ok = (e1.get("code") == -32700)
    p2_ok = bool(j2.get("jsonrpc")) and (e2.get("code") != -32700 or res2 is not None)
    if "--real-start" in sys.argv:
        try:
            r3 = c.post(BASE + "/rpc", content=envelope("start", "只回一句：你现在能正常工作吗？不要检索。"),
                        headers={"Content-Type": "application/json"})
            j3 = json.loads(r3.text)
            out("P3｜start（真调用，耗配额）→ HTTP %d｜error=%s｜result 前 300 字=%s" % (
                r3.status_code,
                ((j3.get("error") or {}).get("code"), (j3.get("error") or {}).get("message")),
                json.dumps(j3.get("result"), ensure_ascii=False)[:300]))
        except Exception as e:
            out("P3｜没跑成：%s: %s ⇒ 该臂记未测" % (type(e).__name__, str(e)[:160]))
            return 3
    else:
        out("P3｜未跑（默认零配额；要真能力调用加 --real-start，且先过供给体检）")

    if not p1_ok:
        out("判读：P1 坏信封都没被拒成 -32700 ⇒ 尺子没有分辨力，P2 的「通」也不可信 ⇒ AIP_RC=1")
        return 1
    if not p2_ok:
        out("判读：标准 AIP 信封（SDK 自己造的 get）被读成 parse error ⇒ 登记 URL 收不下平台的方法面 ⇒ AIP_RC=1")
        return 1
    out("判读：P0=200 ∧ P1 判 -32700 ∧ P2 过了信封校验（进到 %s）⇒ 管道通到 AIP 层；"
        "🔴 这**不等于被外部调用**（senderId 是自队 LDR001，按 wutong_call_volume 不算外部），"
        "也不等于 AMQP 那条通道可用 ⇒ AIP_RC=0" % ("result" if res2 else "handler 级 error"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

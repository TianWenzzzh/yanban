r"""轮 298 S0c：一发**由 SDK 自己造出来的合法 AIP 请求**打到 /rpc（只读方法，零副作用）。

为什么要这台（前面两趟的读数逼出来的）：
  S0b 实测 `POST https://47.114.38.125.sslip.io/rpc` 用 `{"method":"tasks/get"}` 回的是
  `Parse error — method 应等于字面量 'rpc'`。我当场把它写成「我们的端点不收 AIP 标准方法名」——
  🔴 **那句错了，撤回**：`acps_sdk/aip/aip_rpc_model.py:50` 写的就是
  `method: Literal["rpc"] = "rpc"` ＋ `params: RpcRequestParams` ⇒ 平台按 AIP 发来的形状是
  `{"method":"rpc","params":{…}}`，是我的探针把内层方法名放到了外层。
  所以「照卡来调到底通不通」这一格**仍未测**——必须用 SDK 自己造请求来测，而不是我手搓字面量。

判据（跑前写死）：
  Q1 用**容器里装的 SDK** 构造请求：`from acps_sdk.aip.aip_rpc_model import RpcRequest, RpcRequestParams`，
     取 `model_dump()` 的 JSON 原样发 ⇒ 🔴 不手写外层字段名（手写就是第二把尺）。
     取不到这两个类 ⇒ RC=2（测不了不是线上坏）。
  Q2 只取**只读**那一支：params 里选 get/cancel 之外的 get 语义（先看 RpcRequestParams 的字段再选，
     不许猜）；拿不到合法 params ⇒ RC=3 并申报「没测成」。
  Q3 两个目标各打一发并**分开报**：容器内 `http://127.0.0.1:8041/rpc`（自打）与
     公网 `https://<sni>/rpc`（走 caddy 18031）；HTTP 码、JSON-RPC 信封里的 error/message 前 120 字。
     🔴 两码同 ⇒ 通路没问题；公网那发若 4xx 而内网 2xx ⇒ 断在反代路由，那才是「平台调不到」的机制。
  Q4 审计增量：打之前/之后各现读被调侧 `amp_access_*.jsonl` 的**行数**，报 Δ；若 Δ>0 只报新增行的
     caller **命名空间**（含 BUPT 还是自指派段），🔴 不打印整行（里面可能有对端标识）。
     🔴 这是**自测**：按 `wutong_call_volume.py` 的 V1 口径算内部，绝不读成「被平台调用」。
零改动：不写产品代码、不动配置、不重启；只在 /tmp 落探针自己的输出。
退出码：0＝Q3 两发都取到信封级读数｜2＝SDK 取不到类｜3＝params 造不出合法请求（记未测）。
"""
from __future__ import annotations

import json
import urllib.request

SNI = "47.114.38.125.sslip.io"
TARGETS = [("容器内直打", "http://127.0.0.1:8041/rpc"), ("经公网 443", "https://" + SNI + "/rpc")]


def out(s):
    print(s, flush=True)


def counts():
    import glob
    return {p: sum(1 for _ in open(p, encoding="utf-8", errors="replace")) for p in glob.glob("/app/logs/amp_access*.jsonl")}


def main() -> int:
    try:
        from acps_sdk.aip.aip_rpc_model import RpcRequest, RpcRequestParams
    except Exception as e:
        out("🔴 Q1 SDK 取不到 RpcRequest/RpcRequestParams：%r ⇒ R298C_RC=2" % (e,))
        return 2
    fields = list(getattr(RpcRequestParams, "model_fields", {}) or {})
    out("Q1｜SDK 在场；RpcRequest.method 的字面量=%s｜RpcRequestParams 字段=%s"
        % (RpcRequest.model_fields["method"].annotation, fields))
    body = None
    for shape in ({}, {"taskId": "no-such-task-r298"}, {"task_id": "no-such-task-r298"}):
        try:
            p = RpcRequestParams(**shape)
            body = RpcRequest(params=p).model_dump(mode="json")
            out("Q2｜用 params=%s 造出了合法请求（外层 method=%r）" % (shape, body.get("method")))
            break
        except Exception as e:
            out("Q2｜  形状 %s 造不出：%s" % (shape, str(e)[:90]))
    if body is None:
        out("判读：Q2 造不出合法 params ⇒ 这一格记未测 ⇒ R298C_RC=3")
        return 3
    out("Q2｜请求体（只有协议字段，无凭据）=%s" % json.dumps(body, ensure_ascii=False)[:200])
    before = counts()
    ok = 0
    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for label, url in TARGETS:
        data = json.dumps(body).encode("utf-8")
        try:
            r = urllib.request.urlopen(urllib.request.Request(
                url, data=data, headers={"Content-Type": "application/json", "Host": SNI},
                method="POST"), timeout=15)
            code, txt = r.status, r.read(400).decode("utf-8", "replace")
        except Exception as e:
            code = getattr(e, "code", None)
            txt = (getattr(e, "read", lambda: b"")() or b"")[:300].decode("utf-8", "replace") or repr(e)[:120]
        if code is not None:
            ok += 1
        out("Q3｜%s → HTTP=%s｜信封=%s" % (label, code, txt[:220]))
    after = counts()
    delta = {k: after.get(k, 0) - before.get(k, 0) for k in after if after.get(k, 0) != before.get(k, 0)}
    out("Q4｜审计行数增量=%s（before=%d 个文件 / after=%d 个文件）" % (delta, len(before), len(after)))
    for p, d in delta.items():
        try:
            tail = [ln for ln in open(p, encoding="utf-8", errors="replace").read().splitlines() if ln][-d:]
        except Exception:
            tail = []
        for ln in tail[:2]:
            try:
                j = json.loads(ln)
                keys = sorted(j.keys())
                caller = str(j.get("caller") or j.get("caller_aic") or j.get("from") or "")
                ns = "BUPT(平台段)" if "BUPT" in caller else ("自指派段" if any(t in caller for t in
                     ("LDR001", "YNBAN1", "MCPGW1", "leader", "partner", "a2a")) else (caller[:24] or "(无 caller 字段)"))
                out("Q4｜  %s Δ%+d｜键=%s｜caller 命名空间=%s" % (p.split("/")[-1], d, keys[:8], ns))
            except Exception as e:
                out("Q4｜  %s Δ%+d｜非 JSON（%s），整行不打印" % (p.split("/")[-1], d, type(e).__name__))
    rc = 0 if ok == len(TARGETS) else 3
    out("判读：Q3 取到 %d/%d 发的 HTTP 码｜🔴 这是自测（caller 是我们自己的段），按 V1 口径算内部，"
        "不读成「被平台调用」｜零写远端（只落 /app 只读与 /tmp）" % (ok, len(TARGETS)))
    out("R298C_RC=%d" % rc)
    return rc


if __name__ == "__main__":
    main()

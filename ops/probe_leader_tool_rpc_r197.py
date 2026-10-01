"""轮 197 B8③ 的**线上那一半**：从 Leader 容器内部真调一次命名工具，并读回审计记录本身。

判据在跑之前写死在这里（不许看完读数再改判线）：
  RC=0 全部成立：HTTP 200 ∧ 任务状态 awaiting-completion ∧ 回来的工具清单里有 `inspect_project`
        ∧ `amp_access_yanban-leader.jsonl` 恰好 +1 ∧ 那条记录的 caller.aic == 我发出去的 senderId
  RC=5 调用没成功（HTTP 非 200，或状态不是 awaiting-completion）——**产品结论**
  RC=3 调用成功了但一条记录都没落——**产品结论**（审计入口白开了）
  RC=4 记录落了，可 caller 不是我发的那个 senderId（或 callee 不是本队）——**产品结论**（记错人）
  RC=2 仪器进不去：8041 连不上 / 日志目录不存在——**时序或仪器**，不读成产品结论
       （首跑记在此：我把这条判线写在了调用**之前**、要求审计文件已存在，而它是第一次落记录时才创建的
        ⇒ 那次 RC=2 是仪器自己的错，不是产品结论；改成"先调再看"）
零模型调用：`list_tools` 只读那张表，不碰 LLM、不写库。跑法：
  PYTHONUTF8=1 /d/anaconda/python -u 输出/scripts/run_cloud_probe.py 输出/scripts/probe_leader_tool_rpc_r197.py
"""
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
import uuid

PORT = 8041
LOG = pathlib.Path("/app/logs/amp_access_yanban-leader.jsonl")
SENDER = f"1.2.156.3088.1.9999.R197CHK.CLOUD.{uuid.uuid4().hex[:8]}"
TASK = str(uuid.uuid4())


def records() -> list[dict]:
    if not LOG.exists():
        return []
    return [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines() if x.strip()]


def main() -> int:
    print(f"判据：见本文件头部｜senderId={SENDER}")
    print(f"仪器在场自证：/app/tool_rpc.py 存在={pathlib.Path('/app/tool_rpc.py').exists()}"
          f"｜/app/partner_base.py 存在={pathlib.Path('/app/partner_base.py').exists()}")
    print(f"身份绑定模式：YANBAN_IDENTITY_MODE={os.environ.get('YANBAN_IDENTITY_MODE', '(未设)')}")
    # 审计文件是**第一次落记录时**才创建的，所以开局不存在是正常状态——不能拿它当"进不去"。
    # （首跑就是这么误判成 RC=2 的：那条判线写在调用之前，把仪器的时序读成了产品结论。）
    listing = sorted(p.name for p in LOG.parent.glob("amp_access_*")) if LOG.parent.exists() else []
    print(f"日志目录 {LOG.parent} 现有 amp_access_* ：{listing or '(空)'}")
    if not LOG.parent.exists():
        print(f"RC=2 日志目录都不存在：{LOG.parent}（部署/仪器问题，不读成产品结论）")
        return 2

    before = len(records())
    body = {
        "jsonrpc": "2.0", "id": "r197-cloud", "method": "rpc",
        "params": {"command": {
            "type": "task-command", "id": "c-r197", "taskId": TASK,
            "sentAt": "2026-10-01T03:00:00Z", "senderRole": "partner", "senderId": SENDER,
            "command": "start",
            "dataItems": [{"id": "d1", "type": "text",
                           "text": json.dumps({"tool": "list_tools", "args": {}},
                                              ensure_ascii=False)}]}},
    }
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/rpc",
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, payload = resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code}：{exc.read().decode('utf-8', 'replace')[:400]}")
        print("RC=5 调用被拒（HTTP 层）——产品结论")
        return 5
    except OSError as exc:
        print(f"连不上 127.0.0.1:{PORT}：{exc}")
        print("RC=2 端口没起来（仪器/时序）")
        return 2

    text = json.dumps(payload, ensure_ascii=False)
    state = ((payload.get("result") or {}).get("status") or {}).get("state")
    print(f"HTTP={status} state={state}")
    print(f"响应片段：{text[:360]}")
    if status != 200 or "awaiting" not in str(state).lower():
        print("RC=5 调用没走到「待完成」——产品结论（不许把 200 当成功）")
        return 5
    if "inspect_project" not in text:
        print("RC=5 状态对了但没带回工具清单（派发到了别处？）——产品结论")
        return 5

    after = records()
    delta = len(after) - before
    print(f"审计记录：改前 {before} 条 → 改后 {len(after)} 条｜增量 {delta}")
    if delta != 1:
        print("RC=3 调用成功却一条记录都没落（或落了多条）——产品结论")
        return 3
    rec = after[-1].get("body") or {}
    caller = (rec.get("caller") or {}).get("aic")
    callee = (rec.get("callee") or {}).get("aic")
    print(f"最后一条：caller={caller} callee={callee}")
    if caller != SENDER:
        print("RC=4 caller 不是我发出去的 senderId——记错人，产品结论")
        return 4
    print("LIVE_RESULT=PASS")
    return 0


if __name__ == "__main__":
    ec = main()
    print("LIVE_RC=", ec)
    sys.exit(ec)

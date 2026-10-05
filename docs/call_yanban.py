#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""研伴·文献检索智能体 —— 一发调用（stdlib only，装好 Python 3 就能跑，不用装任何包）。

用法（Windows 用户请照下面这两种形状，别把中文直接敲进 cmd 的参数里）：
    python call_yanban.py "检索多智能体协作方向的文献 5 篇"
    python call_yanban.py --file ask.txt
    python call_yanban.py --tools                      # 列 Leader 那侧可派发的只读工具
    python call_yanban.py --url http://<host>:8041/rpc --tool '{"tool":"list_tools","args":{}}'

要改的目标机/端口用环境变量，不改代码：YANBAN_RPC_URL、YANBAN_LEADER_URL。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

RPC_URL = os.environ.get("YANBAN_RPC_URL", "http://47.95.252.83:8031/rpc")
LEADER_URL = os.environ.get("YANBAN_LEADER_URL", "http://47.95.252.83:8041/rpc")
CARD_URL = os.environ.get("YANBAN_CARD_URL", "http://47.95.252.83:8031/.well-known/agent-card.json")
# 调用方身份：填你自己的 AIC（在梧桐上注册过的那颗）；没有就填一个能自证的标识串，
# 服务端会原样记进我们的调用账本（谁调的、调了几次）。
MY_ID = os.environ.get("YANBAN_CALLER_ID", "guest-" + uuid.uuid4().hex[:8])


def post(url: str, payload: dict, timeout: int = 120) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_body": e.read()[:300].decode("utf-8", "replace")}


def aip_start(text: str) -> dict:
    """AIP v2 的任务指令：外层 method 恒为字面量 "rpc"，业务在 params.command 里。"""
    return {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "rpc",
            "params": {"command": {
                "type": "task-command", "id": "cmd-" + str(uuid.uuid4()),
                "sentAt": "2026-10-06T00:00:00Z", "senderRole": "leader", "senderId": MY_ID,
                "command": "start", "taskId": "task-" + str(uuid.uuid4()),
                "sessionId": "sess-" + str(uuid.uuid4()),
                "dataItems": [{"type": "text", "id": "t1", "text": text}]}}}


def show(resp: dict) -> int:
    if "_http_error" in resp:
        print("❌ HTTP %s：%s" % (resp["_http_error"], resp["_body"]))
        return 1
    if resp.get("error"):
        print("❌ 协议层错误 %s：%s" % (resp["error"].get("code"),
                                     str(resp["error"].get("message"))[:200]))
        return 1
    res = resp.get("result") or {}
    state = ((res.get("status") or {}).get("state")) or "?"
    print("taskId=%s  状态=%s" % (res.get("taskId"), state))
    for p in res.get("products") or []:
        print("── 产物（技能 %s）──" % p.get("name"))
        for item in p.get("dataItems") or []:
            print(item.get("text") or "")
    if not (res.get("products") or []):
        for item in (res.get("status") or {}).get("dataItems") or []:
            print(item.get("text") or "")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 0
    if args[0] == "--tools":
        with urllib.request.urlopen(CARD_URL.replace("/.well-known/agent-card.json",
                                                     "/companion/tools"), timeout=30) as r:
            table = json.loads(r.read().decode("utf-8"))
        items = table if isinstance(table, list) else (table.get("tools") or [])
        print("可派发的只读工具 %d 颗（打 %s 取到的）" % (len(items), LEADER_URL))
        for t in items[:60]:
            name = t.get("name") if isinstance(t, dict) else t
            print("  ·", name)
        print("用法：python call_yanban.py --tool '{\"tool\":\"<名字>\",\"args\":{...}}'")
        return 0
    if args[0] == "--tool":
        tool_json = args[1] if len(args) > 1 else '{"tool":"list_tools","args":{}}'
        print("→ 打 %s（Leader 的命名工具面）｜调用方 %s" % (LEADER_URL, MY_ID))
        return show(post(LEADER_URL, aip_start(tool_json)))
    if args[0] == "--url":
        url = args[1]
        text = " ".join(args[2:]) or "你好，你现在能做什么？"
        return show(post(url, aip_start(text)))
    if args[0] == "--file":
        text = open(args[1], encoding="utf-8").read().strip()
    else:
        text = " ".join(args)
    print("→ 打 %s｜调用方 %s" % (RPC_URL, MY_ID))
    return show(post(RPC_URL, aip_start(text)))


if __name__ == "__main__":
    raise SystemExit(main())

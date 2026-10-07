#!/usr/bin/env python3
"""轮 309：把平台首页那个「查询智能体在线状态」框的**同一次请求**复刻出来，读它自己的判定。

为什么要这台（一条链上的三件事一次说清）：
  · 队长说"最后在这个能查到才行"——那个框背后调的就是 `POST /discovery/acps-adp-v2/discover`，
    请求体是 `{type:'filtered', limit:5, filter:{conditions:[{field:'aic',op:'eq',value:<AIC>}]}}`
    （逐字取自页面源码 `输出/_scratch/wutong_home.html:2170—2200`，不是猜的）；
  · 页面的判定逻辑（同文件 `findAgentStatus`/`queryOnlineStatus`）：取 `result.acsMap` 与 `result.aliveMap`，
    两个都空 ⇒ 「未查询到智能体」；`aliveMap[aic].alive === true` ⇒ 「<名字> · 在线」并显示
    「最近心跳：<Asia/Shanghai 时间>」；否则「离线」。**这就是平台侧的心跳读数**——
    上一轮我以为它没有公开端点（monitor 的 `/heartbeat/liveness` 在 `wt.ioa.pub` 回落成 HTML），
    其实平台把 alive 状态并进了 Discovery 的响应里；
  · 所以这台同时回答验收①（在册查得到）与验收⑤（心跳是否被平台认成 alive）。

判线（跑前写死）：
  Q1 现役 …1DHO：`acsMap` 里查得到（页面不会说"未查询到"）
  Q2 现役 …1DHO：`aliveMap` 里有没有条目、`alive` 是什么、`lastSeenAt` 是什么——**照实印**，
     离线也判 0（这条读数是平台侧的聚合与静默阈值决定的，我方只负责"送进去"，已另证）
  Q3 已删的 …1022：`acsMap`/`aliveMap` 都应当没有 ⇒ 页面显示「未查询到智能体」（与队长截图一致，这是对的）
退出码：0=Q1 查到（不论在线与否）；3=Q1 查不到（那就是"平台上还查不到我们"）；2=通道不成立。
"""
from __future__ import annotations

import json
import ssl
import sys
import urllib.request

URL = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
LIVE = "1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO"
DEAD = "1.2.156.3088.1.BUPT.BNN2UD.B3AOPA.DZGBZX.1022"


def page_query(aic: str) -> dict:
    """逐字复刻页面那次 fetch（同一 URL、同一请求体、同一 accept）。"""
    body = json.dumps({"type": "filtered", "limit": 5,
                       "filter": {"conditions": [{"field": "aic", "op": "eq", "value": aic}]}}).encode()
    req = urllib.request.Request(URL, data=body, method="POST",
                                 headers={"accept": "application/json",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def find_agent_status(data: dict, aic: str):
    """页面的 findAgentStatus 逐条对齐：acsMap 先按键取、再按 item.aic 小写比；aliveMap 同理。"""
    result = data.get("result") or data.get("data") or data or {}
    acs_map = result.get("acsMap") or {}
    alive_map = result.get("aliveMap") or {}
    low = aic.lower()
    acs = acs_map.get(aic) or next((v for k, v in acs_map.items()
                                    if str((v or {}).get("aic") or "").lower() == low), None)
    alive = alive_map.get(aic) or next((v for k, v in alive_map.items() if k.lower() == low), None)
    return acs, alive, acs_map, alive_map


def show(label: str, aic: str) -> tuple[bool, dict]:
    try:
        data = page_query(aic)
    except Exception as e:  # noqa: BLE001
        print("%s|🔴 通道不成立（%r）" % (label, e), flush=True)
        raise
    acs, alive, acs_map, alive_map = find_agent_status(data, aic)
    print("%s|AIC=…%s｜acsMap %d 条、aliveMap %d 条"
          % (label, aic[-13:], len(acs_map), len(alive_map)), flush=True)
    if acs:
        print("     acs：name=%s version=%s active=%s JSONRPC=%s"
              % (acs.get("name"), acs.get("version"), acs.get("active"),
                 [e.get("url") for e in (acs.get("endPoints") or [])
                  if e.get("transport") == "JSONRPC"]), flush=True)
    print("     alive：%s" % (json.dumps(alive, ensure_ascii=False) if alive else "（aliveMap 里没有这颗）"), flush=True)
    if acs or alive:
        verdict = ("在线" if (alive or {}).get("alive") is True else
                   ("离线" if alive else "有卡但无 alive 条目"))
        print("     页面会显示：%s%s" % ((acs.get("name") if acs else aic) + " · " + verdict,
                                       "｜" + str((alive or {}).get("lastSeenAt") or "暂无最近心跳时间。")), flush=True)
    else:
        print("     页面会显示：未查询到智能体（Discovery 没有返回该 AIC）", flush=True)
    return bool(acs), {"acs": bool(acs), "alive": alive}


def main() -> int:
    print("Q0|请求形状取自页面源码（`type:filtered` + `filter.conditions[aic eq]`），零写入", flush=True)
    try:
        found_live, info = show("Q1/Q2|现役", LIVE)
        show("Q3|已删的那颗", DEAD)
    except Exception:  # noqa: BLE001
        return 2
    print("判读｜%s" % ("✅ 平台首页那个框按新 AIC 查得到（acs 命中）；alive 读数见上行，照实报不粉饰"
                       if found_live else "🔴 平台仍查不到现役那颗 ⇒ 队长那条『最后在这个能查到』还没满足"),
          flush=True)
    print("ALIVE|%s" % ("true" if (info.get("alive") or {}).get("alive") is True else
                        ("false" if info.get("alive") else "无条目")), flush=True)
    print("PAGEQ_RC=%d" % (0 if found_live else 3), flush=True)
    return 0 if found_live else 3


if __name__ == "__main__":
    sys.exit(main())

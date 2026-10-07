#!/usr/bin/env python3
"""轮 309 取证：平台「按 AIC 查在线」查不到我们，根因在**平台侧 alive 索引停摆**，不在我们这条链。

三条独立证据（全部只读，跑前写死判线）：
  E1 我们的心跳**确实到了平台 Kafka**：`amp.heartbeat` 的 latest 偏移在长（两次取样 Δ>0），
     并且我方那条真实心跳能送进去再逐字读回（另台 `probe_r309_heartbeat_roundtrip.py` 已证 `RT_RC=0`）。
  E2 平台把心跳变成"在线名册"的那条流**没在走**：`amp.heartbeat.alive-delta` 的 latest 偏移两次取样 **Δ==0**，
     且 discovery 自己的 `admin/alive-sync/status` 里 `lastDeltaReceivedAt`/`lastSeenSeq` 停在同一个时刻、
     `snapshotGeneratedAt` 还是 10-01 ⇒ 名册是"10-01 快照 + 到 10-06 11:58Z 的增量"，
     任何在那之后才拿到 AIC/才开始发心跳的智能体，都不可能出现在里面（含我们刚迁移的这颗）。
  E3 对照：拿一个**别人的、名册里已有的** AIC 用页面同一形状查 ⇒ 命中且带 alive；
     我们那颗 ⇒ acsMap/aliveMap 都 0 条；已删的旧那颗 ⇒ 也 0 条（这条是"应该查不到"，与队长截图一致）。
判读：E1 过 + E2 的 Δ==0 ⇒ 「查不到」成因在平台侧（我方无可再修的部分）；若 E2 的 Δ>0 而我们还查不到 ⇒ 回头查我方。
退出码：0=按上述成因成立（如实报告，不是"我们坏了"）；3=成因不成立（E1 或 E2 与假设相反，要回查我方链路）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import ssl
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRIPTS = os.path.join(PKG, "输出", "scripts")


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


FETCH = load("fetch_evidence_r309", "probe_r309_kafka_fetch.py")
DISCOVER = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
STATUS = "https://wt.ioa.pub/discovery/admin/alive-sync/status"
LIVE = "1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO"
DEAD = "1.2.156.3088.1.BUPT.BNN2UD.B3AOPA.DZGBZX.1022"


def post(body: dict, url: str = DISCOVER) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def maps_for(aic: str):
    d = post({"type": "filtered", "limit": 5,
              "filter": {"conditions": [{"field": "aic", "op": "eq", "value": aic}]}})
    res = d.get("result") or {}
    acs_map, alive_map = res.get("acsMap") or {}, res.get("aliveMap") or {}
    return acs_map.get(aic), alive_map.get(aic), len(acs_map), len(alive_map)


def main() -> int:
    # ── E1 心跳到没到 Kafka（取两次 latest，看是否在长）────────────────
    hb1 = FETCH.list_offsets("amp.heartbeat", 0)
    dl1 = FETCH.list_offsets("amp.heartbeat.alive-delta", 0)
    print("E1|amp.heartbeat latest=%s｜E2|amp.heartbeat.alive-delta latest=%s" % (hb1, dl1), flush=True)
    gap = 45
    print("…等 %d 秒复取（这段时间我方至少发 %d 条心跳出去）" % (gap, gap // 15), flush=True)
    time.sleep(gap)
    hb2 = FETCH.list_offsets("amp.heartbeat", 0)
    dl2 = FETCH.list_offsets("amp.heartbeat.alive-delta", 0)
    dhb, dld = (hb2 or 0) - (hb1 or 0), (dl2 or 0) - (dl1 or 0)
    print("E1|amp.heartbeat Δ=%d（>0 ⇒ 心跳在进平台主题）⇒ %s" % (dhb, "过" if dhb > 0 else "🔴 反常"), flush=True)
    print("E2|amp.heartbeat.alive-delta Δ=%d（==0 ⇒ 平台把心跳写进「在线名册」的那条流没在走）" % dld, flush=True)

    st = get_json(STATUS)
    shard = (st.get("shards") or {}).get("hb-000") or {}
    print("E2|discovery alive-sync：aliveCount=%s knownCount=%s lastDeltaReceivedAt=%s lastDeltaAppliedAt=%s"
          % (st.get("aliveCount"), st.get("knownCount"), st.get("lastDeltaReceivedAt"),
             st.get("lastDeltaAppliedAt")), flush=True)
    print("E2|  shard hb-000：lastSeenSeq=%s kafkaNextOffset=%s snapshotGeneratedAt=%s｜lastError=%s"
          % (shard.get("lastSeenSeq"), shard.get("kafkaNextOffset"), shard.get("snapshotGeneratedAt"),
             st.get("lastError")), flush=True)

    # ── E3 三方对照：别人的 / 我们的 / 已删的 ─────────────────────────
    ctrl = None
    d = post({"type": "explicit", "query": "智能体", "limit": 30})
    for k, v in ((d.get("result") or {}).get("acsMap") or {}).items():
        if k != LIVE and k != DEAD:
            ctrl = k
            break
    for label, aic in (("对照（别人的在册 AIC）", ctrl), ("我方现役", LIVE), ("我方已删旧颗", DEAD)):
        if not aic:
            continue
        acs, alive, na, nl = maps_for(aic)
        print("E3|%s …%s ⇒ acsMap %d 条、aliveMap %d 条｜alive=%s lastSeenAt=%s"
              % (label, aic[-13:], na, nl,
                 (alive or {}).get("alive") if alive else "—",
                 (alive or {}).get("lastSeenAt") or (alive or {}).get("aliveLastSeenAt") or "—"), flush=True)

    ok = dhb > 0 and dld == 0
    print("判读｜%s" % ("✅ 我方心跳在进平台主题（E1 Δ>0），而平台的 alive-delta 流没在推进（E2 Δ==0、"
                       "delta 停在 %s、快照还是 %s）⇒ 首页那个框查不到我们＝平台侧名册停摆，"
                       "我方链路已无更多可做（需平台方重新 bootstrap/resync）"
                       % (str(st.get("lastDeltaReceivedAt"))[:19], str(shard.get("snapshotGeneratedAt"))[:10])
                       if ok else
                       "🔴 成因假设不成立（E1 Δ=%s、E2 Δ=%s）⇒ 回头查我方链路" % (dhb, dld)), flush=True)
    print("ALIVEGAP_RC=%d" % (0 if ok else 3), flush=True)
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())

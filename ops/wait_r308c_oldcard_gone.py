r"""轮 308c：盯 discovery 里那张**已删除记录**的老卡（…05BB / 1.3.0）何时消失。

背景（实测）：为去掉死路卡，既已把 1.3.0（…05BB）记录在平台上删除（CLI `agent delete` 回
`status=deleted`，`agent list` 只剩 3 条、05BB 不在其中）。但 discovery 仍返回它的卡
（active=True、entry 老机死路）。查平台自己的 DSP 同步状态：`last_seq=953` **等于** registry
的 `newest_seq=953` ⇒ 同步面无积压 ⇒ **删除没有生成可用变更**（不是延迟）——是平台侧的行为/缺口，
客户端侧已无更多可做（记录已删）。本台只观察：它会不会在某个平台侧周期（快照/索引重建）后消失。

判据（跑前写死）：
  O0 每轮 POST 公开 discovery（与 `wutong_probe` 同款），只取含 `BNN2UD` 的条目。
  O1 **老卡消失**（无 05BB 条目）⇒ RC=0 收工，并报 1022 条目仍在（防"一起消失"这种更坏的结局）。
  O2 超时（`YANBAN_WAIT_MIN`，默认 120 分钟）仍见 05BB ⇒ RC=4 ＋申报"平台侧未移除死卡"。
  O3 顺带盯 1022 条目别消失：它若消失 ⇒ 立刻 RC=3（新的真问题，优先于人看老卡）。
退出码：0=老卡已消失（且 1022 还在）｜3=1022 卡没了（新问题）｜4=超时未见消失｜2=通道不成立。
只读：只发 discovery 查询。
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import time
import urllib.request

URL = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
OLD_TAIL, NEW_TAIL = "V1R7FH.U8O0NE.05BB", "B3AOPA.DZGBZX.1022"
CTX = ssl.create_default_context()


def snapshot() -> dict[str, dict]:
    req = urllib.request.Request(
        URL, data=json.dumps({"type": "explicit", "query": "研伴 科研协作 文献检索", "limit": 20}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    acs_map = (d.get("result") or {}).get("acsMap") or {}
    return {aic: acs for aic, acs in acs_map.items() if "BNN2UD" in aic}


def main() -> int:
    minutes = float(os.environ.get("YANBAN_WAIT_MIN", "120") or 120)
    poll = float(os.environ.get("YANBAN_WAIT_POLL", "300") or 300)
    deadline = time.time() + minutes * 60
    n = 0
    while True:
        n += 1
        try:
            entries = snapshot()
        except Exception as e:  # noqa: BLE001
            print("O0|第 %d 轮读数缺失（%r）⇒ 本轮跳过" % (n, e), flush=True)
            entries = None
        if entries is not None:
            old = [a for a in entries if a.endswith(OLD_TAIL)]
            new = [a for a in entries if a.endswith(NEW_TAIL)]
            print("O0|第 %d 轮｜研伴条目 %d 个：老卡(05BB)=%s 新卡(1022)=%s"
                  % (n, len(entries), "在" if old else "已消失", "在" if new else "🔴没了"), flush=True)
            if not new:
                print("O3|🔴 新卡（1022）不见了——这是新问题，优先看它 ⇒ OLDCARD_RC=3", flush=True)
                return 3
            if not old:
                print("O1|✅ 老卡已从 discovery 消失，新卡仍在 ⇒ OLDCARD_RC=0", flush=True)
                return 0
        if time.time() >= deadline:
            print("O2|⏳ 到点（%d 分钟）老卡仍在 discovery——记录早已删除、同步面无积压 ⇒ "
                  "**平台侧未移除死卡**（如实申报，客户端侧已无更多可做）⇒ OLDCARD_RC=4" % minutes, flush=True)
            return 4
        time.sleep(poll)


if __name__ == "__main__":
    sys.exit(main())

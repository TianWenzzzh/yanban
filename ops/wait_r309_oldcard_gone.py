r"""轮 309：盯 discovery 里**已删除的 1.5.0（…1022）**老卡何时消失，同时守住现役 1.5.1（…1DHO）不许跟着没。

背景（实测，不是设想）：轮 308c 删 1.3.0 时量到"删除会传播到 discovery，但有 10—40 分钟延迟"
（`wait_r308c_oldcard_gone.py` 第 2 轮实测 `OLDCARD_RC=0`）。本轮 2026-10-07 14:2x 删掉 1.5.0
（回执 `status=deleted`，`agent list` 复问已不在名下），所以这台的判据照同一形状写：
老卡消失＝0；现役卡消失＝3（新问题，优先于人看老卡）；到点仍在＝4（申报平台侧未移除，客户端已无更多可做）。

判据（跑前写死）：
  O0 每轮 POST 公开 discovery（与 `wutong_probe`／`pull_r309_platform_card.py` 同款请求体），只取含 `BNN2UD` 的条目。
  O1 老卡（…1022）消失 ⇒ RC=0，并报现役（…1DHO）仍在。
  O2 超时（`YANBAN_WAIT_MIN`，默认 120 分钟）仍见老卡 ⇒ RC=4。
  O3 现役卡（…1DHO）不见了 ⇒ 立刻 RC=3。
退出码：0=老卡没了且现役还在｜3=现役没了｜4=到点老卡仍在｜2=通道不成立（读不到 discovery）。
只读：只发 discovery 查询，不写任何东西。
"""
from __future__ import annotations

import json
import os
import pathlib
import ssl
import sys
import time
import urllib.request

URL = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
OLD_TAIL, LIVE_TAIL = "A.DZGBZX.1022", "D.YYTVI4.1DHO"


def snapshot() -> dict:
    req = urllib.request.Request(
        URL, data=json.dumps({"type": "explicit", "query": "研伴 科研协作 文献检索", "limit": 20}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=40, context=ssl.create_default_context()) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    acs_map = (d.get("result") or {}).get("acsMap") or {}
    return {aic: acs for aic, acs in acs_map.items() if "BNN2UD" in aic}


def main() -> int:
    minutes = float(os.environ.get("YANBAN_WAIT_MIN", "120") or 120)
    poll = float(os.environ.get("YANBAN_WAIT_POLL", "240") or 240)
    deadline = time.time() + minutes * 60
    n = 0
    while True:
        n += 1
        try:
            entries = snapshot()
        except Exception as e:  # noqa: BLE001
            print("O0|第 %d 轮读数缺失（%r）⇒ 本轮跳过（读数缺失不等于卡消失）" % (n, e), flush=True)
            entries = None
        if entries is not None:
            old = [a for a in entries if a.endswith(OLD_TAIL)]
            live = [a for a in entries if a.endswith(LIVE_TAIL)]
            print("O0|第 %d 轮｜研伴条目 %d 个：老卡(1022)=%s 现役(1DHO)=%s"
                  % (n, len(entries), "在" if old else "已消失", "在" if live else "🔴没了"), flush=True)
            if not live:
                print("O3|🔴 现役 1.5.1 那张不见了——这是新问题，优先看它 ⇒ OLDCARD_RC=3", flush=True)
                return 3
            if not old:
                print("O1|✅ 1.5.0 老卡已从 discovery 消失，现役 1.5.1 仍在 ⇒ OLDCARD_RC=0", flush=True)
                return 0
        if time.time() >= deadline:
            print("O2|⏳ 到点（%d 分钟）老卡仍在 discovery：记录早已删除（CLI status=deleted），\n"
                  "     按轮 308c 实测这类移除本就有分钟级到半小时级延迟——如实申报，不在客户端侧硬猜 ⇒ OLDCARD_RC=4"
                  % minutes, flush=True)
            return 4
        time.sleep(poll)


if __name__ == "__main__":
    sys.exit(main())

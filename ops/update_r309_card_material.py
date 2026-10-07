#!/usr/bin/env python3
"""轮 309：把 `code/yanban/acs/acs-literature.json` 换成平台 1.5.1 那张卡的**取回件**。

为什么取回而不是手改：卡材料是「发给平台/给别人照调」的那份源。手改容易只改 aic 不改 version、
或把 provider 少填一格，于是本地一张、平台一张（这正是本轮要修的三者不一致）。
做法：读 `输出/证据/轮309/discovery_1DHO_原卡.json`（`pull_r309_platform_card.py` 从公开 discovery
原样落盘），整份写入 acs 材料，然后**逐字段回读对账**——对不上就 RC=3 且不落盘。
零凭据、零外发（只写本地一个文件，写前先断言目标 aic/version 是探针取回的那颗）。
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
PULLED = ROOT / "输出" / "证据" / "轮309" / "discovery_1DHO_原卡.json"
TARGET = ROOT / "code" / "yanban" / "acs" / "acs-literature.json"
EXPECT_AIC = "1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO"
EXPECT_VERSION = "1.5.1"


def main() -> int:
    card = json.loads(PULLED.read_text(encoding="utf-8"))
    if card.get("aic") != EXPECT_AIC or card.get("version") != EXPECT_VERSION:
        print("CARD|🔴 取回件不是期望那颗（aic=%s version=%s）⇒ 不动本地文件 ⇒ CARD_RC=3"
              % (card.get("aic"), card.get("version")), flush=True)
        return 3
    before = json.loads(TARGET.read_text(encoding="utf-8"))
    text = json.dumps(card, ensure_ascii=False, indent=2) + "\n"
    TARGET.write_text(text, encoding="utf-8")
    after = json.loads(TARGET.read_text(encoding="utf-8"))
    if after != card:
        print("CARD|🔴 落盘回读与取回件不一致 ⇒ CARD_RC=3", flush=True)
        return 3
    changed = [k for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)]
    print("CARD|改写的字段=%s" % changed, flush=True)
    print("CARD|aic=%s version=%s endPoints=%s"
          % (after["aic"], after["version"],
             json.dumps([e.get("url") for e in after.get("endPoints") or []], ensure_ascii=False)), flush=True)
    print("CARD_RC=0", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

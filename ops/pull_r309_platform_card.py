#!/usr/bin/env python3
"""轮 309：把平台上 1.5.1 那张卡（…1DHO）从公开 discovery **原样**取回，与我们本地的卡材料对账。

为什么要取回而不是手改本地文件：卡材料是发给别人照着调的那份源，手改一处就会留下
「本地一张 / 平台一张」的第二份真值。这里取回后逐字段比，只把**差异清单**打出来，
再决定改哪一侧（`partner_card()` 会按常量重算 endPoints，所以 endPoints 的差异不算差异）。
零凭据：discovery 是公开只读端点（轮 309 基线探针 T4 走过同一条）。
"""
from __future__ import annotations

import json
import pathlib
import urllib.request

HERE = pathlib.Path(__file__).resolve()
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
DISCOVER = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
LOCAL = ROOT / "code" / "yanban" / "acs" / "acs-literature.json"
DROP = ROOT / "输出" / "证据" / "轮309" / "discovery_1DHO_原卡.json"
NEW_TAIL = "A0G0KD.YYTVI4.1DHO"

KEY_SKIP = {"endPoints", "lastModifiedTime"}


def main() -> int:
    # 与轮 309 基线探针 T4 同一条调用（同端点、同请求体形状），别在这里另发明一套尺
    req = urllib.request.Request(
        DISCOVER,
        data=json.dumps({"type": "explicit", "query": "研伴 科研协作 文献检索", "limit": 20}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    import ssl
    with urllib.request.urlopen(req, timeout=40, context=ssl.create_default_context()) as r:
        doc = json.loads(r.read().decode("utf-8", "replace"))
    acs_map = (doc.get("result") or {}).get("acsMap") or {}
    mine = {a: v for a, v in acs_map.items() if "BNN2UD" in a}
    print("COUNT|BNN2UD 段条目 %d 张：%s" % (len(mine), [a[-13:] for a in mine]), flush=True)
    target = next((v for a, v in mine.items() if a.endswith(NEW_TAIL)), None)
    if target is None:
        print("PULL_RC=3 没取到 …%s 那张卡（discovery 读数见上）" % NEW_TAIL, flush=True)
        return 3
    DROP.parent.mkdir(parents=True, exist_ok=True)
    DROP.write_text(json.dumps(target, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SAVED|%s" % DROP.relative_to(ROOT), flush=True)

    local = json.loads(LOCAL.read_text(encoding="utf-8"))
    diffs = []
    for key in sorted(set(local) | set(target)):
        if key in KEY_SKIP:
            continue
        if json.dumps(local.get(key), ensure_ascii=False, sort_keys=True) != \
           json.dumps(target.get(key), ensure_ascii=False, sort_keys=True):
            diffs.append(key)
    print("aic|平台=%s 本地=%s" % (target.get("aic"), local.get("aic")), flush=True)
    print("version|平台=%s 本地=%s" % (target.get("version"), local.get("version")), flush=True)
    print("endPoints|平台=%s" % json.dumps(target.get("endPoints"), ensure_ascii=False), flush=True)
    print("DIFF|%s" % (diffs or "无（除 endPoints/lastModifiedTime 外逐字段一致）"), flush=True)
    print("PULL_RC=0", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

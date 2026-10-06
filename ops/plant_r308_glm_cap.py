r"""轮 308 负控：证明 `test_B8_review_generation_is_capped_small_enough_to_fit_its_budget` 真会咬人。

形状（与仓里植入台的规矩一致）：
  P0 起跑前把 `literature_partner.py` 的**原始字节**存下来（回滚只认这份，不是"再插一遍"）。
  P1 锚点必须恰好命中 1 次，否则判红停手（锚点漂了就不许动手）。
  P2 植入：`"max_tokens": 480` → `1024`（就是这条门要挡的那件事本身）。
  P3 跑 B8：必须 rc≠0 且失败数 ≥1（只看 rc 不看"红在哪"会放过收集期错误）。
  P4 按 P0 的字节还原，再算 sha256 与 mtime 形状，要求与起跑前逐字节相等。
退出码：0＝负控开火且已还原｜2＝前置不成立（锚点不是 1 次）｜3＝门没红｜4＝还原后字节不等。
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "code", "yanban"))
SRC = os.path.join(ROOT, "literature_partner.py")
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
OLD, NEW = '"max_tokens": 480', '"max_tokens": 1024'
TEST = "tests2/test_call_budget.py::test_B8_review_generation_is_capped_small_enough_to_fit_its_budget"


def out(s=""):
    print(s, flush=True)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def main() -> int:
    raw = open(SRC, "rb").read()
    before_sha = sha(raw)
    hits = raw.count(OLD.encode())
    out("P0｜起跑前 sha=%s 字节=%d" % (before_sha, len(raw)))
    if hits != 1:
        out("P2|🔴 锚点命中 %d 次（要求恰好 1 次）⇒ PLANT_R308_RC=2（不动手）" % hits)
        return 2
    open(SRC, "wb").write(raw.replace(OLD.encode(), NEW.encode()))
    try:
        p = subprocess.run([PY, "-m", "pytest", TEST, "-q"], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300,
                           env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"))
        tail = (p.stdout or "").strip().splitlines()[-1] if (p.stdout or "").strip() else ""
        failed = "failed" in tail
        out("P3｜植入后跑 B8 ⇒ rc=%s 末行=%s" % (p.returncode, tail[:120]))
        ok = p.returncode != 0 and failed
    finally:
        open(SRC, "wb").write(raw)
    after = open(SRC, "rb").read()
    out("P4｜已按起跑前字节还原：sha=%s 逐字节相等=%s" % (sha(after), after == raw))
    if after != raw:
        out("P4|🔴 还原后字节不等 ⇒ PLANT_R308_RC=4")
        return 4
    if not ok:
        out("判读｜🔴 门没红（rc≠0 且失败数≥1 未同时成立）⇒ PLANT_R308_RC=3")
        return 3
    out("判读｜✅ 负控开火且按字节还原 ⇒ PLANT_R308_RC=0（B8 不是装饰）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

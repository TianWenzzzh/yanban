"""把「17/24（71%，p=0.0274）」这个手算错的门槛在三份文档里改成表算出的 18/24（75%，p=0.0227）。

为什么单独跑这一趟：功效表的 bug 修完之后，**表是对的、散文还是错的**——
我写正文时是心算的组合数（少加了一项）。这正是"prose 与数据不同步"的老形状，
所以逐处断言锚点唯一、并让新值来自 `need()/p_at()` 而不是再心算一次。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from land_r119_readout import crlf_patch  # noqa: E402
from prereg_r122_plan_ab_v2 import need, p_at  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
LOG = YB / "docs" / "ITERATION_LOG.md"
STATE = YB / "docs" / "RUNTIME_STATE.md"
HAND = ROOT / "code" / "team-repo" / "docs" / "HANDOFF.md"

M = 24
maj, pv = need(M), p_at(M, need(M))
GOOD = f"{maj}/{M}（{100 * maj / M:.0f}%，p={pv:.4f}）"
print(f"以函数为准的 24 对门槛：{GOOD}")
assert maj == 18 and 0.02 < pv < 0.03, f"函数又不对了：{maj} {pv}"

crlf_patch(LOG, [("门槛 17/24 同向（71%）", f"门槛 {maj}/{M} 同向（{100 * maj / M:.0f}%）"),
                 ("正文里「12 对→10/12」「24 对→17/24」从头就是按修正口径写的，没受影响。",
                  "正文里「12 对→10/12」不受影响；但「24 对→17/24（71%，p=0.0274）」是**我手算组合数时少加一项**，"
                  f"已按表改成 {GOOD}（三处文档同步）。⇒ 又一次印证：门槛这类数只能由函数出，不能心算。")])
crlf_patch(STATE, [("24 对门槛 17/24（71%，该点 p=0.0274）", f"24 对门槛 {GOOD}")])
crlf_patch(HAND, [("门槛 17/24（71%，p=0.0274）", f"门槛 {GOOD}")])
print("三份文档门槛已统一到函数值")

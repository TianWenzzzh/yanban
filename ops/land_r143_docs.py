r"""轮 143 落档三件事，全部字节级（两份文档是 CRLF，write_text 会把整份翻行尾）：
① 权威计数行 328 → 331；② ITERATION_LOG 追加本轮一节；③ RUNTIME_STATE 时钟插一条并把轮 142 降级。

每处锚点都必须恰好 1 次；出现两次 = 没有唯一锚 = 不落盘。
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
LOG = REPO / "docs" / "ITERATION_LOG.md"
STATE = REPO / "docs" / "RUNTIME_STATE.md"
SRC = pathlib.Path(r"C:\Users\Public\r143_log.md")
CRLF = bytes([13, 10])
LF = bytes([10])

OLD_COUNT = "G1 pytest=328 passed / 5 deselected"
NEW_COUNT = "G1 pytest=331 passed / 5 deselected"
COUNT_ANCHOR = "clock: 轮 142（"
COUNT_HEAD = (
    "clock: 轮 143（2026-09-25 05:5x–06:0x，🆕 **轮 142 登记的新发现 A 当场修完：「质量结构」"
    "从饼图改成同心弧，且是在部署之前就把新面渲出来看过的**：`Donut` 按 `d.avg / total` 切五片、"
    "中心印「五维均分合计 38.0」——可五维是各自 0—10 的**独立**评分，饼图邀请出「引用规范占 21.6%」"
    "这种不成立的读法，且五片全在 6.5—8.4 之间角度几乎等分，**有信息量的差异被图型抹平**。"
    "换成 `DimensionRings`：每维一条弧 = 该维 / `DIM_MAX`（新增常量 10），中心印均值 7.6，"
    "图下带分母写「合计 38.0 / 50」。改后 6.5 与 8.4 弧长差 68°，一眼分得出。"
    "🔴 探针在跑不许部署 ⇒ 验证走本地：`serve_local_dist.py` 用**线上真取回的两份 /stats JSON** 应答，"
    "渲 `npx vite build` 的新 bundle 浅/深两张（`g133_data_new_*.png`）并目视过。"
    "这台本地渲仪器首跑就骗人：两张字节数完全相同、纯白页——**Windows 注册表把 .js 报成 text/plain，"
    "浏览器对 module script 严格 MIME 检查 ⇒ 整页不渲而截图 RC=0**，修法是显式 extension_map；"
    "救我的是刚记下的那条哨兵「先看几张字节数是否彼此不同」。"
    "新闸门 `tests2/test_webui_rubric_rings.py` 3 条（负对照直接喂**改前那份表达式**，必须判红三条）。"
    "G1 采集数闸门第四次咬到（文档 328 / 采集 331 = 新增 3 条），G2/G3 均 RC=0。"
    "🔴 新发现 B（界面摊内部文件名）**没动**——「依据」列正是自证链落点，删了减审计、留着是噪音，"
    "两种读法都成立 ⇒ 交人类判一次。本轮两张是本地产物，线上仍跑旧 build，部署后要在线上重拍才算后效。"
    "旧一轮 "
)


def bump_count() -> str:
    raw = STATE.read_bytes()
    key = OLD_COUNT.encode("utf-8")
    if raw.count(key) != 1:
        raise AssertionError(f"计数锚点出现 {raw.count(key)} 次（应恰好 1 次）")
    out = raw.replace(key, NEW_COUNT.encode("utf-8"), 1)
    STATE.write_bytes(out)
    gone = OLD_COUNT.encode("utf-8") not in out
    return f"权威行 328→331（旧文本已清={gone}，新文本次数={out.count(NEW_COUNT.encode('utf-8'))}）"


def append_log() -> str:
    before = LOG.read_bytes()
    if not before.endswith(b"\r\n"):
        raise AssertionError(f"日志末行行尾不是 CRLF：{before[-20:]!r}")
    if "## 轮 143" in before.decode("utf-8"):
        return "日志已追加过"
    add = SRC.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    LOG.write_bytes(before + add)
    return f"日志追加 {len(add)} 字节"


def insert_clock() -> str:
    raw = STATE.read_bytes()
    key = COUNT_ANCHOR.encode("utf-8")
    n = raw.count(key)
    if n != 1:
        raise AssertionError(f"时钟锚点出现 {n} 次（应恰好 1 次）")
    if "轮 143（2026-09-25 05:5x" in raw.decode("utf-8"):
        return "时钟已插过"
    STATE.write_bytes(raw.replace(key, (COUNT_HEAD + COUNT_ANCHOR).encode("utf-8"), 1))
    return "时钟插入轮 143 条目"


def main() -> int:
    msgs = [bump_count(), insert_clock(), append_log()]
    after = STATE.read_bytes()
    crlf = after.count(CRLF)
    msgs.append(f"RUNTIME_STATE 行尾：CRLF={crlf} 裸LF={after.count(LF) - crlf}")
    txt = STATE.read_text(encoding="utf-8")
    msgs.append(f"权威行仍恰好 1 次：{txt.count('G1 pytest=331 passed / 5 deselected')}")
    print("；".join(msgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())

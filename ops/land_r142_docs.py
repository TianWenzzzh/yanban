r"""轮 142 落档：① 把「看图」一节以 CRLF 追加进 ITERATION_LOG.md；② 在 RUNTIME_STATE.md 的时钟行
头上插一条轮 142 条目并把轮 140 降级为「旧一轮」。

为什么用字节级：这两份文件都是 CRLF，`Path.write_text` 会把整份翻行尾（已犯过）。
锚点必须恰好 1 次，出现两次等于没有唯一锚。
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
LOG = REPO / "docs" / "ITERATION_LOG.md"
STATE = REPO / "docs" / "RUNTIME_STATE.md"
SRC = pathlib.Path(r"C:\Users\Public\r142_log.md")

ANCHOR = "clock: 轮 140（"
HEAD = (
    "clock: 轮 142（2026-09-25 05:1x–05:3x，🆕 **第一次把「设置」页看进眼里，抓到两列端点"
    "永远相同——根因是容器网络模式下 endpoint 被就地覆盖**：#25 的 70 对 A/B 在容器里跑"
    "（红线：探针在跑时不部署），空档拿来做欠着的看图——线上历史/协议/设置 × 浅深 = 6 张真截图，"
    "主题占比浅色 98.5/99.0/99.6%、深色 98.4/98.9/99.5%，三页 × 两色全部未贴边（只排除 1280px 这一档，"
    "窄视口区间仪器有下限，仍看不见）。眼睛抓到、三样门（G1/tsc/vite）都抓不到的缺陷："
    "合作方端点表六行的「宿主机端点」与「容器网络端点」一模一样，两列同源=信息量为 0 还看着像配错了。"
    "根因 `orchestrator.py:63-65` 在 `YANBAN_NET=compose` 时把 `endpoint` 就地覆盖成容器名，"
    "`leader.py:246` 又把覆盖后的值当宿主机端点报出去——全仓 grep 确认没有任何测试碰过 `load_partners`。"
    "改法：覆盖前留 `host_endpoint`，`/identity` 报 host 那份、路由仍走 compose_endpoint（零行为变更），"
    "webui 不动（标签本来就写对了，是后端把宿主机那份弄丢了）。新 `tests2/test_identity_endpoints.py` 5 条，"
    "其中「两列必须不相等」才是本轮所见的闸门，另配负对照：重跑改前表达式必须判出相等。"
    "🔴 修复只在本地，线上仍跑轮 130 那份 ⇒ 那两列现在照样相同，不许写「线上已修」，"
    "后效要等 A/B 收尾部署后重新截图才有前后对比。G1 采集数闸门第三次派上用场："
    "全量 `1 failed, 327 passed`（文档 323 / 采集 328 = 本轮新增 5 条），改权威行后复跑全绿。"
    "🔴 时钟从 140 直接跳 142：轮 141（起跑前预登记）只落了 ITERATION_LOG 一节，没写时钟条目 ⇒ "
    "这里记缺、不回头补一条假的。旧一轮 "
)


def do_log() -> str:
    before = LOG.read_bytes()
    if not before.endswith(b"\r\n"):
        raise AssertionError(f"日志末行行尾不是 CRLF：{before[-20:]!r}")
    if "## 轮 142" in before.decode("utf-8"):
        return "日志已追加过，跳过"
    add = SRC.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    LOG.write_bytes(before + add)
    return f"日志追加 {len(add)} 字节"


def do_clock() -> str:
    raw = STATE.read_bytes()
    key = ANCHOR.encode("utf-8")
    n = raw.count(key)
    if n != 1:
        raise AssertionError(f"时钟锚点 {ANCHOR!r} 出现 {n} 次（应恰好 1 次），不落盘")
    if "轮 142（2026-09-25 05:1x" in raw.decode("utf-8"):
        return "时钟已插过，跳过"
    STATE.write_bytes(raw.replace(key, (HEAD + ANCHOR).encode("utf-8"), 1))
    after = STATE.read_bytes()
    crlf_a, crlf_b = after.count(b"\r\n"), raw.count(b"\r\n")
    lf_a = after.count(b"\n") - crlf_a
    lf_b = raw.count(b"\n") - crlf_b
    if crlf_a != crlf_b or lf_a != lf_b:
        raise AssertionError(f"行尾被翻了：CRLF {crlf_b}->{crlf_a} 裸LF {lf_b}->{lf_a}")
    return f"时钟插入 {len(HEAD)} 字符，行尾不变（CRLF {crlf_a}／裸LF {lf_a}）"


def main() -> int:
    msgs = [do_log(), do_clock()]
    state = STATE.read_text(encoding="utf-8")
    msgs.append(f"权威行仍恰好 1 次：{state.count('G1 pytest=328 passed / 5 deselected')}")
    print("；".join(msgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())

r"""轮 143 补记落盘：① 权威计数行 331→332；② 时钟条目末尾补一句；③ 日志追加一小节。
字节级（两份文档是 CRLF）。每处锚点必须恰好 1 次。
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
LOG = REPO / "docs" / "ITERATION_LOG.md"
STATE = REPO / "docs" / "RUNTIME_STATE.md"
CRLF = bytes([13, 10])
LF = bytes([10])

OLD_COUNT = "G1 pytest=331 passed / 5 deselected"
NEW_COUNT = "G1 pytest=332 passed / 5 deselected"

# 时钟那条长句里的收尾锚点（本轮自己写的，唯一）
CLOCK_OLD = "新发现 B（界面摊内部文件名）**没动**"
CLOCK_NEW = ("焦点环第一次拿到机器读数（computed style 层：2px solid rgb(59,130,246)=primary.500，"
             "与 index.css:46-50 一致；像素层仍未确认，browser-use 截图通道报 viewport 0x0）；"
             "顺带把 Tailwind 档位闸门补上 CSS 点号写法 `theme(\"colors.primary.500\")` 这条盲区"
             "（旧闸门只认连字符类名，而轮 137 出事的正是 CSS 里的引用；补完实测 13 处点号引用全部有定义"
             "⇒ 无新线上缺陷，闸门是给下一次改动用的）。"
             "新发现 B（界面摊内部文件名）")

SECTION = """### 轮 143 补记（同日 06:1x–06:3x）：焦点环拿到机器读数，档位闸门补上 CSS 点号盲区

探针仍在跑，继续做欠着的「看图」项。焦点环这一处第一次有了可出示的读数：
`browser-use` 驱动真实浏览器打开**本地渲的产物 bundle**（`serve_local_dist.py` 用线上真取回的
两份 `/stats` JSON 应答），对 composer 输入框 `focus()` 后读计算样式：
`focusVisible=true`、`outline 2px solid rgb(59,130,246)`、`outline-offset 2px`——正是
`index.css:46-50` 声明的 `theme("colors.primary.500")`，而该档在配置里确有定义。
⇒ **轮 137 那一族「档位缺档 ⇒ 焦点环不显示」在这一处不成立**。逐字读数与三条边界在
`docs/evidence/g133_focus_ring.txt`。

🔴 三条边界必须跟着这条读数一起读：① 这是 computed style 不是像素——像素层仍未确认
（`browser-use` 的截图通道当场报 `NATIVE_BROWSER_VIEWPORT_UNAVAILABLE`，viewport 0x0、
`visibilityState=hidden`，要真眼睛看焦点环需要一个可见的浏览器表面）；② focus 由程序触发，
按钮那一支（只在键盘导航时才 match focus-visible）没测；③ 渲的是本地 bundle，线上仍是旧 build。
另外第一次按 Tab 之后 `activeElement` 仍是 `BODY`，那次量到 `outlineStyle:none` 是
**没聚焦**的读数——差点被当成"焦点环不显示"的证据；同一台仪器两次以不同方式险些骗人。

闸门补强：`tests2/test_webui_tailwind_tokens.py` 原来只认连字符类名（`bg-primary-300`），
认不到 `index.css` 里 `theme("colors.primary.500")` 这种点号写法 ⇒ CSS 侧档位引用是判据盲区，
而轮 137 出事的那一处恰恰写在 CSS 里。补 `DOTTED` 抽取 + 一条植入用例。
🔴 这条新用例首跑判红，红因是**我自己写的植入把所有点号匹配硬标成 primary**（`gray.800` 被当成
`primary.800`）——仪器自己采错样，不是被测物坏；改用捕获到的色板名后 5 条全绿。
补完的实测：`index.css` 共 13 处点号引用（primary 50/100/200/500/600/700 + gray 50/100/200/300/
600/800/900），primary 全部有定义 ⇒ **没有新的线上缺陷**，这条闸门是给下一次改动用的。

G1：采集数闸门第五次咬到（文档 331 / 采集 332 = 本轮新增 1 条），改权威行后复跑全绿。
"""


def bump_count() -> str:
    raw = STATE.read_bytes()
    key = OLD_COUNT.encode("utf-8")
    if raw.count(key) != 1:
        raise AssertionError(f"计数锚点 {raw.count(key)} 次")
    STATE.write_bytes(raw.replace(key, NEW_COUNT.encode("utf-8"), 1))
    return "权威行 331→332"


def amend_clock() -> str:
    raw = STATE.read_bytes()
    key = CLOCK_OLD.encode("utf-8")
    if raw.count(key) != 1:
        raise AssertionError(f"时钟锚点 {CLOCK_OLD!r} 出现 {raw.count(key)} 次（应恰好 1 次）")
    STATE.write_bytes(raw.replace(key, CLOCK_NEW.encode("utf-8"), 1))
    return "时钟补一句（焦点环读数 + 档位盲区闸门）"


def append_log() -> str:
    before = LOG.read_bytes()
    if not before.endswith(b"\r\n"):
        raise AssertionError(f"末行行尾不是 CRLF：{before[-20:]!r}")
    if "轮 143 补记" in before.decode("utf-8"):
        return "日志已追加过"
    add = SECTION.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    LOG.write_bytes(before + add)
    return f"日志追加 {len(add)} 字节"


def main() -> int:
    before = STATE.read_bytes()
    crlf_b, lf_b = before.count(CRLF), before.count(LF) - before.count(CRLF)
    msgs = [bump_count(), amend_clock(), append_log()]
    after = STATE.read_bytes()
    crlf_a, lf_a = after.count(CRLF), after.count(LF) - after.count(CRLF)
    msgs.append(f"RUNTIME_STATE 行尾 CRLF {crlf_b}->{crlf_a} 裸LF {lf_b}->{lf_a}")
    txt = after.decode("utf-8")
    msgs.append(f"权威行恰好 1 次：{txt.count('G1 pytest=332 passed / 5 deselected')}")
    print("；".join(msgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())

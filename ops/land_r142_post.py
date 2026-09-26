r"""轮 142 补记落盘：① 追加进 ITERATION_LOG.md；② 把时钟里那句「6 张真截图」改口成 10 张 / 五页，
并把两条登记未修的新发现写进同一句（时钟若留着旧范围，下一轮会以为另外三页没看过）。

字节级替换：这两份文件是 CRLF，`write_text` 会把整份翻行尾。锚点必须恰好 1 次。
"""
from __future__ import annotations

import pathlib
import sys

LOG = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
STATE = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")
SRC = pathlib.Path(r"C:\Users\Public\r142_post.md")
CRLF = bytes([13, 10])
LF = bytes([10])

OLD = "线上历史/协议/设置 × 浅深 = 6 张真截图"
NEW = ("线上五页（历史/协议/设置/数据概览/认知层）× 浅深 = 10 张真截图，"
       "另登记两条未修：环形图把五个各自 0—10 的均分画成份额、内部文件名摊在使用者界面上")


def append_log() -> str:
    before = LOG.read_bytes()
    if not before.endswith(b"\r\n"):
        raise AssertionError(f"末行行尾不是 CRLF：{before[-20:]!r}")
    if "轮 142 补记" in before.decode("utf-8"):
        return "日志已追加过"
    add = SRC.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    LOG.write_bytes(before + add)
    after = LOG.read_bytes()
    return f"日志追加 {len(add)} 字节｜CRLF={after.count(CRLF)}｜裸LF={after.count(LF) - after.count(CRLF)}"


def fix_clock() -> str:
    raw = STATE.read_bytes()
    key = OLD.encode("utf-8")
    n = raw.count(key)
    if n != 1:
        raise AssertionError(f"时钟锚点出现 {n} 次（应恰好 1 次），不落盘")
    STATE.write_bytes(raw.replace(key, NEW.encode("utf-8"), 1))
    after = STATE.read_bytes()
    ok = (after.count(CRLF) == raw.count(CRLF)
          and after.count(LF) - after.count(CRLF) == raw.count(LF) - raw.count(CRLF)
          and OLD.encode("utf-8") not in after and after.count(NEW.encode("utf-8")) == 1)
    return f"时钟改口 6→10 张：{ok}"


def main() -> int:
    print("；".join([append_log(), fix_clock()]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

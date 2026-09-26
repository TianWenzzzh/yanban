r"""把 RUNTIME_STATE.md 里「以本行为准」的 G1 计数从 323 改到本代采集数。

为什么用脚本而不是 Edit：这份文件是 CRLF，`Path.write_text` 会把整份翻行尾（已犯过）。
锚点必须恰好 1 次，否则一份文件里出现两行权威数 = 等于没有权威源。
"""
from __future__ import annotations

import pathlib
import sys

DOC = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")
OLD = "G1 pytest=323 passed / 5 deselected"
NEW = "G1 pytest=328 passed / 5 deselected"
CRLF = bytes([13, 10])
LF = bytes([10])


def main() -> int:
    raw = DOC.read_bytes()
    if raw.count(OLD.encode("utf-8")) != 1:
        print(f"锚点出现 {raw.count(OLD.encode('utf-8'))} 次（应恰好 1 次），不落盘")
        return 2
    crlf_before = raw.count(CRLF)
    bare_before = raw.count(LF) - crlf_before
    DOC.write_bytes(raw.replace(OLD.encode("utf-8"), NEW.encode("utf-8")))
    after = DOC.read_bytes()
    crlf_after = after.count(CRLF)
    bare_after = after.count(LF) - crlf_after
    ok = (crlf_after == crlf_before and bare_after == bare_before
          and after.count(NEW.encode("utf-8")) == 1 and OLD.encode("utf-8") not in after)
    print(f"CRLF {crlf_before}->{crlf_after}  裸LF {bare_before}->{bare_after}  "
          f"新行恰好1且旧行清空={ok}")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())

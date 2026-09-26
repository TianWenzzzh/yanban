"""local-env-quirks.md：追加"CRLF 文档改写的正确次序"一节（第一版脚本用错了锚点）。"""
import pathlib
import sys

P = pathlib.Path(r"C:/Users/天问/.qoder-cn/memory/local-env-quirks.md")

SEC = """

## 🔴 改 CRLF 文档：先归一、后放大，次序反了就等于把整份文件的行尾翻倍（2026-09-23 实测）

`read_bytes → decode → 在仍含 \\r\\n 的串上直接 replace("\\n", "\\r\\n") → write_bytes`
会把**每一个原有行尾**变成 `\\r\\r\\n`。实测一次改坏 3468 行、`git diff --numstat` 当场报
3517 增 / 3468 删（真实新增只有 49 行）。

- 唯一正确次序：`s = raw.decode("utf-8").replace("\\r\\n", "\\n")` → 改内容 →
  `P.write_bytes(s.replace("\\n", "\\r\\n").encode("utf-8"))`。
- 写完两条判据都要看：`count(b"\\r") == count(b"\\n")`（行尾纯不纯）、
  **旧内容是新内容的严格前缀** `new.startswith(old)`（证明"只是追加、没动过旧行"）。
- ⚠️ 断言必须放在 **写盘之前** 或至少"写完立刻回读+可回滚"。我那版把 CR 断言写在 `write_bytes` 之后，
  报错时文件已经坏了，只能再写一个修复脚本（`\\r\\r\\n` → `\\r\\n` 全局替换，
  新增段本来就是单 `\\r\\n` 不受影响）。

**Why:** 同一个"这份文档是 CRLF"的事实，上一轮救了我（必须按 CRLF 写回），这一轮又坑了我一次
（放大次序写反）——记下来比记住"上次怎么对的"更可靠。
**How to apply:** 任何用脚本改受版本控制的文本：先探 EOL，再按"归一→改→放大"走，最后双判据回读。
参见 [[feedback-measure-before-gate]]。
"""


def main() -> int:
    t = P.read_text(encoding="utf-8")
    marker = "先归一、后放大"
    assert marker not in t, "已经写过了"
    P.write_text(t.rstrip("\n") + "\n" + SEC, encoding="utf-8", newline="\n")
    back = P.read_text(encoding="utf-8")
    assert marker in back and back.count("严格前缀") >= 1
    print(f"local-env-quirks.md: 行数 {len(t.splitlines())} → {len(back.splitlines())}｜CR="
          f"{P.read_bytes().count(bytes([13]))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""把轮 141 的「起跑前预登记」以 CRLF 追加进 ITERATION_LOG.md（字节级，不翻整份文件行尾）。"""
import pathlib

LOG = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
SRC = pathlib.Path(r"C:\Users\Public\r141_prereg.md")

before = LOG.read_bytes()
assert before.endswith(b"\r\n"), f"末行行尾不是 CRLF：{before[-20:]!r}"
assert "## 轮 141" not in before.decode("utf-8"), "已经追加过了，别追加第二遍"
add = SRC.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
LOG.write_bytes(before + add)
after = LOG.read_bytes()
print(f"追加 {len(add)} 字节｜CRLF={after.count(b'\r\n')}｜裸 LF={after.count(b'\n') - after.count(b'\r\n')}")

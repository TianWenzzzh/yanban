"""修 finalize_r115.py 造成的行尾翻倍：原文每行的 `\\r\\n` 被 replace 成了 `\\r\\r\\n`。

只动行尾、不动内容：`\\r\\r\\n` → `\\r\\n`，新增段本来就是单个 `\\r\\n`，不受影响。
修完必须三件事同时成立：CR==LF、标记恰好一处、git diff 只有新增没有整份重写。
"""
import pathlib
import subprocess
import sys

LOG = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/ITERATION_LOG.md")

old = LOG.read_bytes()
n_bad = old.count(b"\r\r\n")
fixed = old.replace(b"\r\r\n", b"\r\n")
assert fixed.count(b"\r") == fixed.count(b"\n"), (fixed.count(b"\r"), fixed.count(b"\n"))
assert b"\r\r" not in fixed
LOG.write_bytes(fixed)
got = LOG.read_bytes()
t = got.decode("utf-8")
print("修掉翻倍行尾", n_bad, "处｜CR=", got.count(b"\r"), "LF=", got.count(b"\n"),
      "| 实测段次数=", t.count("实测段（g96a + g96b 回来后补写"))
r = subprocess.run(["git", "-C", r"E:/AIC智能体迁移包/code/yanban", "diff", "--numstat",
                    "--", "docs/ITERATION_LOG.md"], capture_output=True, text=True)
print("numstat:", r.stdout.strip())
assert "实测段（g96a + g96b 回来后补写" in t.splitlines()[-40:].__str__(), "新段不在文件尾部附近"
head = subprocess.run(["git", "-C", r"E:/AIC智能体迁移包/code/yanban", "show",
                       "HEAD:docs/ITERATION_LOG.md"], capture_output=True)
# 旧内容必须是新内容的前缀（按 \\r\\n 归一后比）——这才是"只追加、没丢没改"的证明
o = head.stdout.decode("utf-8").replace("\r\n", "\n")
w = t.replace("\r\n", "\n")
assert w.startswith(o), "新文件不再以旧内容开头：有内容被动过，立刻停下"
print("前缀校验通过：旧", len(o), "行 → 新", len(w), "行，纯追加", len(w) - len(o), "行")
sys.exit(0)

"""把 extractor.py 的行尾改回仓库口径（它在 HEAD~1 里是 CRLF，被我上一轮提交成了 LF）。

对照基准必须是 db8901f（我提交之前那个版本），不是 HEAD。
"""
from pathlib import Path
import subprocess

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
REL = "companion/intent/extractor.py"
CRLF = b"\r\n"
LF = b"\n"

base = subprocess.run(["git", "-C", str(REPO), "show", f"db8901f:{REL}"], capture_output=True).stdout
p = REPO / REL
work = p.read_bytes()
print(f"db8901f: CRLF={base.count(CRLF)} 裸LF={base.count(LF) - base.count(CRLF)}")
print(f"工作树  : CRLF={work.count(CRLF)} 裸LF={work.count(LF) - work.count(CRLF)}")

if base.count(CRLF) and base.count(LF) - base.count(CRLF) == 0:
    fixed = work.replace(CRLF, LF).replace(LF, CRLF)
    p.write_bytes(fixed)
    print(f"→ 写成 CRLF：CRLF={fixed.count(CRLF)} 裸LF={fixed.count(LF) - fixed.count(CRLF)}")
    same = fixed.replace(CRLF, LF) == base.replace(CRLF, LF)
    print(f"→ 与 db8901f 归一行尾后逐字节相同？{same}（内容应只差本轮那几行，False 才对）")
else:
    print("→ db8901f 不是纯 CRLF，不动。")

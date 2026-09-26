"""修回我自己弄坏的行尾：变异自检脚本用 LF 回写，而 extractor.py 在仓库里可能是 CRLF。

做法：从 HEAD 取原始 blob 判断行尾，把工作树文件归一到同一行尾，内容一字不动。
"""
import subprocess
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
CRLF = b"\r\n"
LF = b"\n"


def ends(data: bytes) -> str:
    return f"CRLF={data.count(CRLF)} 裸LF={data.count(LF) - data.count(CRLF)}"


def pure_crlf(data: bytes) -> bool:
    return data.count(CRLF) > 0 and data.count(LF) - data.count(CRLF) == 0


def pure_lf(data: bytes) -> bool:
    return data.count(LF) > 0 and data.count(CRLF) == 0


def blob(rel: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{rel}"],
                          capture_output=True).stdout


for rel in ("companion/intent/extractor.py",
            "companion/conversation/dialogue_manager.py",
            "companion/memory/paper_memory.py"):
    h = blob(rel)
    p = REPO / rel
    w = p.read_bytes()
    print(f"{rel}\n  HEAD: {ends(h)}｜工作树: {ends(w)}")
    if pure_crlf(h) and not pure_crlf(w):
        fixed = w.replace(CRLF, LF).replace(LF, CRLF)
        p.write_bytes(fixed)
        print(f"  → 改回 CRLF，现在 {ends(fixed)}")
    elif pure_lf(h) and not pure_lf(w):
        fixed = w.replace(CRLF, LF)
        p.write_bytes(fixed)
        print(f"  → 改回 LF，现在 {ends(fixed)}")
    else:
        print("  → 与 HEAD 行尾口径一致，不动")

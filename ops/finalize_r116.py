"""轮 116：把 g97 的跑批落成证据文件，并当场用行解析器复算一遍（两份读数必须互相咬合）。

不在跑完之前写任何东西：`--dry` 只报还差什么。写盘用 write_bytes + 显式 \\n，
证据文件按惯例是 LF（Windows 的 write_text 会把整份翻成 CRLF）。
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
RAW = ROOT / "输出" / "_scratch" / "g97_n5.txt"
OUT = ROOT / "code" / "yanban" / "docs" / "evidence" / "g97_gate_yield_n50.txt"
PARSER = ROOT / "输出" / "scripts" / "parse_gate_yield_lines.py"
PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"
N_EXPECT = 50    # 探针自报 5 × 5 情景 × 2 = 50 条


def main() -> int:
    text = RAW.read_text(encoding="utf-8", errors="replace")
    lines = re.findall(r"^\[(\d+)\] 长度", text, re.M)
    have_rc = re.search(r"^G97_RC=(\d+)$", text, re.M)
    done = "结论：" in text
    print(f"逐样例行 {len(lines)}／预期 {N_EXPECT}｜收尾行 {done}｜退出码 "
          f"{have_rc.group(1) if have_rc else '（还没写完）'}")
    if len(lines) < N_EXPECT or not done or not have_rc:
        print("还没跑完（或缺收尾行/退出码），不落盘。")
        return 4
    if have_rc.group(1) != "0":
        print(f"❌ 探针自己判 RC={have_rc.group(1)}：这份读数不能当完整跑批用。")
        return 2
    body = text.replace("\r\n", "\n").encode("utf-8")
    OUT.write_bytes(body)
    print(f"已落盘 {OUT.name}（{len(body)} 字节，LF）")
    # 复算：证据文件与行解析器两份读数必须互相咬合。上一版这里印出 RC=1 却查不出来为什么——
    # 因为参数写成了 `python <证据文件>`（把读数当脚本跑了），而且没印 stderr。
    # 规矩：子进程的 stderr 一定要跟着退出码一起印，否则"仪器报错"会退化成"读数凭空消失"。
    r = subprocess.run([str(PY), str(PARSER), str(OUT)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(f"--- 行解析器复算（RC={r.returncode}）---")
    print("\n".join(r.stdout.splitlines()[-14:]) or "（stdout 为空）")
    if r.stderr.strip():
        print("[stderr]", r.stderr.strip()[-400:])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())

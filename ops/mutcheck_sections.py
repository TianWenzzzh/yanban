"""小节名认回 / 不造同名节 / 占位句面向学生——三条新闸门各配一个反向变异。

行尾纪律同 mutcheck_p0：还原一律字节级 write_bytes(raw)，绝不把 LF 写进 CRLF 文件。
判读：每条变异都必须让 pytest 变红；有一条还是绿的，就说明那条测试是假绿灯。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
PY = REPO / ".venv" / "Scripts" / "python.exe"
RP = REPO / "companion" / "conversation" / "report.py"
TESTS = ["tests2/test_report.py"]

MUTATIONS = [
    ("认不回字序打乱的小节名（退回只认子串）", RP,
     "and (s in head or head in s or sorted(head) == sorted(s))",
     "and (s in head or head in s)"),
    ("改名前不看契约名是否已在（可造出两个同名节）", RP,
     "if canon and canon not in have:",
     "if canon:"),
    ("缺节占位句退回内部话术", RP,
     'f"## {s}\\n（这一节这次没有生成出来。点本节标题旁的「重写这节」可以再试一次。）"',
     'f"## {s}\\n（这一节没写出来，需要补）"'),
]


def run_tests() -> tuple[int, str]:
    p = subprocess.run([str(PY), "-m", "pytest", "-q", "--tb=line", *TESTS],
                       cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=300)
    out = (p.stdout or "") + (p.stderr or "")
    last = [ln for ln in out.splitlines() if "passed" in ln or "failed" in ln or "error" in ln]
    return p.returncode, (last[-1] if last else out[-160:])


for name, path, old, new in MUTATIONS:
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if old not in text:
        print(f"❌ 锚点没找到（代码已变，这条变异没测到）：{name}")
        sys.exit(2)
    mutated = text.replace(old, new, 1)
    body = mutated.replace("\n", "\r\n").encode("utf-8") if crlf else mutated.encode("utf-8")
    try:
        path.write_bytes(body)
        ec, line = run_tests()
        print(f"[{name}] pytest rc={ec} → "
              f"{'红（合格）' if ec else '绿（❌ 假绿灯）'}｜{line}")
    finally:
        path.write_bytes(raw)
        assert path.read_bytes() == raw, f"还原失败：{path}"

ec, line = run_tests()
print(f"\n全部还原后复跑：rc={ec}｜{line}")
sys.exit(ec)

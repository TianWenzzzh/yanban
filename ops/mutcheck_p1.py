"""轮 106 P1 负向自检：闸门若不做复算、找料若不认原文，测试必须变红。

行尾纪律同 mutcheck_p0：还原一律字节级 write_bytes(raw)，绝不把 LF 写进 CRLF 文件。
锚点找不到时硬退出 2（旧版 print 跳过 = 这条变异根本没测到，却是假绿）。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
PY = REPO / ".venv" / "Scripts" / "python.exe"
RP = REPO / "companion" / "conversation" / "report.py"
TESTS = ["tests2/test_counter_evidence.py"]

MUTATIONS = [
    ("退回判定形同虚设（改完就收，不再复算）", RP,
     """    if not (cited_ok and sv_new["checked"] >= 2 and sv_new["against"] >= 1
            and cov_new is not None and (cov_old is None or cov_new >= cov_old)):""",
     """    if False and (cited_ok and sv_new["checked"] >= 2 and sv_new["against"] >= 1
            and cov_new is not None and (cov_old is None or cov_new >= cov_old)):"""),
    ("找料不看否定/局限标记（什么句子都当反证）", RP,
     "                if evidence.NEGATION_RE.search(sent):",
     "                if sent:"),
    ("递给模型的不再是原文（只剩一句空话指令）", RP,
     '            f"{hits}\\n"',
     '            "（本处不给原文）\\n"'),
    # 重试的两条变异随 493d6f3 的回撤一起删掉：被 g78 证伪的东西不该留在闸门里，
    # 也不该留在自检清单里当"我们测过"的招牌。
]


def run_tests() -> tuple[int, str]:
    p = subprocess.run([str(PY), "-m", "pytest", "-q", "--tb=no", *TESTS],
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

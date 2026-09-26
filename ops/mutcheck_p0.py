"""轮 106 P0 负向自检：把修改变回旧写法，测试必须变红。

绿灯要有原因。轮 104 的教训是「绿的是函数，不是链路」——所以逐条问：
如果这个修复其实没生效，我的测试会不会照样绿？会的话这条测试不算数。

🔴 行尾纪律：还原一律走字节级 write_bytes(raw)。上一版用 write_text(newline=) 回写，
把仓库里 CRLF 的 extractor.py 悄悄转成了 LF，结果提交里多出一条 462 行的纯行尾噪音。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
PY = REPO / ".venv" / "Scripts" / "python.exe"
DM = REPO / "companion" / "conversation" / "dialogue_manager.py"
PM = REPO / "companion" / "memory" / "paper_memory.py"
EX = REPO / "companion" / "intent" / "extractor.py"
TESTS = ["tests2/test_search_diagnostics.py"]

MUTATIONS = [
    ("删掉检索后的诊断落库调用", DM,
     "    _diagnose(intent, **diag)\n", ""),
    ("删掉反问轮的诊断落库调用", DM,
     """        _diagnose(intent, search_skipped="clarifying",
                  search_confidence=intent.recompute_confidence(),
                  search_missing=intent.missing_fields()[:5])\n""", ""),
    ("save_many 退回谎报传入条数", PM,
     "    conn.commit()\n    return inserted\n", "    conn.commit()\n    return len(papers)\n"),
    ("退回旧规则：user_goal 抽不出来", EX,
     '    (r"还没人做的|没人做过|没被人做|研究空白|创新点|新的?切入点", "找一个还没人做过、又做得动的切入点"),\n', ""),
    ("诊断只写内存不落库", DM,
     "        intent.extra = extra\n        save_intent(intent)\n",
     "        intent.extra = extra\n"),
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
    text = raw.decode("utf-8").replace("\r\n", "\n")          # 锚点统一按 LF 匹配
    if old not in text:
        print(f"跳过（锚点没找到，说明代码已变）：{name}")
        continue
    mutated = text.replace(old, new, 1)
    out_bytes = mutated.replace("\n", "\r\n").encode("utf-8") if crlf else mutated.encode("utf-8")
    try:
        path.write_bytes(out_bytes)
        ec, line = run_tests()
        verdict = "红（合格）" if ec != 0 else "绿（❌ 这条测试是假绿灯）"
        print(f"[{name}] pytest rc={ec} → {verdict}｜{line}")
    finally:
        path.write_bytes(raw)                                  # 字节级还原
        assert path.read_bytes() == raw, f"还原失败：{path}"

ec, line = run_tests()
print(f"\n全部还原后复跑：rc={ec}｜{line}")
sys.exit(ec)

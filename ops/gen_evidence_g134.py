"""把轮 144 供给预检换口径后的三条本机读数原样收进 docs/evidence/。

零模型调用、零检索、不起容器：跑的是 probe_supply_precheck.py 的自检与 --budget 两条只算分母的路径。
"""
from __future__ import annotations

import datetime
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]        # E:\AIC智能体迁移包
OUT = ROOT / "code" / "yanban" / "docs" / "evidence" / "g134_precheck_repoint.txt"
POOL = "code/yanban/docs/evidence/g132_external_questions_pool.json"
PROBE = "输出/scripts/probe_supply_precheck.py"

RUNS = [
    ("自检：抠阈值这根管子会不会咬人（含改名负对照）", [PROBE, "--selfcheck"]),
    ("旧命令行（第 2 位是 MIN_USABLE）必须判红，不许被当成路径静默读", [PROBE, POOL, "16"]),
    ("起跑算术 --budget：同一份外部提问池在 N=70 / 24 / 18 三档上",
     [PROBE, "--budget", POOL, "输出/scripts/probe_plan_ab.py", "70", "24", "18"]),
]


def main() -> int:
    buf = [f"# 轮 144：供给预检 probe_supply_precheck.py 换到与 #25 长跑同一份算术"
           f"（本机 {datetime.date.today()}，零模型调用、零检索）",
           "# 阈值不抄第二份：MIN_USABLE / 两臂带卡率 / POOL_MIN / load_cases / pool_shortfall "
           "都由 ast 从 probe_plan_ab.py 现读，所以下面每段第一行印了闸门字节的 sha256[:12]。",
           "# 这一份是当轮读数记录，不是权威常量；权威在代码里。", ""]
    rc_all = 0
    for title, argv in RUNS:
        p = subprocess.run([sys.executable, *argv], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           env={**os.environ, "PYTHONUTF8": "1"})
        last_rc = p.returncode
        if last_rc not in (0, 2, 3):
            rc_all = 1                      # 非预期退出码 ⇒ 这次收集本身就不作数
        buf += [f"$ {' '.join(argv)}    # 期望 RC∈{{0,2,3}}，实得 RC={last_rc}"]
        body = (p.stdout + (("[stderr] " + p.stderr.strip() + "\n") if p.stderr.strip() else "")).rstrip()
        if "Traceback" in body:
            rc_all = 1
        buf += ["    " + ln for ln in body.splitlines()] + [""]
    OUT.write_bytes(("\r\n".join(buf) + "\r\n").encode("utf-8"))
    print(f"写入 {OUT}（{OUT.stat().st_size} 字节）｜RC_ALL={rc_all}")
    for line in buf[-14:]:
        print(line)
    return rc_all


if __name__ == "__main__":
    sys.exit(main())

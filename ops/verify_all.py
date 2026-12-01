"""统一验收门：一条命令跑完“核心 + 适配层”的必跑项。

用法：
    uv run python ops/verify_all.py            # 快速门：适配层测试 + 合同测试 + 导入冒烟
    uv run python ops/verify_all.py --full     # 追加全量 tests2
    uv run python ops/verify_all.py --drift    # 追加漂移报告（仅提示，不判红）

退出码 0 = 全绿。任何一腿失败立即非 0，并打印是哪一腿。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]


def _run(label: str, cmd: list[str]) -> bool:
    print(f"== {label} ==")
    proc = subprocess.run(cmd, cwd=CORE, text=True)
    ok = proc.returncode == 0
    print(f"== {label}: {'PASS' if ok else 'FAIL'} (rc={proc.returncode}) ==")
    return ok


def main() -> int:
    args = sys.argv[1:]
    results = []
    results.append(_run(
        "适配层+合同测试",
        [sys.executable, "-m", "pytest",
         "tests2/test_agentarts_tools.py", "tests2/test_agentarts_contract.py", "-q"],
    ))
    results.append(_run(
        "导入冒烟",
        [sys.executable, "-c",
         "import leader, agentarts.tools, agentarts.proxy, agentarts.mcp_server; print('import ok')"],
    ))
    if "--full" in args:
        results.append(_run("全量 tests2", [sys.executable, "-m", "pytest", "tests2", "-q"]))
    if "--drift" in args:
        _run("漂移报告(仅提示)", [sys.executable, "ops/drift_report.py"])
    ok = all(results)
    print(f"RESULT | {'PASS' if ok else 'FAIL'} | legs={len(results)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

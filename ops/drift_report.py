"""核心仓与各赛道壳的漂移报告：只读，不改任何文件。

用法：
    uv run python ops/drift_report.py            # 打印差异表
    uv run python ops/drift_report.py --strict   # 有差异时退出码 1（供门禁）

比较范围：核心仓（本仓）全部 .py 文件（排除 ops/、.venv/、__pycache__/），
与每个壳的同相对路径文件做 sha256 对比。壳里多出的文件单列，不做价值判断。
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
WORKSPACE = CORE.parent.parent
SHELLS = {
    "team-repo": WORKSPACE / "code" / "team-repo" / "yanban",
    "aic-finals": WORKSPACE / "code" / "yanban-aic-finals" / "yanban",
    "baseline-r2": WORKSPACE / "code" / "yanban-aic-baseline-r2" / "yanban",
}
SKIP_DIRS = {"ops", ".venv", "__pycache__", ".git", "node_modules"}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def _core_files() -> list[Path]:
    out = []
    for path in CORE.rglob("*.py"):
        rel = path.relative_to(CORE)
        if set(rel.parts) & SKIP_DIRS or path.name.endswith(".bak"):
            continue
        out.append(rel)
    return sorted(out)


def main() -> int:
    strict = "--strict" in sys.argv
    core_files = _core_files()
    total_diff = 0
    for shell_name, shell_root in SHELLS.items():
        same = diff = only_core = only_shell = 0
        diff_lines = []
        shell_all = {p.relative_to(shell_root) for p in shell_root.rglob("*.py")
                     if not (set(p.relative_to(shell_root).parts) & SKIP_DIRS)}
        for rel in core_files:
            core_path = CORE / rel
            shell_path = shell_root / rel
            if not shell_path.exists():
                only_core += 1
                diff_lines.append(f"  only-core  {rel}")
                continue
            if _sha(core_path) == _sha(shell_path):
                same += 1
            else:
                diff += 1
                diff_lines.append(f"  DIFF       {rel}  core={_sha(core_path)} shell={_sha(shell_path)}")
        for rel in sorted(shell_all - set(core_files)):
            only_shell += 1
            diff_lines.append(f"  only-shell {rel}")
        total_diff += diff + only_core + only_shell
        print(f"== {shell_name} ({shell_root}) ==")
        print(f"   same={same} diff={diff} only-core={only_core} only-shell={only_shell}")
        for line in diff_lines[:60]:
            print(line)
        if len(diff_lines) > 60:
            print(f"   ... 其余 {len(diff_lines) - 60} 行省略")
    print(f"TOTAL_DRIFT={total_diff}")
    if strict and total_diff:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

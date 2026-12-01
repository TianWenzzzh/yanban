"""核心仓 → 赛道壳的按文件同步：默认 dry-run，绝不整树覆盖。

用法：
    uv run python ops/sync_core.py --shell aic-finals --files companion/literature/engine.py,agentarts/tools.py
    uv run python ops/sync_core.py --shell aic-finals --files ... --apply
    uv run python ops/sync_core.py --shell aic-finals --files ... --apply --force

规则：
- 只复制 --files 里点名的文件，方向固定 core → shell。
- dry-run 打印两侧 sha 与 git 状态；--apply 才写盘。
- 壳里目标文件若有未提交改动，必须 --force 才允许覆盖（先人工看 diff）。
- 每次 --apply 会在壳根写/更新 CORE_VERSION.json（核心 HEAD、时间、文件清单）。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
WORKSPACE = CORE.parent.parent
SHELLS = {
    "team-repo": WORKSPACE / "code" / "team-repo" / "yanban",
    "aic-finals": WORKSPACE / "code" / "yanban-aic-finals" / "yanban",
    "baseline-r2": WORKSPACE / "code" / "yanban-aic-baseline-r2" / "yanban",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.exists() else "-"


def _git_dirty(repo: Path, rel: str) -> bool:
    out = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain", "--", rel],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    return bool(out)


def _parse_args(argv: list[str]) -> dict:
    opts = {"shell": "", "files": [], "apply": False, "force": False}
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--shell":
            i += 1
            opts["shell"] = argv[i]
        elif arg == "--files":
            i += 1
            opts["files"] = [f for f in argv[i].split(",") if f.strip()]
        elif arg == "--apply":
            opts["apply"] = True
        elif arg == "--force":
            opts["force"] = True
        i += 1
    return opts


def main() -> int:
    opts = _parse_args(sys.argv[1:])
    if opts["shell"] not in SHELLS or not opts["files"]:
        print(__doc__)
        return 2
    shell_root = SHELLS[opts["shell"]]
    if not shell_root.exists():
        print(f"壳不存在：{shell_root}")
        return 2

    core_head = subprocess.run(
        ["git", "-C", str(CORE), "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()

    blocked = []
    for rel in opts["files"]:
        core_path = CORE / rel
        shell_path = shell_root / rel
        if not core_path.exists():
            print(f"SKIP 核心无此文件：{rel}")
            continue
        dirty = _git_dirty(shell_root, rel)
        state = "dirty" if dirty else "clean"
        print(f"{rel}: core={_sha(core_path)} shell={_sha(shell_path)} shell-git={state}")
        if dirty and not opts["force"]:
            blocked.append(rel)
    if blocked:
        print("以下文件在壳里有未提交改动，需 --force 才覆盖：")
        for rel in blocked:
            print(f"  {rel}")
        return 3
    if not opts["apply"]:
        print("DRY-RUN：加 --apply 才写盘")
        return 0

    copied = []
    for rel in opts["files"]:
        core_path = CORE / rel
        shell_path = shell_root / rel
        if not core_path.exists():
            continue
        shell_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(core_path, shell_path)
        copied.append(rel)
    manifest = shell_root / "CORE_VERSION.json"
    data = {
        "core_head": core_head,
        "synced_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": copied,
    }
    manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"APPLIED {len(copied)} 个文件 → {shell_root}（CORE_VERSION.json 已更新）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

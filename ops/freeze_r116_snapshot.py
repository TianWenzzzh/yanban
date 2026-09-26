"""轮 116 冻结两台仪器：f = 产出轮 115 读数的两份（从容器取回），g = 起 g97 之前钉的新一代。

字节级复制用 read_bytes/write_bytes：Windows 下 write_text 会把整份 LF 文件翻成 CRLF，
那等于当场改掉快照字节、让 test_measure_snapshot 变红。
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
SCRATCH = ROOT / "输出" / "_scratch"
WORK = ROOT / "输出" / "scripts"
SNAP = ROOT / "code" / "yanban" / "tools" / "snapshots"

# (快照目录, 目标文件名, 来源路径)
JOBS = [
    ("measure-20260923f", "probe_citation_gap.py", SCRATCH / "probe_citation_gap.py"),
    ("measure-20260923f", "probe_gate_yield_v2.py", SCRATCH / "probe_gate_yield_v2.py"),
    ("measure-20260923g", "probe_gate_yield_v2.py", WORK / "probe_gate_yield_v2.py"),
    ("measure-20260923g", "parse_gate_yield_lines.py", WORK / "parse_gate_yield_lines.py"),
]


def main() -> int:
    for snap, *_ in JOBS:
        (SNAP / snap).mkdir(parents=True, exist_ok=True)
    for snap, name, src in JOBS:
        dst = SNAP / snap / name
        dst.write_bytes(src.read_bytes())
        got = hashlib.sha256(dst.read_bytes()).hexdigest()
        want = hashlib.sha256(src.read_bytes()).hexdigest()
        assert got == want, f"{dst} 复制后哈希变了，停"
        print(f"{snap}/{name}\n  来源 {src}\n  字节 {dst.stat().st_size}　sha256 {got}", flush=True)
    leftovers = sorted(p.name for p in SCRATCH.iterdir() if p.is_file())
    print(f"\n_scratch 现存文件（脚本产物，可清理）：{leftovers}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

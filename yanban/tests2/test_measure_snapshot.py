"""钉住测量仪器快照的字节：`tools/snapshots/measure-20260923/` 是归档，不是第二份工作副本。

为什么要用测试来钉而不是只写一句"别改这里"：同名代码存在两份时，最早坏掉的是"哪一份产出了这个数"。
快照目录里任何字节变动都会让 `docs/evidence/g87…g89` 的可复现性变成口头承诺。
要更新仪器就改迁移包 `输出/scripts/` 的工作副本，然后**新建一个日期目录**放新快照（本测试不动）。
"""
from __future__ import annotations

import hashlib
import pathlib

SNAP = pathlib.Path(__file__).resolve().parents[1] / "tools" / "snapshots" / "measure-20260923"

# sha256 ← 2026-09-23 轮 112 冻结当场打印所得，不是凭记忆写的
PINNED = {
    "verify_title_claims.py":
        "fa54317f7044757928f41178a4aa4a3a1ad6a1a55c96faa9b5c53bf3ae05ded1",
    "probe_critique_depth.py":
        "693902fb1b617d2792cffec1d0d655c1358de10846afe45032712c3491c85cf6",
    "probe_counterev_position.py":
        "9d126821fa0f9f66c0e4596f902201bb9d08b59499f53b582ef551a386ba1d57",
}


def test_snapshot_dir_also_carries_a_readme_naming_the_hashes():
    text = (SNAP / "README.md").read_text(encoding="utf-8")
    for name, digest in PINNED.items():
        assert digest in text, f"README 里的 {name} 哈希与钉住的值不一致（两处一旦分开就没人知道信哪个）"


def test_frozen_instruments_are_byte_identical():
    for name, digest in PINNED.items():
        path = SNAP / name
        assert path.is_file(), f"快照缺文件 {name}：读数 g87—g89 将无法复现"
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        assert got == digest, f"{name} 被改过，快照已不再是产出这些数的那一份\n  期望 {digest}\n  实际 {got}"

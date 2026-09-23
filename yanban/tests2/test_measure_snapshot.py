"""钉住测量仪器快照的字节：`tools/snapshots/measure-20260923/` 是归档，不是第二份工作副本。

为什么要用测试来钉而不是只写一句"别改这里"：同名代码存在两份时，最早坏掉的是"哪一份产出了这个数"。
快照目录里任何字节变动都会让 `docs/evidence/g87…g89` 的可复现性变成口头承诺。
要更新仪器就改迁移包 `输出/scripts/` 的工作副本，然后**新建一个日期目录**放新快照（本测试不动）。
"""
from __future__ import annotations

import hashlib
import pathlib

SNAPSHOTS = pathlib.Path(__file__).resolve().parents[1] / "tools" / "snapshots"

# sha256 ← 冻结当场打印所得（measure-20260923 = 轮 112，measure-20260923b = 轮 113），不是凭记忆写的
PINNED = {
    "measure-20260923": {
        "verify_title_claims.py":
            "fa54317f7044757928f41178a4aa4a3a1ad6a1a55c96faa9b5c53bf3ae05ded1",
        "probe_critique_depth.py":
            "693902fb1b617d2792cffec1d0d655c1358de10846afe45032712c3491c85cf6",
        "probe_counterev_position.py":
            "9d126821fa0f9f66c0e4596f902201bb9d08b59499f53b582ef551a386ba1d57",
    },
    "measure-20260923b": {
        "probe_counterev_supply.py":
            "2f135b2f934de8e35c2e2257ec779e26f26e1f339a05b562756467f91b335977",
    },
    "measure-20260923c": {
        "probe_counterev_supply.py":
            "e0fc4a1f8529704abca72633af7bb0108abc09d93c13d6418a3a429741f72336",
    },
    # d 这一份是从**容器里**取回的：跑完之后工作副本又改过，复制工作副本就等于钉住一份从没跑过的代码
    "measure-20260923d": {
        "probe_gate_yield_v2.py":
            "c197a37415e3e866fa38e762aaec3df448b960ff4fae2636093e52c4a1d6d689",
    },
    # e 冻结在**跑 g96 之前**：它是轮 115 那条预登记判据（有卡零引用 33%）的出处，
    # 判据一旦写死，产出它的仪器就不许再动，否则"基线"会变成跟着读数走的东西
    "measure-20260923e": {
        "probe_cite_density_baseline.py":
            "615682e7a36be8b3d5da3c40d9f74ac437dc50dafac14f1513ab882f3a78bf32",
    },
}


def test_snapshot_dir_also_carries_a_readme_naming_the_hashes():
    for snap, files in PINNED.items():
        text = (SNAPSHOTS / snap / "README.md").read_text(encoding="utf-8")
        for name, digest in files.items():
            assert digest in text, f"{snap}/README 里的 {name} 哈希与钉住的值不一致（两处一旦分开就没人知道信哪个）"


def test_frozen_instruments_are_byte_identical():
    for snap, files in PINNED.items():
        for name, digest in files.items():
            path = SNAPSHOTS / snap / name
            assert path.is_file(), f"快照缺文件 {snap}/{name}：已归档读数的将无法复现"
            got = hashlib.sha256(path.read_bytes()).hexdigest()
            assert got == digest, \
                f"{snap}/{name} 被改过，快照已不再是产出那些数的那一份\n  期望 {digest}\n  实际 {got}"

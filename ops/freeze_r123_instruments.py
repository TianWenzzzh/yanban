"""轮 123/124 冻结：把产出 g105 读数的仪器与守卫按字节冻进仓，并打印 sha。

规矩（轮 114 起立的）：**产出读数的仪器必须按日期冻结**，否则 `docs/evidence/g105…` 里那些
「判据 9/9、变异 4/4」的可复现性就是口头承诺——同名代码存在两份时，最早坏掉的是「哪一份产出了这个数」。
本次冻结的是**跑过 g105 的那份工作副本字节**（拷完之后不再改；要改就新建下一日期目录）。
"""
from __future__ import annotations

import hashlib
import pathlib
import shutil
import sys

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
            if (p / "code" / "yanban" / "tools").is_dir())
SRC = ROOT / "输出" / "scripts"
DST = ROOT / "code" / "yanban" / "tools" / "snapshots" / "measure-20260924l"

FILES = ["pairwise_note.py", "guard_pairwise_readers.py", "exp_tie_convention.py",
         "read_lcarm.py", "analyze_blind_pairs.py", "lc_winrate.py",
         "probe_citation_effect.py"]

README = """# measure-20260924l —— 轮 123/124：配对读数脚本的三种态护栏

产出证据：`docs/evidence/g105_pairwise_reader_guard.txt`（判据 9/9、变异 4/4、g59 回归六数逐字未变）。
现场：`输出/scripts/` 工作副本，2026-09-24 07:1x 跑完 `guard_pairwise_readers.py`（RC=0）之后按字节拷进来。

- `pairwise_note.py` 是四台读数脚本共用的「部分样本」判断（轮 124 抽出来的）。
  **它的变异只能就地改，不能用 `_mut_` 副本** —— 调用方按名字 import，副本无效＝假绿。
- `exp_tie_convention.py` 的读数是一条**负结果**：11 份真实转储 143 局里平局 0、未判 0 ⇒
  四种分母取法同数，"统一口径"不立项。冻它是为了将来有人再提"统一"时能重跑同一把尺。
- 四台读数脚本（`read_lcarm` / `analyze_blind_pairs` / `lc_winrate` / `probe_citation_effect`）
  现在都走 `partial_note`；A4 顺带量到一个事实：**g59 本身就是 35/36 的部分样本**
  （18+17 行装在名为 n36 的文件里），日志引用它时历来按整份读。
"""


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


README_TAIL = """
## 冻结字节清单（当场算，与 tests2/test_measure_snapshot.py 的 PINNED 同源）

`test_snapshot_dir_also_carries_a_readme_naming_the_hashes` 要求 README 自己点名哈希——
这份表由脚本运行时写出，不手抄。

| 文件 | sha256 |
| --- | --- |
"""


def main() -> int:
    if DST.exists():
        print(f"快照目录已存在 ⇒ 不许就地重冻：{DST}")
        return 2
    DST.mkdir(parents=True)
    missing = [f for f in FILES if not (SRC / f).is_file()]
    if missing:
        print(f"缺文件 {missing} ⇒ 不建半份快照")
        DST.rmdir()
        return 2
    for f in FILES:
        shutil.copyfile(SRC / f, DST / f)
        print(f"{f:<28} {sha(DST / f)}")
    table = "".join(f"| `{f}` | `{sha(DST / f)}` |\n" for f in FILES)
    (DST / "README.md").write_bytes((README + README_TAIL + table).encode("utf-8"))
    print(f"README.md{'':<19} {sha(DST / 'README.md')}")
    # README 里的表必须与 PINNED 将要登记的字节一致：这里再独立算一遍并逐行回读核对
    back = (DST / "README.md").read_text(encoding="utf-8")
    mismatch = [f for f in FILES if sha(DST / f) not in back]
    # 双向核对：拷进来的字节必须与工作副本逐字节相同（不是"看起来一样"）
    diff = [f for f in FILES if (SRC / f).read_bytes() != (DST / f).read_bytes()]
    print("判读：" + ("字节一致且 README 逐个点名了 sha。" if not diff and not mismatch
                    else f"❌ 与工作副本不一致：{diff}｜README 缺 sha：{mismatch}"))
    return 1 if (diff or mismatch) else 0


if __name__ == "__main__":
    sys.exit(main())

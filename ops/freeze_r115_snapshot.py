"""冻结轮 115 的判据仪器：字节级复制工作副本 → tools/snapshots/measure-20260923e/，并打印 sha256。

只复制、不改写：快照的意义就是「产出那个数的那一份」，翻行尾就已经不是那一份了。
"""
import hashlib
import pathlib
import shutil
import sys

SRC = pathlib.Path(r"E:/AIC智能体迁移包/输出/scripts/probe_cite_density_baseline.py")
DST = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/tools/snapshots/measure-20260923e")

README = """# measure-20260923e（轮 115）

- `probe_cite_density_baseline.py` sha256 = {digest}

## 这一台答什么问题

「该挂来源却一处没挂」——g92 那把尺（`probe_citation_gap.py`）的分子只数**已经挂了角标的句子**，
它答不了"没挂"。这一台按产品同一套口径（`[n]` / `【n】` / `《论文》`）数零引用回复，
并且**把分母拆成"全部回复"与"当轮论文卡非空"**：不拆开，池子为空会被算成模型偷懒。

## 它产出的数（预登记的基线就是这两行）

- 全部回复 n=10：零引用 6 = 60%，平均带角标句 1.00 条/回复
- 有论文卡 n=6：零引用 2 = **33%**，平均 1.67 条/回复 ← 闸门 `no_citation` 的靶子

⚠️ 同一个脚本里两个口径并存，别读串：`零引用` 用宽口径（含《》，与闸门一致），
`逐条`/`平均` 是窄口径（只数句末 `[n]`）。所以「零引用 2」与「逐条里有 3 个 0」不矛盾。

## 跑法

    PYTHONUTF8=1 python tools/snapshots/measure-20260923e/probe_cite_density_baseline.py <fixture.json>

不带参数时读 `docs/evidence/g92_citegap_fixture.json`（离线重放，不烧云端）。
g96 之后指向新夹具复跑，前后同一台仪器才叫对照。
"""


def main() -> int:
    DST.mkdir(parents=True, exist_ok=True)
    data = SRC.read_bytes()
    out = DST / SRC.name
    shutil.copyfile(SRC, out)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    assert out.read_bytes() == data, "复制前后字节不一致"
    readme = DST / "README.md"
    readme.write_text(README.format(digest=digest), encoding="utf-8", newline="\n")
    print("源", len(data), "字节 → 快照", out.read_bytes() == data)
    print("sha256 =", digest)
    print("README CR=", readme.read_bytes().count(b"\r"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

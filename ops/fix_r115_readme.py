"""改正 measure-20260923e/README.md 的「跑法」一节：快照里那份的默认夹具路径按工作副本深度算，指不到仓库。"""
import pathlib
import sys

P = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/tools/snapshots/measure-20260923e/README.md")

OLD = """## 跑法

    PYTHONUTF8=1 python tools/snapshots/measure-20260923e/probe_cite_density_baseline.py <fixture.json>

不带参数时读 `docs/evidence/g92_citegap_fixture.json`（离线重放，不烧云端）。
g96 之后指向新夹具复跑，前后同一台仪器才叫对照。
"""

NEW = """## 跑法（**必须显式给夹具路径**）

    PYTHONUTF8=1 python tools/snapshots/measure-20260923e/probe_cite_density_baseline.py \\
        docs/evidence/g92_citegap_fixture.json

脚本里"不带参数就读 g92 夹具"那条默认值是按**工作副本**的深度算的
（`输出/scripts/x.py` → `parents[2]` = 迁移包根）。挪进 `tools/snapshots/<日期>/` 后深度变了，
它会把默认值拼成 `yanban/tools/code/yanban/docs/evidence/...`，然后印 `缺夹具` 并以 RC=2 退出
（实测：不带参数 RC=2；带夹具路径 RC=0 且读数与下面两条一致）。
快照字节是钉住的，所以这里修的是说明，不动脚本。
g96 之后指向新夹具复跑，前后同一台仪器才叫对照。
"""


def main() -> int:
    s = P.read_text(encoding="utf-8")
    assert s.count(OLD) == 1, f"锚点命中 {s.count(OLD)} 次，不是一处就不改"
    P.write_text(s.replace(OLD, NEW, 1), encoding="utf-8", newline="\n")
    back = P.read_bytes()
    txt = back.decode("utf-8")
    print("CR=", back.count(b"\r"), "| 新锚点在:", "必须显式给夹具路径" in txt)
    assert "615682e7a36be8b3d5da3c40d9f74ac437dc50dafac14f1513ab882f3a78bf32" in txt, "哈希被改掉了"
    return 0


if __name__ == "__main__":
    sys.exit(main())

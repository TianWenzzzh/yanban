"""轮 152 落档：跑两场（正常 + Z0 植入负控制）→ 当场捕获 stdout 写证据 → 冻结仪器字节并生成 sha 表。

沿用轮 145 的规矩：证据正文是**当场捕获的输出**，不是事后敲的字；两场期望在跑前写死，
任一不满足就整段落空（RC=2），不产出"看起来有证据"的文件。本机仪器没有容器份可比，
所以走这条本地冻结路（`freeze_instruments.py` 那台是从容器 /tmp 取字节的）。
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import subprocess
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
ROOT = MIG / "code" / "yanban"
WORK = MIG / "输出" / "scripts" / "probe_topic_capture_corpus.py"
EVID = ROOT / "docs" / "evidence" / "g148_topic_capture_corpus_local.txt"
SNAP = ROOT / "tools" / "snapshots" / "measure-20260925o"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run(args: list[str]) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    r = subprocess.run([str(VENV_PY), str(WORK), *args], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(ROOT), env=env, timeout=600)
    return r.returncode, r.stdout.replace("\r\n", "\n")


def main() -> int:
    rc_ok, out_ok = run([])
    rc_pl, out_pl = run(["--plant-net"])
    print(f"两场退出码：正常={rc_ok} 植入={rc_pl}")

    bad = []
    if rc_ok != 0 or "判读：通过（RC=0）" not in out_ok:
        bad.append(f"正常场：期望 RC=0 且打印通过判定，实得 RC={rc_ok}")
    if "Z0 只读自证：模型调用计数 0" not in out_ok:
        bad.append("正常场：Z0 判定行没打印 ⇒ 计数桩没接上，「零模型调用」这句话不作数")
    if rc_pl != 2 or "判读：Z0 破" not in out_pl:
        bad.append(f"植入场（负控制）：期望 RC=2 且红在 Z0，实得 RC={rc_pl}")
    if bad:
        for b in bad:
            print("判读：" + b + " ⇒ 不落盘（RC=2）")
        return 2

    header = (
        "# 轮 152：capture_topic 规则模板的覆盖/纯度对照 + 候选模板代价表（本机跑，零模型调用——"
        "这一句由 Z0 计数桩盯着，植入场见文末）\n"
        "# 命令：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe ../../输出/scripts/probe_topic_capture_corpus.py\n"
        "#   植入场：同一条命令加 --plant-net（期望红在 Z0、RC=2）\n"
        "# 对照「改动前」取 git rev 81988dff（轮 150 收尾时的 HEAD = 轮 151/152 任何改动之前）的 extractor.py 字节 exec，\n"
        "#   不重写公式；基线 rev 冻结在仪器里而不是取 HEAD——轮 151 一提交，HEAD 那份就含新正则了。\n"
        "# 夹具句集单一源 tests2/fixtures_topic_corpus.py（16 正 / 24 负），仪器与回归读同一份。\n"
        "#\n"
    )
    body = (
        f"\n===== ① 正常场（RC={rc_ok}）=====\n{out_ok}"
        f"\n===== ② 植入负控制 --plant-net（期望红在 Z0，RC={rc_pl}）=====\n{out_pl}"
    )
    EVID.write_bytes((header + body).encode("utf-8"))
    print(f"证据落盘 {EVID.name}｜{EVID.stat().st_size} bytes")

    raw = WORK.read_bytes()
    SNAP.mkdir(parents=True, exist_ok=True)
    (SNAP / WORK.name).write_bytes(raw)
    if (SNAP / WORK.name).read_bytes() != raw:
        print("判读：冻结落盘字节与工作副本不一致 ⇒ 不写 README（RC=2）")
        return 2
    readme = (
        "轮 152 的模板量具：`capture_topic` 规则通道对构造句集的覆盖率/纯度，加上**候选模板代价表**"
        "（零模型调用，由 Z0 计数桩 + `--plant-net` 植入场自证）。\n"
        "读数见 `docs/evidence/g148_topic_capture_corpus_local.txt`（**权威值是那份文件里的输出，下面只是本场历史读数**）："
        "相对基线 rev 81988dff，"
        "覆盖 4/16 → 14/16、负例误捕 0/24 → 0/24、带壳 0 条、未申报漏网 0 条；"
        "两条正例按申报天花板判给 `llm_topic`（回归里 xfail(strict)）。"
        "T6 代价表：采纳 C3「讲 X 的文章」，否决 C1「(在)做 X$」（买 1 条天花板句赔 3 条负例误捕 + 真实池 7 处新增抓取，"
        "其中 '项目了'/'烂了'/'大实验'/'过的空白点' 是残渣）与 C2「熟悉(一下)?X」（买 1 条赔 2 条误捕）。\n\n"
        "钉字节的理由：这几条数撑起「轮 151 那 3 条漏网该怎么处置」的决策；判据 T0–T6 与 Z0 任一改动，"
        "读数就复现不出来。代价的数**只在这台仪器与这份证据里**，产品注释与夹具理由都只指命令、不抄数。\n\n"
        "本机仪器没有容器份可比；🔴 快照里的副本**不能在原位复跑**（`ROOT` 由自身路径深度算），复跑用 `输出/scripts/` 那份。\n\n"
        f"| 文件 | sha256 |\n| --- | --- |\n| `{WORK.name}` | `{sha(raw)}` |\n"
    )
    (SNAP / "README.md").write_bytes(readme.encode("utf-8"))
    print(f"冻结完成 {SNAP.name}｜文件={sorted(p.name for p in SNAP.iterdir())}｜sha={sha(raw)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

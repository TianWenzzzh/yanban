"""一条命令跑完「起长跑之前该做的离线核对」。

为什么要有：轮 116/117 每轮都手工跑同一串（自检 → 变异 → 还原器离线测试 → 取回判据离线测试 → G1），
第二轮还这么跑就是浪费（记忆里的规矩：**每轮手工做的核对，第二轮就做成一条命令**）。
另外补了一条 `py_compile` 扫全部测量脚本 —— 轮 117 我用 Edit 改文件时把两行粘成了一行
（`keys = ...pre = collections.Counter()`），那是一次语法错误，只有"编译一遍"能稳定拦住，
跑自检反而拦不住（自检只覆盖它经过的那些文件）。

用法：
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/pre_run_checks.py          # 只跑离线
    ... pre_run_checks.py --g1 --drift                                                        # 加回归门与云端巡检
退出码：0=全绿；1=有核对不过；2=仪器缺文件（别把"跑不了"读成"过了"）。
"""
from __future__ import annotations

import os
import pathlib
import py_compile
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "输出" / "scripts"
YANBAN = ROOT / "code" / "yanban"
PY = YANBAN / ".venv" / "Scripts" / "python.exe"

# (名字, 命令, 期望 RC)；命令都用绝对路径，因为 bash 的 cwd 每条命令都会重置
OFFLINE = [
    ("gate_yield 自检（手算样例，项数以脚本自印为准）",
     [str(PY), str(SCRIPTS / "probe_gate_yield_v2.py"), "--selfcheck"], 0),
    ("自检的变异测试（改坏必须红）",
     [str(PY), str(SCRIPTS / "mutate_tier_selfcheck.py")], 0),
    ("还原器对账离线测试（含反例）",
     [str(PY), str(SCRIPTS / "test_parse_tier_offline.py")], 0),
    ("g98 判分器离线测试（作废/未测/收窄/回退/先修各一条，条数由脚本自印）",
     [str(PY), str(SCRIPTS / "test_judge_g98_offline.py")], 0),
    ("取回判据离线测试（边车/JSON 分档）",
     [str(PY), str(SCRIPTS / "test_fetch_verdict_offline.py")], 0),
]


def run(cmd: list[str], label: str, want: int) -> int:
    env = {**os.environ, "PYTHONUTF8": "1", "LLM_MOCK": "1"}
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=str(YANBAN), env=env)
    out = (r.stdout + r.stderr).strip().splitlines()
    tail = out[-1][:150] if out else "（无输出）"
    ok = r.returncode == want
    print(f"{'✅' if ok else '❌'} {label}｜RC={r.returncode}（要求 {want}）｜{tail}")
    return not ok


def compile_sweep() -> int:
    """把所有测量脚本编译一遍。语法错误只会在此处暴露，运行期不一定走到那一行。"""
    import tempfile
    tmp = pathlib.Path(tempfile.gettempdir())
    bad = []
    for p in sorted(SCRIPTS.glob("*.py")):
        try:
            # cfile 指到 TEMP：默认会在 输出/scripts 里落下 .pyc（同目录的 __pycache__ 除外），
            # 那等于为了体检把垃圾撒进被检查的目录。
            py_compile.compile(str(p), cfile=str(tmp / (p.stem + ".check.pyc")), doraise=True)
        except Exception as e:      # noqa: BLE001 — 报出来就行，别区分错误类型
            bad.append(f"{p.name}: {str(e)[:120]}")
    print(f"{'✅' if not bad else '❌'} py_compile 扫 输出/scripts/*.py"
          f"｜{len(list(SCRIPTS.glob('*.py')))} 个文件，{len(bad)} 个不过")
    for b in bad:
        print("   " + b)
    return len(bad) > 0


def main() -> int:
    if not PY.is_file():
        print(f"仪器不工作：找不到 {PY}")
        return 2
    missing = [c[1][1] for c in OFFLINE if not pathlib.Path(c[1][1]).is_file()]
    if missing:
        print(f"仪器不工作：这些核对脚本不存在 → {missing}")
        return 2
    bad = compile_sweep()
    for label, cmd, want in OFFLINE:
        bad |= run(cmd, label, want)
    if "--g1" in sys.argv:
        bad |= run([str(PY), "-m", "pytest", "-q"], "G1 回归门", 0)
    if "--drift" in sys.argv:
        uv = ["uv", "run", "--no-project", "--with", "paramiko", str(PY),
              str(SCRIPTS / "check_cloud_drift.py")]
        bad |= run(uv, "云端漂移巡检（0=一致，3=漂移）", 0)
    print("判读：" + ("全部通过 ⇒ 可以起长跑。" if not bad else
                     "有核对不过 ⇒ 先修仪器，别烧模型调用。"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

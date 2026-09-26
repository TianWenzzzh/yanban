"""轮 153 落档：跑三场（本机负控 / 线上正常 / 线上植入）→ 用**当场捕获的 stdout** 写证据。

正文不是我事后敲的字：每场都是 subprocess 真跑一遍、把 stdout 原样贴进来，退出码一起留下。
三场的期望在跑前写死，任何一条不满足就整段落空（RC=2）——不产出「看起来有证据」的文件。

  L1 本机负控：放行线被抄第二遍 / meta 的线被钉成字面量 ⇒ 必须各红在正确的测试上；
     正对照（只改常量）⇒ 必须全绿，且要先自证运行时真的读到了被改过的常量（同长度植入会被 .pyc 骗过）。
  L2 线上正常场：sha 认路 + 13 条判定全过 + 零模型调用 + DB 未变。
  L3 线上植入场：--plant-net 必须红在 Z 且 RC=2（否则 L2 那句「零调用」没人盯着）。
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
ROOT = MIG / "code" / "yanban"
EVID = ROOT / "docs" / "evidence" / "g152_meta_progress_ui.txt"
PROBE = MIG / "输出" / "scripts" / "probe_deployed_meta.py"
RUNNER = MIG / "输出" / "scripts" / "run_cloud_probe.py"
NEGCTL = MIG / "输出" / "scripts" / "negctl_progress_meta.py"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
SHAS = {"dm": "372b39f53511ae92a64212d47846dd9dd7877c74bec74428fee4f92f95eb73b2",
        "clar": "a391670db346b5f1c89d91dc85fb7a29bacdd60bca963414323948d6e5d56db4",
        "ia": "7f9dfde00a056a8f7c5188f0fe55cc57498208601379b68394ae1881fb1a27be"}


def run(cmd: list[str]) -> tuple[int, str]:
    import os
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["MSYS_NO_PATHCONV"] = "1"
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       cwd=str(MIG), env=env, timeout=900)
    out = (r.stdout or "").replace("\r\n", "\n")
    err = (r.stderr or "").replace("\r\n", "\n").strip()
    return r.returncode, out + (f"\n[stderr] {err[-400:]}" if err else "")


def cloud(extra: list[str]) -> list[str]:
    args = ["uv", "run", "--no-project", "--python", "3.12", "--with", "paramiko", str(RUNNER), str(PROBE)]
    for k, v in SHAS.items():
        args += [f"--expect-sha-{k}", v]
    return args + extra


def main() -> int:
    rc1, out1 = run([str(VENV_PY), str(NEGCTL)])
    rc2, out2 = run(cloud([]))
    rc3, out3 = run(cloud(["--plant-net"]))
    print(f"三场退出码：负控={rc1} 线上={rc2} 线上植入={rc3}")

    bad = []
    if rc1 != 0 or "两条植入各红在正确的测试上" not in out1:
        bad.append(f"L1 负控场：期望 RC=0 且打印「两条植入各红在正确的测试上」，实得 RC={rc1}")
    if rc2 != 0 or "条判定全过" not in out2:
        bad.append(f"L2 线上场：期望 RC=0 且打印判定全过，实得 RC={rc2}")
    if rc3 != 2 or "❌ Z 零模型调用" not in out3:
        bad.append(f"L3 线上植入场：期望 RC=2 且红在 Z，实得 RC={rc3}")
    if bad:
        for b in bad:
            print("判读：" + b + " ⇒ 不落盘（RC=2）")
        return 2

    header = (
        "# 轮 153：右栏进度卡要的字段在线上那份函数里成立——本机零模型调用、线上零模型调用、零写库\n"
        "# 为什么线上还要再量一遍：本机 pytest 全绿只证明工作树的逻辑对；卡片显示的是**容器里那份代码**发回来的字段。\n"
        "#   轮 144 的教训：部署回执 + 逐文件一致曾一起为一份没上线的修复背书 ⇒ 先比 sha，再直接调线上那份函数。\n"
        "# 命令（三条，逐字）：\n"
        f"#   L1 {VENV_PY} {NEGCTL}\n"
        f"#   L2 uv run --no-project --python 3.12 --with paramiko {RUNNER} {PROBE} "
        + " ".join(f"--expect-sha-{k} {v}" for k, v in SHAS.items()) + "\n"
        "#   L3 同 L2 末尾加 --plant-net（植入开关必须走 argv：轮 150 实测本地环境变量不跟进 docker exec，那次是假绿）\n"
        "#\n"
        "# 🔴 本轮当场修掉的仪器缺陷（记在这里，别只留在注释里）：负控脚本首跑的正对照**什么都没测**——\n"
        "#   它把 `SEARCH_THRESHOLD = 0.52` 换成 `0.47`，字节长度一模一样，`.pyc` 的校验键是（源文件 mtime 秒, 长度），\n"
        "#   同一秒内植入与还原都不足以让它失效。症状后来在运行时暴露：文件里写着 0.52、`cl.SEARCH_THRESHOLD` 读出 0.47，\n"
        "#   连本机 SSE 读数都被带偏（那句 0.546 的置信度被判成放行并给出 2 篇，实际线上放行线是 0.57、不放行）。\n"
        "#   修法：每次植入/还原后删 `companion/**/*.pyc`，并在正对照里先断言运行时读到的就是被改过的值（L1 里那行\n"
        "#   「运行时读到的常量: 0.47」）。P1/P2 是多行替换、长度变了，所以那两场从头到尾都是真的。\n"
        "#\n"
    )
    body = (
        f"\n===== ① 本机负控（期望两条植入各红在正确测试、正对照全绿，RC={rc1}）=====\n{out1}"
        f"\n===== ② 线上正常场（期望 13 条判定全过、零模型调用、DB 未变，RC={rc2}）=====\n{out2}"
        f"\n===== ③ 线上植入场 PROBE --plant-net（期望红在 Z、RC={rc3}）=====\n{out3}"
    )
    EVID.write_bytes((header + body).encode("utf-8"))
    print(f"证据落盘 {EVID.name}｜{EVID.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())

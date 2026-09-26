"""部署后一条命令：先确认「线上跑的就是这份」，再跑口径差巡检；两步都是只读、零模型调用。

为什么要有它（任务 #24）：轮 118 量出的那条 0（线上 0/258）只否证"过去白烧过"，
所以正确用法是每次部署后重跑一次；而这种核对**只在想起来的那一轮成立**——
过去几轮我都是手工敲 `check_cloud_drift.py`，第二次就该做成一条命令。

顺序是故意的：漂移未清零之前跑巡检，读的是"上一个 build 的产物"，
那种绿比没跑更糟（它会被读成"新 build 也没口径差"）。

还有一道并发护栏：**有探针在跑就不起跑**。轮 119 现场——A/B 正在写报告库时，
只读巡检若同时扫 vault，分母就成了移动靶；而"探针不得与被测写入重叠"是记在案的规矩。

跑法：
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/post_deploy_checks.py
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/post_deploy_checks.py --selfcheck
退出码：0 两步都过｜3 巡检分母不足（未测，**不是通过**）｜4 线上与本地有漂移｜2 护栏拦住／仪器不工作。
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UV = ["uv", "run", "--no-project", "--with", "paramiko", "python"]


def sh(cmd: list[str]) -> tuple[int, str]:
    env = {**os.environ, "PYTHONUTF8": "1", "MSYS_NO_PATHCONV": "1"}
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=ROOT, env=env)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def busy(output: str) -> int:
    """probe_ps_check 自己印「探针进程：N 个」；读不到就当作"不知道"⇒ 按被拦住处理（不放行）。"""
    m = re.search(r"探针进程：(\d+) 个", output)
    return -1 if m is None else int(m.group(1))


def verdict(steps: list[tuple[str, str]]) -> tuple[int, str]:
    """steps 是 (名字, 状态)；状态 ∈ ok/blocked/unmeasured/drift。总退出码取最坏，并说清坏在哪一步。"""
    bad = [(n, s) for n, s in steps if s != "ok"]
    if not bad:
        return 0, "判读：部署后两步都过（逐文件一致 ⇒ 跑的就是这份；口径差巡检未见新对象）。"
    worst = max(bad, key=lambda ns: _rank(ns[1]))
    return _code(worst[1]), ("判读：" + f"「{worst[0]}」判 {worst[1]}（不是通过）"
                             + "".join(f"｜{n}→{_code(s)}" for n, s in bad))


_CODE = {"ok": 0, "unmeasured": 3, "drift": 4, "blocked": 2}
_RANK = {"ok": 0, "unmeasured": 1, "drift": 2, "blocked": 3}


def _code(s: str) -> int:
    return _CODE[s]


def _rank(s: str) -> int:
    return _RANK[s]


def selfcheck() -> int:
    ch = []

    def chk(name, ok, note=""):
        ch.append((name, bool(ok), note))

    rc, msg = verdict([("drift", "ok"), ("gap", "ok")])
    chk("A 两步都过 ⇒ RC=0", rc == 0 and "都过" in msg, f"RC={rc}")
    rc, msg = verdict([("drift", "ok"), ("gap", "unmeasured")])
    chk("B 分母不足 ⇒ RC=3 且写明不是通过", rc == 3 and "unmeasured" in msg, f"RC={rc}")
    rc, msg = verdict([("drift", "drift"), ("gap", "unmeasured")])
    chk("C 漂移 + 未测 ⇒ 取更坏的那个（RC=4）", rc == 4 and "drift" in msg, f"RC={rc}")
    rc, msg = verdict([("并发", "blocked"), ("gap", "ok")])
    chk("D 护栏拦住 ⇒ RC=2，且红在该拦的那一步", rc == 2 and "「并发」" in msg, f"RC={rc}")
    chk("E busy() 解析得对", busy("进度 x\n探针进程：2 个\n") == 2 and busy("没这行") == -1, "")
    chk("F 解析不到就按拦住算（不许默认放行）", busy("没这行") == -1, "")
    bad = [n for n, ok, _ in ch if not ok]
    for n, ok, note in ch:
        print(f"[自检 {n}] {'✅' if ok else '❌'}　{note}")
    print(f"判读：{len(ch) - len(bad)}/{len(ch)} 项通过" + ("" if not bad else f"｜❌ 红在 {bad}"))
    return 1 if bad else 0


def main() -> int:
    if "--selfcheck" in sys.argv:
        return selfcheck()
    steps: list[tuple[str, str]] = []
    print("---- 0) 并发护栏：容器里还有探针在跑就不起跑 ----")
    rc, out = sh(UV + [os.path.join("输出", "scripts", "run_cloud_probe.py"),
                       os.path.join("输出", "scripts", "probe_ps_check.py")])
    print(out.rstrip()[-900:])
    n = busy(out)
    if n != 0:
        print(f"判读：{'读不到容器进程数（多半没跑进容器／远端脚本报错）' if n < 0 else f'容器里还有 {n} 个探针在跑'}"
              " ⇒ 拒绝起跑：与在跑的探针重叠会让分母变成移动靶（RC=2）")
        return 2
    steps.append(("并发", "ok"))
    print("---- 1) 线上跑的是哪一份（逐文件 sha 对账）----")
    rc, out = sh(UV + [os.path.join("输出", "scripts", "check_cloud_drift.py")])
    print(out.rstrip()[-700:])
    if rc == 0:
        steps.append(("drift", "ok"))
    elif rc == 3:
        steps.append(("drift", "drift"))
        print("判读：有漂移 ⇒ 先修部署，再谈巡检（现在扫到的是旧 build 的产物）")
        print(verdict(steps)[1])
        return _code("drift")
    else:
        steps.append(("drift", "blocked"))
        print(verdict(steps)[1])
        return _code("blocked")
    print("---- 2) 两把尺口径差巡检（只读、零模型调用）----")
    rc, out = sh(UV + [os.path.join("输出", "scripts", "run_cloud_probe.py"),
                       os.path.join("输出", "scripts", "probe_trace_vs_count.py")])
    print(out.rstrip()[-900:])
    steps.append(("gap", {0: "ok", 3: "unmeasured"}.get(rc, "blocked")))
    code, msg = verdict(steps)
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())

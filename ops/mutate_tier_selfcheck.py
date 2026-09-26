"""probe_gate_yield_v2 的分档汇总打印 —— 变异测试（离线，零模型调用）。

为什么要有这份文件：那支探针只在真模型上跑（`LLM_MOCK=1` 时直接退出），所以它最后那段
「代价·实质回复 / 过场句」的打印平时一次也不会被执行；轮 116 的 N2/N3 判据就是因为这个落空的。
轮 117 给它加了 `--selfcheck`（手算样例），但**自检自己也会假绿**：第一次跑四条变异里
有一条（把两档切分线 200 改成 0）没被任何样例抓到 —— 因为当时的样例全在 ≥200 字那一侧。
所以这份文件把「改坏 → 必须红」固定成一条命令：每条变异断言 ①退出码=1 ②红在该抓的那一项。

跑法（工作目录随意，路径从 __file__ 推）：
    PYTHONUTF8=1 .venv/Scripts/python.exe 输出/scripts/mutate_tier_selfcheck.py
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]        # .../AIC智能体迁移包
PROBE = ROOT / "输出" / "scripts" / "probe_gate_yield_v2.py"
YANBAN = ROOT / "code" / "yanban"
PY = YANBAN / ".venv" / "Scripts" / "python.exe"

# (名字, 原文锚点, 改成什么, 期望红在哪一项前缀)
MUTATIONS = [
    ("M1 把「角标句 0 条」判反", "if not cited", "if cited", "[自检 C"),
    ("M2 删掉小样本护栏", "if len(fired_t) < 8", "if False", "[自检 D"),
    ("M3 两档切分线挪没", 'r["pre_len"] >= 200', 'r["pre_len"] >= 0', "[自检 E"),
    ("M4 删掉空池过滤器", 'if r["cards"]]', 'if True]', "[自检 F"),
    ("M5 用例池不去重", "or say in seen", "", "[自检 G"),
    ("M6 路径找不到也照样返回", '            return cand\n    return ""',
     '            return cand\n    return path', "[自检 H"),
    ("M7 --cases 光杆也放行", 'if "--cases" in argv and not cases_arg', 'if False', "[自检 I"),
    # M8 的夹具 = g98 第一次跑的真实事故：键名写成 `cited`（实为 `cited_sentences`）→
    # 分母恒 0、分子照常非零，印出「接地 3/0」这种结构上不可能的数。两档对账两边同源，看不见。
    ("M8 接地分母键名写错", 'CITE_CITED, CITE_GROUNDED = "cited_sentences", "grounded"',
     'CITE_CITED, CITE_GROUNDED = "cited", "grounded"', "[自检 J"),
    ("M9 结构不变量不喊", 'r["grounded"] > r["cited"]', "False", "[自检 K"),
]


def run(path: pathlib.Path) -> tuple[int, str]:
    env = {**os.environ, "PYTHONUTF8": "1", "LLM_MOCK": "1"}   # 自检不许碰模型
    r = subprocess.run([str(PY), str(path), "--selfcheck"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(YANBAN), env=env)
    return r.returncode, r.stdout + r.stderr


def main() -> int:
    if not PROBE.is_file() or not PY.is_file():
        print(f"仪器不工作：探针 {PROBE} 存在={PROBE.is_file()}／解释器 {PY} 存在={PY.is_file()}")
        return 2
    orig = PROBE.read_text(encoding="utf-8")
    tmp = pathlib.Path(os.environ.get("TEMP", "/tmp")) / "mutated_probe_gate_yield.py"
    # 变异体写在 TEMP 而不是探针旁边：同一目录里多一份同名探针会被 snapshot 钉哈希的扫描误认，
    # 也会让"到底跑的是哪份"变成猜。
    rc0, out0 = run(PROBE)
    print(f"未变异的探针 --selfcheck → RC={rc0}"
          + ("｜✅ 基线绿" if rc0 == 0 else "｜❌ 基线就是红的，先修它"))
    print("  " + out0.strip().splitlines()[-1])
    if rc0 != 0:
        return 2
    bad = 0
    for name, a, b, want in MUTATIONS:
        if orig.count(a) != 1:
            print(f"{name} → ❌ 锚点 {a!r} 在源里出现 {orig.count(a)} 次，变异没打上（源改过了？）")
            bad += 1
            continue
        tmp.write_text(orig.replace(a, b), encoding="utf-8")
        rc, out = run(tmp)
        red = [ln.strip() for ln in out.splitlines() if ln.startswith("[自检") and "❌" in ln]
        right = any(ln.startswith(want) for ln in red)
        ok = rc == 1 and red and right
        bad += not ok
        print(f"{name} → RC={rc}｜红在：{'; '.join(red) or '（一处都没红）'}｜"
              + (f"✅ 该红且红在 {want}" if ok else f"❌ 假绿或红错条目（期望 {want}）"))
    tmp.unlink(missing_ok=True)
    print(f"判读：{len(MUTATIONS)} 条变异" + ("全部被抓到 ⇒ 这份自检真在看着这些条件。" if not bad
                                          else f"有 {bad} 条没抓到 ⇒ 自检覆盖不足，别拿它的绿当保险。"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

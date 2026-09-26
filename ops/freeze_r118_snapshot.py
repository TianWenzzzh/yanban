"""轮 117/118：把"判 g98 的那一代仪器"（还原器 + 判分器 + 它的两份离线测试）冻结成 measure-20260924i。

沿用轮 116 立的规矩：产出读数的仪器按日期冻结进仓、README 里的哈希由本次复制的字节算出来、
目录已有内容就停（换新一代要另起日期目录），以及轮 117 新加的那条——
**拿快照里那份字节跑一次自己的离线测试**，工作副本绿不代表钉住的绿。

为什么要单列这一代：h 钉的是"印读数的探针"，而 g98 的**结论**由 `--judge` 这台判分器产出；
判分器改了口径（三态对账、两把尺核对）而不冻结，事后就无法回答"当时是哪一版判的"。
探针字节本轮没动，所以这里**断言它与 h 里的字节相同** —— 万一不同，说明有份从没跑过的代码被当成了探针。
"""
import hashlib
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
SRC = ROOT / "输出" / "scripts"
SNAP = ROOT / "code" / "yanban" / "tools" / "snapshots"
DST = SNAP / "measure-20260924i"
PRIOR = SNAP / "measure-20260923h"
PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"
CWD = ROOT / "code" / "yanban"
# 四件都要进快照：判分器、它的两份离线测试（`test_judge_g98_offline` 会按同目录去找另一份），
# 以及产出这些行的探针本身（自证：本轮一字未动）。
FILES = ["probe_gate_yield_v2.py", "parse_gate_yield_lines.py",
         "test_parse_tier_offline.py", "test_judge_g98_offline.py"]
# 只在运行时用得着、且会按路径去找别的文件的工具：记哈希，不复制（复制进来会指向错的那份）。
GUARDS = ["probe_ps_check.py", "pre_run_checks.py", "wait_probe_done.py",
          "mutate_tier_selfcheck.py", "mirror_team_repo.py"]


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    if DST.exists() and any(DST.iterdir()):
        print(f"{DST.name} 已有内容，不换字节（要发新一代就另起日期目录）")
        return 2
    probe_src, probe_h = SRC / "probe_gate_yield_v2.py", PRIOR / "probe_gate_yield_v2.py"
    if sha(probe_src) != sha(probe_h):
        print("❌ 工作副本的探针与 h 里钉住的不是同一份字节 ⇒ g98 的读数就不是这份代码产的，先对齐再冻结")
        return 2
    DST.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        src, dst = SRC / name, DST / name
        dst.write_bytes(src.read_bytes())
        if sha(src) != sha(dst):
            print(f"{name} 复制后哈希不一致，停")
            return 2
        lines.append(f"- `{name}`　sha256 = {sha(dst)}（{dst.stat().st_size} 字节）")
    guards = "\n".join(f"- `{n}`　sha256 = {sha(SRC / n)}（不进快照目录：它按路径找别的文件）" for n in GUARDS)
    body = f"""# measure-20260924i（轮 117→118 · 判 g98 的那一代仪器）

{chr(10).join(lines)}

探针 `probe_gate_yield_v2.py` 与 `measure-20260923h` 里那份**逐字节相同**（冻结脚本当场断言过一次，
不同就拒绝冻结）—— 本轮只动判分器与离线测试，没动印读数的代码。

## 这一代修的是"结论由谁判"

h 钉的是印读数的探针；但 g98 的**结论**（留下 / 收窄 / 回退 / 先修 / 判不了）由
`parse_gate_yield_lines.py --judge` 产出，它一改口径就得重新冻结，否则事后答不出"当时是哪一版判的"。

1. `--judge` 逐条判预登记的 Q0—Q6，只看探针收尾**真会打印**的那几行。
2. 🆕 **三态对账**：`ok / mismatch / not-comparable`。旧版把"两档压根没比过"（轮 117 之前的行没有
   「前置」列）与"比对通过"共用一个返回 0 ⇒ 判分器会对着 g97 印「Q5 对账 ✅」。
3. 🆕 **两把尺口径核对**：闸门用 `mentor.py:802` 的 `_CITE_TRACE`（认 `【n】`），
   计数尺 `grounding_report` 只数"≥8 字句子里的 `[n]` 或《》"。
   于是"带角标句 0 条"**不等于**"闸门在这档没有可治对象"；判分器先数出
   「卡>0、计数尺读到 0、闸门却没开火」的条数，非 0 就**否决 Q3 的收窄结论**。
4. `test_judge_g98_offline.py` 13 条分支用例（作废 / 未测 / 收窄 / 回退 / 先修 / 口径不一致各一条，
   并且**两条走 `main()` 的 CLI 级反例** —— `recon` 那个状态是 `main()` 算的，只测纯函数等于跳过要验的那一步）。
5. `test_parse_tier_offline.py` 4 条（还原 + 对账，含"汇总少算一条必须作废"）。

⚠️ 顺带记一笔事实修正：h 的 README 里写「`--selfcheck` 7 项断言」是当时的数，
本轮加到 **11 项**（J 键名形状 / K 结构不变量），M 变异也加到 **9 条**。h 已冻结，不改它，改在这里说明。

## 冻结后自证（本脚本真的跑过，不是照抄命令）

    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe {DST.name}/test_judge_g98_offline.py
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe {DST.name}/test_parse_tier_offline.py
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe {DST.name}/probe_gate_yield_v2.py --selfcheck

## 本轮新出现的两台工具（只记哈希，不进快照）

{guards}

`wait_probe_done.py` 的由来：判 g98 只能等它跑完（部分样本不许手算），而我此前每隔几分钟
手工问一次进度，每次问吃掉一整轮上下文 —— 等待本身不该占判断的预算。
"""
    (DST / "README.md").write_bytes(body.encode("utf-8"))   # LF：新文件不进 CRLF 约定
    print(f"冻结 {len(FILES)} 个 .py + README → {DST}")
    for f in sorted(DST.iterdir()):
        print(f"  {f.name:<30} {f.stat().st_size:>6d} 字节  {sha(f)[:16]}")
    env = {**os.environ, "PYTHONUTF8": "1", "LLM_MOCK": "1"}
    rc_all = 0
    for name, extra in (("test_judge_g98_offline.py", []), ("test_parse_tier_offline.py", []),
                        ("probe_gate_yield_v2.py", ["--selfcheck"])):
        r = subprocess.run([str(PY), str(DST / name), *extra], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=str(CWD), env=env)
        verdict = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith("判读")]
        rc_all |= r.returncode
        print(f"快照字节自证 {name}：RC={r.returncode}｜{(verdict[-1] if verdict else '（没印判读行）')[:130]}")
    if rc_all:
        print("→ 钉住的这份自己都过不了自证：先修工作副本再重冻（前提仍是它没产出过被采信的读数）。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""轮 117：把起 g98 之前这代仪器冻结进 tools/snapshots/measure-20260923h/。

规矩（轮 116 立的）：产出读数的仪器按日期冻结进仓，由 tests2/test_measure_snapshot.py 钉 sha256；
README 里的哈希**由本次复制的字节算出来**，不手抄 —— 手抄的哈希下次改代码就变成假证据。
目录已存在就停：同一代里换字节会让"钉住的哈希"与"跑出读数的字节"分家。
🆕 本轮加一条：冻结之后**拿快照里那份字节跑一次 --selfcheck**，不绿就不算冻结完成 ——
  否则钉住的可能是"一份连自检都过不了的代码"（工作副本绿了不算，钉的字节没验过）。
"""
import hashlib
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
SRC = ROOT / "输出" / "scripts"
DST = ROOT / "code" / "yanban" / "tools" / "snapshots" / "measure-20260923h"
PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"
CWD = ROOT / "code" / "yanban"
FILES = ["probe_gate_yield_v2.py", "parse_gate_yield_lines.py"]
# 离线守卫不进快照目录（它按路径去找 输出/scripts 下的探针，复制进来会指向错的那份），
# 但哈希要记进 README，否则"当时是拿哪一版守卫过的"无从追。
GUARDS = ["mutate_tier_selfcheck.py", "test_parse_tier_offline.py"]


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    if DST.exists() and any(DST.iterdir()):
        print(f"{DST.name} 已有内容，不换字节（要发新一代就另起日期目录）")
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
    guards = "\n".join(f"- `{n}`　sha256 = {sha(SRC / n)}（不进快照目录，见文件头说明）" for n in GUARDS)
    body = f"""# measure-20260923h（轮 117 · 起 g98 之前钉的新一代）

{chr(10).join(lines)}

## 这一台修的是"代价算不出来"

轮 116 的 N2/N3 判据落空，原因是仪器压根不印那两个字段。这一代补上：

1. 逐样本行加「（前置 N）」与「｜接地 g/c」两列 —— 前置 = 重采样/闸门之前的长度，
   没有它就量不出"闸门把回复改短了多少"。
2. 代价汇总拆两档：**实质回复（前置 ≥200 字）** 与 **过场句（前置 <200 字）**。
   g98 靶子池实测 31 条里 11 条是"我这就去查"式过场句，本来无话可引；
   混在一档里，开火率与长度代价会互相掩盖。
3. `--cases <池子.json>`：情景可换成从线上会话库捞的真提问（找不到文件 RC=2，**不退回内置情景**）。
4. `--selfcheck`：`main()` 在 `LLM_MOCK=1` 下直接退出 ⇒ 那段汇总打印平时永远跑不到，
   所以用手算样例喂 `tier_report()`，7 项断言。
5. `parse_gate_yield_lines.py` 换命名字段，并把两档还原值与探针自印的「代价·」汇总**对账**，
   对不上就 ❌ 返回非 0。

## 离线守卫（改完必须两条都绿才许起长跑）

    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/probe_gate_yield_v2.py --selfcheck
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/mutate_tier_selfcheck.py
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/test_parse_tier_offline.py

{guards}

`mutate_tier_selfcheck.py` 存在的理由：第一版自检四条变异里漏了一条（把两档切分线 200 改成 0 仍全绿），
因为样例全在 ≥200 字那一侧。**自检自己也会假绿**，所以"改坏必须红"也要固化成一条命令。

## 跑法（⚠️ 参数是每个情景的轮数）

    PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
        输出/scripts/probe_gate_yield_v2.py code/yanban/docs/evidence/g98_cite_pool.json \\
        --cases /tmp/g98_cite_pool.json 4

`run_cloud_probe.py` 按**文件名**把存在的本地文件投到容器 /tmp 并从 argv 剔掉，所以 `--cases`
后面必须写**容器内路径** `/tmp/g98_cite_pool.json`（写本地路径会被吃掉，容器里只剩光杆
`--cases` ⇒ 探针判 RC=2，不会静默改用内置 5 情景）。上限行自报 19 情景 × 4 = 76 条回复。
**起完必须先读「用例池」与「探针上限」两行再走开。**

预登记判据 Q0—Q6 写在 `docs/ITERATION_LOG.md` 轮 117 一节（README 不钉哈希，所以判据不放这儿）。
"""
    (DST / "README.md").write_bytes(body.encode("utf-8"))   # LF：新文件不进 CRLF 约定
    print(f"冻结 {len(FILES)} 个 .py + README → {DST}")
    for f in sorted(DST.iterdir()):
        print(f"  {f.name:<28} {f.stat().st_size:>6d} 字节  {sha(f)[:16]}")
    # 验的是**快照里那份字节**，不是工作副本：工作副本绿不代表钉住的绿（两者可能已经分家）。
    env = {**os.environ, "PYTHONUTF8": "1", "LLM_MOCK": "1"}
    r = subprocess.run([str(PY), str(DST / "probe_gate_yield_v2.py"), "--selfcheck"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(CWD), env=env)
    verdict = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith("判读")]
    print(f"快照字节自检：RC={r.returncode}｜{(verdict[-1] if verdict else '（没印判读行）')[:120]}")
    if r.returncode:
        print("→ 钉住的这份自己都过不了自检：别起长跑，先修工作副本再重冻。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

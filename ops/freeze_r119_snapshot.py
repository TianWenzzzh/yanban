"""轮 118：把「两把尺口径差」这台量具冻结进 tools/snapshots/measure-20260924j。

同 i 代的规矩：README 里的哈希由本次复制的字节算出来（不手抄）；目录非空就停；
冻结之后**拿快照里那份字节跑一次 --selfcheck**，不绿就不算冻结完成。
这一代多一份：`mutate_trace_selfcheck.py`（「改坏必须红」的守卫）——它按 __file__ 推路径，
放进快照目录会指向不存在的探针，所以只记哈希、由本脚本跑**工作副本那份**并对齐字节。
"""
import hashlib
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
SRC = ROOT / "输出" / "scripts"
DST = ROOT / "code" / "yanban" / "tools" / "snapshots" / "measure-20260924j"
PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"
CWD = ROOT / "code" / "yanban"
FILES = ["probe_trace_vs_count.py", "mutate_trace_selfcheck.py"]


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(argv: list[str]) -> tuple[int, str]:
    env = {**os.environ, "PYTHONUTF8": "1", "LLM_MOCK": "1"}
    r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=str(CWD), env=env)
    return r.returncode, r.stdout + r.stderr


def main() -> int:
    if DST.exists() and any(DST.iterdir()):
        print(f"{DST.name} 已有内容，不换字节（要发新一代就另起日期目录）")
        return 2
    lines = []
    DST.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        src, dst = SRC / name, DST / name
        dst.write_bytes(src.read_bytes())
        if sha(src) != sha(dst):
            print(f"{name} 复制后哈希不一致，停")
            return 2
        lines.append(f"- `{name}`　sha256 = {sha(dst)}（{dst.stat().st_size} 字节）")
    body = f"""# measure-20260924j（轮 118 · 两把尺口径差的量具）

{chr(10).join(lines)}

## 它量的是哪件事

轮 117 补记五/六证明：闸门那把尺 `mentor._CITE_TRACE`（认 `[n]`／`【n】`／`《`，整段级）与
计数尺 `evidence.grounding_report`（逐句、句子 ≥8 字、只认 `[n]` 与 `《`）口径不同，
而 `report.py:136-150` 的"这条节没挂引用"判据用的是**计数尺的 0**。
是否要改，取决于线上真实报告里"痕有 && 计数 0"有多少 ⇒ 这台仪器就是来数这个的。
关键前提（`--selfcheck` 里 F/G/H 三项直接验，不靠读代码）：`cited_sentences` 与论文池无关 ⇒
零模型调用、不需要料，纯文本重放。

## 读数（g99，线上 /app/data/knowledge，52 份历史报告 / 258 节 / 带角标句 596）

`T1 主读数：痕有 && 计数 0 ⇒ 0/258 = 0%｜报告级 0/52` ⇒ **线上这条路径没有对象**，
两把尺不用对齐（#23 结为「不改」）。负控制：带角标句合计 596 > 0 ⇒ 计数器确实在数。
证据：`docs/evidence/g99_trace_vs_count_n258.txt`。

## 两台仪器的位置纠正（都是仪器自己的输出逼出来的）

1. 第一版按轮 116 的经验扫 `messages` 表 `kind=deliver`：线上 459 条里 **447 条一个 `## ` 都没有**
   ⇒ RC=2 拒判，没印任何率。报告正文其实由 `knowledge.upsert_note` 写成
   `data/knowledge/{{project_id}}/*.md`（`companion/knowledge.py:3,29-38`）。
2. 归因分类第一版按"文本里有没有 [n]/《"分，`细节见【1】。` 同时满足两类 ⇒ 自检 J 当场红。
   改成机械判据：把【n】换成 [n] 再数一遍，数得到=形态差（两种改法都咬），数不到=分句门槛
   （只有整节级 `_CITE_TRACE` 咬）。

## 跑法与守卫

    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/probe_trace_vs_count.py --selfcheck
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/mutate_trace_selfcheck.py
    PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
        输出/scripts/probe_trace_vs_count.py

预登记判据 T0—T4（含最小分母 20、两侧空档的措辞、三态退出码 0/2/3）写在文件头，
读数在 `docs/ITERATION_LOG.md` 轮 118 一节。
"""
    (DST / "README.md").write_bytes(body.encode("utf-8"))
    print(f"冻结 {len(FILES)} 个 .py + README → {DST}")
    for f in sorted(DST.iterdir()):
        print(f"  {f.name:<28} {f.stat().st_size:>6d} 字节  {sha(f)[:16]}")
    rc, out = run([str(PY), str(DST / "probe_trace_vs_count.py"), "--selfcheck"])
    tail = [l for l in out.splitlines() if l.startswith("判读")]
    print(f"快照字节自检：RC={rc}｜{(tail[-1] if tail else '（没印判读行）')[:90]}")
    if rc:
        print("→ 钉住的这份自己都过不了自检：先修工作副本再重冻。")
        return 1
    rc2, out2 = run([str(PY), str(SRC / "mutate_trace_selfcheck.py")])
    t2 = [l for l in out2.splitlines() if l.startswith("判读")]
    print(f"工作副本变异守卫：RC={rc2}｜{(t2[-1] if t2 else out2.strip().splitlines()[-1])[:90]}")
    return 0 if rc2 == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

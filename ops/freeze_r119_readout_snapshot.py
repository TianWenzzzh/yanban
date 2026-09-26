"""轮 119 读数（g100 规划层 A/B）的仪器冻结：快照 k = 容器里**真的跑过**的那 18073 字节 + 它的变异守卫。

三条规矩，每条都有前科：
1) 探针字节只认容器份。工作副本在 A/B 跑完之后又被改过（自检 M 拆成 M/N），
   复制工作副本 = 钉住一份从没产出 g100 的代码（measure-20260923d 记的就是这次事故）。
   所以本脚本**不复制**探针，只验收 输出/scripts/fetch_frozen_instruments.py 取回的那一份，
   对不上就 RC=2 停手。
2) README 里的读数从 docs/evidence/g100_plan_ab_n24.txt **按行前缀抠**，不手打数字。
3) 三跑必须各自落在预期上：快照份 --selfcheck=13/13 绿、守卫打快照份=8 抓 7（M7 是**已知**盲区，
   见 README）、守卫打工作副本=8/8。任何一项偏了都 RC=2，因为那说明「已知」已经不成立。
"""
from __future__ import annotations

import hashlib
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
YANBAN = ROOT / "code" / "yanban"
DST = YANBAN / "tools" / "snapshots" / "measure-20260924k"
PROBE = DST / "probe_plan_ab.py"
GUARD_SRC = ROOT / "输出" / "scripts" / "mutate_plan_ab_selfcheck.py"
WORKING = ROOT / "输出" / "scripts" / "probe_plan_ab.py"
EVID = YANBAN / "docs" / "evidence" / "g100_plan_ab_n24.txt"
PY = YANBAN / ".venv" / "Scripts" / "python.exe"

# 容器里 sha256sum 先报、本地复算后核对（fetch_frozen_instruments 做的双向核对），这里再钉一次
CONTAINER_SHA = "3857cca42e8dba1da5655866b412590600869667a030c6c2661656d97b79534c"
CONTAINER_BYTES = 18073
LINE_PREFIXES = ("用例池：", "合计：", "哨兵：S1", "P2 代价", "P1 主判据", "P1：双侧", "判读：")


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(cmd: list[str]) -> tuple[int, str]:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=str(YANBAN))
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main() -> int:
    if not PROBE.is_file():
        print(f"缺 {PROBE.name}：先跑 fetch_frozen_instruments.py {DST} probe_plan_ab.py={CONTAINER_SHA}\n"
              f"→ 本脚本不复制工作副本：那份字节没产出 g100。")
        return 2
    if sha(PROBE) != CONTAINER_SHA or PROBE.stat().st_size != CONTAINER_BYTES:
        print(f"快照里的探针不是容器那份（sha {sha(PROBE)[:12]}…／{PROBE.stat().st_size} 字节，"
              f"期望 {CONTAINER_SHA[:12]}…／{CONTAINER_BYTES}）⇒ 停手，别把改过的字节当跑过的")
        return 2
    if not GUARD_SRC.is_file() or "--probe" not in GUARD_SRC.read_text(encoding="utf-8"):
        print("守卫缺 --probe 覆盖参数 ⇒ 它只能打工作副本，对快照份的「8/8」这句话从没成立过")
        return 2
    shutil.copy2(GUARD_SRC, DST / GUARD_SRC.name)

    rc_p, out_p = run([str(PY), str(PROBE), "--selfcheck"])
    rc_s, out_s = run([str(PY), str(DST / GUARD_SRC.name), "--probe", str(PROBE)])
    rc_w, out_w = run([str(PY), str(DST / GUARD_SRC.name), "--probe", str(WORKING)])
    # 只认守卫**行尾**那个失败标记：每行中间的「红在：…」会原样引用一条带 ❌ 的自检行，
    # 用 "❌" 当判据会把 8 条全判成漏（同一份输出里 ✅ 和 ❌ 同时出现）。
    missed = [ln.split(" ")[0] for ln in out_s.splitlines()
              if ln.startswith("M") and "假绿或红错条目" in ln]
    tail = lambda s: s.strip().splitlines()[-1] if s.strip() else "（空）"
    if (rc_p, tail(out_p)) != (0, "判读：13/13 项通过") or missed != ["M7"] or rc_w != 0:
        print(f"三跑偏离预期：探针 RC={rc_p}｜{tail(out_p)}\n  守卫→快照 RC={rc_s} 没抓到={missed}（应恰好 M7）"
              f"\n  守卫→工作副本 RC={rc_w}｜{tail(out_w)}\n⇒ 已知盲区变了，README 得重写，先别冻结")
        return 2
    print(f"三跑符合预期：快照份自检 {tail(out_p)}｜守卫→快照 只漏 M7｜守卫→工作副本 {tail(out_w)}", flush=True)

    lines = [ln.rstrip("\r") for ln in EVID.read_text(encoding="utf-8").splitlines()
             if ln.startswith(LINE_PREFIXES)]
    if len(lines) < 7:
        print(f"读数行只抠到 {len(lines)} 条（期望 ≥7）⇒ 宁可不写 README，也不手打数字")
        return 2
    body = [
        "# measure-20260924k —— 轮 119 的规划层 A/B（g100）",
        "",
        "产出读数：`docs/evidence/g100_plan_ab_n24.txt`（24 条回复 / 12 对，容器 build 329ff71，无部署）。",
        "判读结论（探针自己印的，见下）：**P1 未决**（A 少 3 / B 少 3 / 平 6，双侧精确 p=1.0000）⇒ 退出码 3 是「未决」，不是故障。",
        "",
        "## 字节来源",
        "",
        f"- `probe_plan_ab.py`：容器 `/tmp/probe_plan_ab.py`，{CONTAINER_BYTES} 字节，"
        f"sha256 `{sha(PROBE)}`（容器 sha256sum 与本地复算双向核对；上传日志报的字节数与之一致）。",
        f"- `{GUARD_SRC.name}`：守卫（工作副本，它不产读数，只判「改坏必须红」），"
        f"sha256 `{sha(DST / GUARD_SRC.name)}`。",
        "",
        "## 机器抠来的读数行（未手打）",
        "",
        "```",
        *lines,
        "```",
        "",
        "## 工作副本与快照份的差异（一处，且只在自检层）",
        "",
        "工作副本把自检 M 拆成了两条：`M 两条规划路径一起掐掉`（打桩**期间**断言"
        "`make_plan`/`plan_prefix` 都已换掉）+ `N 打桩还得回`。快照份只有一条合并版 M，"
        "它断言的是「装得上、还得回」，看的是**还原之后**的状态。",
        "",
        "## 已知盲区：守卫 M7 打快照份不红（打工作副本会红）",
        "",
        "M7 = 「只掐 `make_plan`、漏掉流式那条 `plan_prefix`」（幻影对照）。快照份的合并版 M 只在还原后取值，"
        "所以漏掐一个时它察觉不到 ⇒ 冻结当场实测：守卫→快照 7 抓 1 漏（只漏 M7），守卫→工作副本 8/8。",
        "",
        "**为什么 g100 的读数仍然有效**：这一维由**运行时哨兵 S1** 守，而不是由自检夹具守——"
        "S1 逐条读产品调用点 `repair(plan=…)` 实收的 plan（`leak = sum(1 for r in b if r['plan'])`），"
        "任一条 B 臂回复真带规划就 RC=2 整份作废。g100 实测 S1 = 0（B 臂 12 条全无规划），"
        "S2 = 12/12 ⇒ 两臂确实只差「有没有规划」这一件事。盲区影响的是"
        "「--selfcheck 绿能不能*证明*漏掐会被抓」，不影响这一份读数。",
        "",
        "## 下一轮怎么用",
        "",
        "- 再跑 A/B 一律用工作副本（它 8/8），跑完照样从容器取回**跑过的那份**字节新建快照；"
        "**不许就地重冻本目录**——这 18073 字节已经产出了 g100。",
        "- `post_deploy_checks.py` / `probe_ps_check.py` / `wait_probe_done.py` 不在本快照内："
        "它们是巡检接线（自带夹具、不产测量读数），改动记录在 `docs/ITERATION_LOG.md` 轮 119 补记二。",
    ]
    (DST / "README.md").write_bytes(("\n".join(body) + "\n").encode("utf-8"))
    print(f"README 落盘（{len(lines)} 条读数行）；两份哈希：")
    for name in (PROBE.name, GUARD_SRC.name):
        print(f"  {sha(DST / name)}  {name}")
    print("下一步：把这两条哈希登记进 tests2/test_measure_snapshot.py 的 PINNED[measure-20260924k] 再跑 G1")
    return 0


if __name__ == "__main__":
    sys.exit(main())

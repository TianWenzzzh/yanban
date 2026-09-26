"""轮 119 实测落盘：g100 判读进 ITERATION_LOG + 时钟 + 接棒件，一次做完并当场对账。

为什么把"复算"写进落盘脚本而不是写进文档里当一句话：P1 的汇总结论（3/3/6、p=1.0）与
逐对原行是同一份文件里的两处，**只有重算一次**才知道它们是不是互相矛盾（轮 117 的
`bad_axes` 被印成"全部在减少违规"就是 prose 与数据不同步的形状）。复算不符 ⇒ RC=2，整段落盘不写。
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
LOG = YB / "docs" / "ITERATION_LOG.md"
STATE = YB / "docs" / "RUNTIME_STATE.md"
HAND = ROOT / "code" / "team-repo" / "docs" / "HANDOFF.md"
EVID = YB / "docs" / "evidence" / "g100_plan_ab_n24.txt"

PAIR_RE = re.compile(r"case (\d+)：A 违规 (\d+) vs B 违规 (\d+)")


def crlf_append(path: pathlib.Path, block: list[str]) -> None:
    """按 CRLF 追加，且断言追加前后前缀一字未动（这几份文件历史上被 \r\r\n 翻车过）。"""
    old = path.read_bytes()
    head = old[: min(len(old), 400)]
    text = "\r\n".join(block) + "\r\n"
    new = old + text.encode("utf-8")
    assert new[: len(head)] == head, f"{path.name} 前缀被动过"
    assert b"\r\r\n" not in new, f"{path.name} 出现 \r\r\n"
    assert new.count(b"\n") == new.count(b"\r\n"), f"{path.name} 换行风格混了（CR 与 LF 不等量）"
    path.write_bytes(new)
    print(f"追加 {path.name}：+{len(block)} 行（{len(old)} → {len(new)} 字节）")


def crlf_patch(path: pathlib.Path, pairs: list[tuple[str, str]]) -> None:
    old = path.read_bytes()
    text = old.decode("utf-8")
    for want, repl in pairs:
        n = text.count(want)
        assert n == 1, f"{path.name}：锚点出现 {n} 次（期望恰 1 次）⇒ 不猜，停手：{want[:60]}"
        text = text.replace(want, repl, 1)
    new = text.encode("utf-8")
    assert b"\r\r\n" not in new and new.count(b"\n") == new.count(b"\r\n"), f"{path.name} 换行被改坏"
    path.write_bytes(new)
    print(f"改 {path.name}：{len(pairs)} 处（{len(old)} → {len(new)} 字节）")


def crlf_insert_after(path: pathlib.Path, anchor: str, block: list[str]) -> None:
    """插进标题之后（接棒件的规矩是**最新在顶**，追加到底部等于没人看得见）。"""
    old = path.read_bytes()
    text = old.decode("utf-8")
    assert text.count(anchor) == 1, f"锚点「{anchor[:24]}」出现 {text.count(anchor)} 次 ⇒ 不猜位置"
    body = "\r\n".join(block) + "\r\n"
    new = text.replace(anchor, anchor + body, 1).encode("utf-8")
    assert b"\r\r\n" not in new and new.count(b"\n") == new.count(b"\r\n"), f"{path.name} 换行被改坏"
    assert new.startswith(old[:40]), f"{path.name} 标题被动过"
    path.write_bytes(new)
    print(f"插入 {path.name} 顶部：+{len(block)} 行（{len(old)} → {len(new)} 字节）")


def main() -> int:
    t = EVID.read_text(encoding="utf-8")
    prs = [(int(a), int(b)) for _, a, b in PAIR_RE.findall(t)]
    if len(prs) != 12:
        print(f"逐对行只抠到 {len(prs)} 对（期望 12）⇒ 这份读数不完整，不落盘")
        return 2
    ea = sum(1 for x, y in prs if x < y)
    eb = sum(1 for x, y in prs if x > y)
    m = ea + eb
    p = min(1.0, 2.0 * sum(math.comb(m, k) for k in range(0, min(ea, eb) + 1)) / 2.0 ** m) if m else None
    printed = [ln for ln in t.splitlines() if ln.startswith("P1 主判据") or ln.startswith("P1：双侧")]
    recalc = f"A 更少 {ea}｜B 更少 {eb}｜平局 {len(prs) - m}"
    if not all(f"A 更少 {ea}" in ln and f"B 更少 {eb}" in ln and f"平局 {len(prs) - m}" in ln
               for ln in printed if ln.startswith("P1 主判据")) or f"p={p:.4f}" not in "\n".join(printed):
        print(f"复算与探针自印不一致：复算 {recalc} p={p}\n  探针印的：{printed}\n⇒ 停手，先弄清哪个错")
        return 2
    print(f"对账通过（独立复算 = 探针自印）：{recalc}｜不等 {m} 对｜双侧精确 p={p:.4f}")
    lines = [ln for ln in t.splitlines() if ln.startswith(("用例池：", "合计：", "哨兵：S1", "P2 代价", "判读："))]

    blk = ["", "## 轮 119 实测（g100：规划层 A/B ⇒ 任务 #14 收口，判读=未决）", "",
           "**产品代码零改动**（`companion/**` 一字未改，线上仍 `329ff71`），无部署、容器内无并发探针。",
           "读数 `docs/evidence/g100_plan_ab_n24.txt`（45 行 / 4780 字节，TAIL 验完整）：", "", "```"] + lines + ["```", "",
           "### 预登记 → 实测（口径一字未改）", "",
           f"- **S1 打桩有效性 ✅**：B 臂 `repair(plan=…)` 实收 plan 为真的条数 = **0**（必须 0）。"
           "这一条是运行时哨兵，不是自检夹具，所以下面第 3 条那个夹具盲区不影响本读数。",
           "- **S2 对照有效性 ✅**：A 臂规划产出率 12/12 = 100%（线 ≥50%）⇒ 两臂确实只差「有没有规划」。",
           "- **S3 分母 ✅**：成对 12 ≥ PAIRS_MIN(10) ⇒ 允许判显著。**本轮不是「分母不足所以没测」**。",
           f"- **P1 唯一决策量 ⇒ 未决**：闸门前违规条数配对符号检验 {recalc}，在 {m} 对不等上"
           f"双侧精确 p={p:.4f}（≥0.05）⇒ 探针按预登记印「不许读成『规划层没用』，也不许读成『有用』」并 **RC=3**。"
           "**退出码 3 是判据里的「未决」，不是仪器故障。**",
           "- **P2 代价（预登记就只记录不判定）**：A 调用 22 / 中位 968 字 / 带卡 9 / 接地 25/29；"
           "B 调用 19 / 中位 789 字 / 带卡 9 / 接地 31/31。",
           "",
           "### 为什么不往前一步",
           "",
           "平局 6 对里 **5 对是「两臂都 0 违规」**（case 4—8）⇒ 这把尺在带卡池上撞地板：A/B 差异"
           "即使存在也在这台仪器的分辨率以下。三条路各有代价：加对数（同分母、只涨 n）；"
           "换分母（接地句数有梯度，但那等于换 P1，必须新开一轮跑前预登记）；"
           "承认「规划层的价值不在闸门前违规这一维」（那是解释，不是读数）。本轮**一条都不选**，"
           "按预登记停在未决。",
           "",
           "### 三处仪器级发现（都是这轮才暴露的）",
           "",
           "1. **工作副本又比「跑过的那份」新**：容器 18073 字节 / `3857cca4…` vs 工作副本 18389 / "
           "`b7a5b1f7…`（差别只有「自检 M 拆成 M/N」）。快照 `measure-20260924k` 的探针字节按容器份冻结，"
           "`fetch_frozen_instruments.py` 加了 `名字=sha256` 命令行基准（原来那对写死在脚本里，"
           "换一轮就得改源码，否则取错文件还落地成功）。**同型事故第三次**（d / f / k）。",
           "2. **守卫只能待在工作副本旁边 ⇒ 验不了快照**：`mutate_plan_ab_selfcheck.py` 把 ROOT 写成 "
           "`parents[2]` 且探针路径写死，冻进快照目录后当场 RC=2「解释器不存在」（它自己抓的）。"
           "改法：`_root()` 往上找装着 `code/yanban` 的目录 + 新增 `--probe <路径>`。",
           "3. 🔴 **快照份的自检少一条真判据**：`--probe` 打快照份 ⇒ 8 条变异只抓 7 条，漏的是 "
           "M7「只掐 `make_plan`、漏掐流式 `plan_prefix`」；打工作副本 8/8。根因：快照份的合并版 M 断言的是"
           "**还原之后**的状态，漏掐一个它看不见（工作副本拆出的 M 断言打桩**期间**两条路径都已换掉）。",
           "   - 本读数不受影响：那一维由运行时 S1 守（实测 leak=0/12），夹具洞只影响「--selfcheck 绿"
           "能不能*证明*漏掐会被抓」。",
           "   - 冻结脚本因此把「已知盲区」变成断言：守卫→快照必须**恰好只漏 M7**，多漏一条 ⇒ RC=2 不冻结"
           "（`freeze_r119_readout_snapshot.py`，实测快照份自检 13/13、守卫→快照 7/8、守卫→工作副本 8/8）。",
           "",
           "### 落盘这一步自己又错了一次（记牢）",
           "",
           "冻结脚本第一版拿「行内含 ❌」当「这条变异没被抓」的判据 ⇒ 8 条全判成漏。因为守卫每行中间的"
           "「红在：…」会**原样引用一条带 ❌ 的自检行**，同一行里 ✅ 与 ❌ 并存。改成认行尾的"
           "「假绿或红错条目」标记。**新规矩：判据不能用会同时出现在通过与失败两行的子串。**",
           "",
           "### 已知限制",
           "",
           "- 检索供给照旧抖：`arxiv` 熔断 3600s（HTTP 406）、`semantic_scholar` 429 两次 ⇒ 两臂带卡同为 9/12"
           "（A/B 之间无害，因为是逐情景交替 + 同一批料），但**不能**读成「线上供给充足」。",
           "- 接地 A 25/29 vs B 31/31 看着刺眼，但 P2 预登记写明「只记录，不参与判定」，"
           "且它不在决策量里 ⇒ 只作个案，不许外推成「不规划反而更严谨」。",
           "- 本轮结论只覆盖「闸门前违规条数」这一维。规划层的延迟、追问质量、报告结构都不在这台仪器上。",
           "",
           "### 落盘",
           "",
           "- `tools/snapshots/measure-20260924k/` = 容器份探针 + 守卫 + README（README 写明盲区与"
           "「不许就地重冻」），两条哈希已登记进 `tests2/test_measure_snapshot.py`。",
           "- G1 复跑 `260 passed / 5 deselected` ✅ 61.75s RC=0（测试数不变：本轮只动 `输出/scripts` 与快照目录）。"]

    crlf_append(LOG, blk)

    old_g1 = [ln for ln in STATE.read_text(encoding="utf-8").splitlines() if ln.startswith("G1 pytest=")]
    crlf_patch(STATE, [
        ("clock: 轮 1-118 收口（2026-09-24 04:3x，",
         "clock: 轮 1-119 收口（2026-09-24 05:4x，🆕 **#14 的 A/B 回来了，按预登记判「未决」（RC=3 是判据不是故障）**："
         "g100 = 同一 build、同一批料、进程内两臂（B 臂把 `make_plan` 与 `plan_prefix` 一起打桩），"
         "12 对 24 条回复。S1 leak=0 ✅、S2 产出率 12/12 ✅、S3 成对 12≥10 ✅ ⇒ **有资格判显著而仍然判不出**："
         "P1 闸门前违规 3 比 3、平局 6（其中 5 对两臂都 0 违规 ⇒ 撞地板），双侧精确 p=1.0000 "
         "⇒ 探针原话「不许读成『规划层没用』，也不许读成『有用』」。P2 只记录：A 22 次调用/中位 968 字/接地 25/29，"
         "B 19 次/789 字/31/31。🔴 三处仪器级：快照 k 的探针字节只能从容器取（工作副本跑完后又改了 M/N 自检，"
         "同型事故第三次）；守卫写死 ROOT 与探针路径 ⇒ 冻进快照就「解释器不存在」，加了 `_root()` 上溯 + `--probe`；"
         "🔴 用 `--probe` 打快照份才发现它的合并版 M **看不见「漏掐流式那条」**（M7 不红，7/8；工作副本 8/8）——"
         "读数仍有效是因为那一维由**运行时 S1** 守（leak=0/12），不是由夹具守，冻结脚本于是把「恰好只漏 M7」写成断言。"
         "另记自己一处：落盘判据用「行内含 ❌」 ⇒ 8 条全判成漏，因为守卫每行都原样引用了一条带 ❌ 的自检行 ⇒ "
         "**判据不能用同时出现在通过与失败两行的子串**。旧一轮 04:3x，"),
        ("G1 pytest=260 passed / 5 deselected ✅（61.44s，2026-09-24 04:3x 复跑",
         "G1 pytest=260 passed / 5 deselected ✅（61.75s，2026-09-24 05:4x 复跑"),
    ])
    print(f"（G1 行改前：{old_g1[0][:100]}…共 {len(old_g1[0])} 字）")

    crlf_insert_after(HAND, "# 交接日志（HANDOFF）\r\n", ["", "## 2026-09-24（05:5x）· AI-S · 轮 119 实测：**规划层 A/B 判「未决」**（RC=3 是预登记的判据，不是仪器故障）", "",
                       "**产品代码零改动**，线上仍 `329ff71`。新快照 `yanban/tools/snapshots/measure-20260924k`"
                       "（探针字节从容器 `/tmp` 取回，18073 字节 / `3857cca4…`）。", "",
                       "- **读数（g100，24 条回复 / 12 对，不经评委）**：S1 打桩 leak=0 ✅、S2 A 臂规划产出 12/12 ✅、"
                       "S3 成对 12≥10 ✅ ⇒ 有资格判显著；**P1 闸门前违规 3 比 3、平局 6，双侧精确 p=1.0000 ⇒ 未决**；"
                       "P2 代价（只记录）A 22 次调用/中位 968 字/接地 25/29，B 19 次/789 字/31/31。",
                       "- **为什么不外推**：6 对平局里 5 对是「两臂都 0 违规」⇒ 这把尺在带卡池上撞地板；"
                       "加对数／换分母（接地句数）／承认「价值不在这一维」三条路都要**新开一轮跑前预登记**，本轮一条都不选。",
                       "- 🔴 **快照份的自检比工作副本少一条真判据**（实测：守卫→快照 7/8，漏 M7「只掐 `make_plan`、"
                       "漏掐流式 `plan_prefix`」；守卫→工作副本 8/8）。g100 仍然有效是因为那一维由**运行时哨兵 S1**"
                       "逐条读产品调用点实收的 `plan`（leak=0/12），夹具只负责「下次跑之前能不能提前发现」——"
                       "冻结脚本已把「恰好只漏 M7」写成断言，多漏一条就不冻结（RC=2）。",
                       "- 🔴 同型事故第三次：**工作副本在跑完之后又被改过**（M 拆成 M/N）⇒ 快照必须从容器取字节；"
                       "`fetch_frozen_instruments.py` 现支持 `名字=sha256` 命令行基准，"
                       "`mutate_plan_ab_selfcheck.py` 现支持 `--probe`（ROOT 改为往上找装着 `code/yanban` 的目录）。",
                       "- **G1**：260 passed / 5 deselected ✅（61.75s，RC=0），快照登记到 `k` 共 12 个日期目录。"])
    print("落盘完成：ITERATION_LOG 轮 119 实测段 + 时钟 + 接棒件")
    return 0


if __name__ == "__main__":
    sys.exit(main())

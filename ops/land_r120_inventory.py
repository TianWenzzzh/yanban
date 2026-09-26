"""轮 120 落盘：只读盘点 g101 的结论进 ITERATION_LOG + 时钟 + 接棒件。

这一轮**没有任何产品代码改动、没有删除任何东西**——它做的只有一件事：
把"线上库=真实用户"这个一直没被检验的前提拿机械证据量了一遍，结果它不成立。
所以落盘的顺序也是：先把复算写死（标题溯源必须 7/7 逐字命中才允许下这个结论），
再写字——结论比字难撤销，宁可 RC=2 也不写。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from land_r119_readout import crlf_append, crlf_insert_after, crlf_patch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
LOG = YB / "docs" / "ITERATION_LOG.md"
STATE = YB / "docs" / "RUNTIME_STATE.md"
HAND = ROOT / "code" / "team-repo" / "docs" / "HANDOFF.md"
INV = YB / "docs" / "evidence" / "g101_project_inventory.txt"
SCAN = ROOT / "输出" / "scripts" / "scan_title_origin.py"


def main() -> int:
    t = INV.read_text(encoding="utf-8")
    n_proj = [ln for ln in t.splitlines() if ln.startswith("判读：线上现共")]
    span = [ln for ln in t.splitlines() if ln.startswith("项目时间跨度")]
    hist = [ln for ln in t.splitlines() if ln.startswith("标题分布")]
    if not (n_proj and span and hist):
        print(f"盘点件缺行（判读 {len(n_proj)}／跨度 {len(span)}／直方 {len(hist)}）⇒ 不写结论")
        return 2
    # 结论的前置机械判据：线上标题必须**逐字**命中自家脚本，否则"自造流量"这四个字不许出现
    import subprocess
    r = subprocess.run([sys.executable, str(SCAN)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(ROOT))
    tail = [ln for ln in r.stdout.splitlines() if ln.startswith("判读：")]
    if r.returncode != 0 or "7/7" not in "\n".join(tail):
        print(f"标题溯源没到 7/7（RC={r.returncode}）⇒ {tail}\n结论降级为「未证实」，不落盘")
        return 2
    print(f"前置判据通过：{tail[0][:60]}…")
    lines = [ln for ln in t.splitlines()
             if ln.startswith(("库 /app", "表 9 张", "项目时间跨度", "标题分布", "判读："))]
    top = [ln for ln in t.splitlines() if ln.strip().endswith("×") or "× " in ln][:5]

    crlf_append(LOG, ["", "## 轮 120 只读盘点：**线上库零真实用户流量** ⇒「真实池」这个标签当场改写", "",
                      "无产品代码改动、**无删除**（清理不可逆，只备好清单等人类点头）。新工具 "
                      "`输出/scripts/probe_project_inventory.py`（`mode=ro` 只读，连不上就 RC=2，"
                      "绝不退成可写连接）+ `scan_title_origin.py`（标题逐字溯源）。", "",
                      "### 读数（g101，`docs/evidence/g101_project_inventory.txt`，49 行）", "", "```",
                      *lines, *top, "```", "",
                      "### 结论与它的判据", "",
                      "- **7/7 条线上项目标题能在自家探针脚本里逐字找到**（如 "
                      "`probe_rubric_live.py:27`、`probe_citation_gap.py:57`、`probe_matrix.py:22`）"
                      "⇒ 线上那 754 个项目是**自造流量**，不是用户。佐证同向：`users=0`、`shares=0`、"
                      "`subscriptions=0`，项目时间跨度只有 4 天，62 种标题里前 4 种占 398 个（53%）。",
                      "- 🔴 **要改写的账**：轮 114 的 #19 把「线上库 412 条 deliver」称为**真实用户池**，"
                      "g98 的 31 条靶子与 g100 的 12 对用例都从它派生。所以 g98 那句"
                      "「有卡却零引用 7.8%」的真实身份是**我自己那批情景的产出率**，"
                      "不是「用户里 7.8% 会这样」。",
                      "- **仍然成立的部分**（别连带丢掉）：机制类读数不依赖「这批人是真的」——"
                      "闸门开火率、重采样代价、1.72 次调用/回复、两把尺口径差 0/258、g100 的 A/B，"
                      "说的都是「给定这个输入分布，产品怎么动」。分布是我造的 ⇒ 结论**不外推到用户分布**，"
                      "但在该分布内照旧有效。",
                      "- **下一轮的真缺口**因此换了性质：不是再调一条闸门，而是**弄一批不是我写的提问**"
                      "（实验室真实聊天记录 / 问卷 / 公开语料），否则任何「胜率」「满意度」类结论"
                      "都建立在自造分布上——这正好也是对标 WorkBuddy 那类产品的第一块地基。",
                      "",
                      "### 顺带登记一笔失真的旧账", "",
                      "G10「项目数对账 83 → 83」一直被当部署安全信号用，但项目数**只随探针动**（现在 754）。"
                      "它现在证明不了「用户数据没丢」。改法留给下一轮定（候选：对账对象换成用户可感知产物"
                      "是否还在，比如 `papers` 与 `data/knowledge/**`），本轮只登记不动。",
                      "",
                      "### 已知限制", "",
                      "- `09-20 之前库里一行都没有`这件事我只观察到「最早一行是 09-20 14:08」，"
                      "**分不清**是那天重建过库还是服务空起 ⇒ 不写成结论。",
                      "- 计数走 `mode=ro`（含 WAL），完整；只有它失败才退 `immutable=1`，"
                      "而那条退路会在输出首行自称「计数是下界」——退路不静默。"])

    crlf_patch(STATE, [("clock: 轮 1-119 收口（2026-09-24 05:4x，",
                        "clock: 轮 1-120 收口（2026-09-24 05:5x，🆕 **只读盘点把「线上=真实用户」这个前提量没了**："
                        "g101（`probe_project_inventory.py`，`mode=ro` 连不上就 RC=2，零写入）读线上库 ⇒ "
                        "**754 个项目 / 2349 条消息 / users=0 / shares=0**，时间跨度只有 4 天，"
                        "62 种标题里前 4 种占 53%；`scan_title_origin.py` 判据 **7/7 条标题在自家探针脚本里逐字命中**"
                        "⇒ 全部是自造流量。🔴 连带改写：轮 114 #19 那句「线上 412 条 deliver 是**真实池**」不成立，"
                        "g98 的「7.8% 有卡却零引用」真实身份是**我自己情景的产出率**；机制类读数（闸门开火率、"
                        "1.72 次/回复、口径差 0/258、g100 A/B）在该分布内照旧有效，但**不许外推到用户分布**。"
                        "⇒ 下一轮的真缺口不是再调闸门，而是**弄一批不是我写的提问**。另登记：G10「项目数 83→83」"
                        "这个部署安全信号已失真（项目数只随探针动）。清理**没做**（不可逆，等人类点头）。"
                        "旧一轮 05:4x，")])

    crlf_insert_after(HAND, "# 交接日志（HANDOFF）\r\n", ["",
        "## 2026-09-24（05:5x）· AI-S · 轮 120 只读盘点：**线上库没有真实用户**，「真实池」标签当场改写", "",
        "无产品代码改动、无部署、**无删除**。", "",
        "- **证据（g101，只读 `mode=ro`）**：线上 754 个项目 / 2349 条消息，`users=0`、`shares=0`，"
        "项目时间跨度只有 4 天；**7/7 条项目标题在自家探针脚本里逐字命中**（`scan_title_origin.py` 印 file:line）。",
        "- 🔴 **改写了什么**：轮 114 的 #19 把「线上 412 条 deliver」叫**真实用户池**，g98 的 31 条靶子与 "
        "g100 的 12 对用例都派生自它 ⇒ g98 的「7.8% 有卡却零引用」是**我自己情景的产出率**，不是用户比例。",
        "- **没被推翻的**：机制类读数（闸门开火率、重采样代价、1.72 次调用/回复、两把尺口径差 0/258、"
        "g100 A/B 全部哨兵）——它们只说「给定这个分布，产品怎么动」，不外推。",
        "- **下一轮该做的**：弄一批**不是我写的**提问（实验室真实聊天记录 / 问卷 / 公开语料）当输入分布，"
        "否则一切「胜率/满意度」结论都站在自造分布上。",
        "- 顺带：G10「项目数 83→83」作为部署安全信号已失真（只随探针动）；库清理等人类点头，清单在 "
        "`yanban/docs/evidence/g101_project_inventory.txt`。"])
    print("落盘完成：轮 120 段 + 时钟 + 接棒件")
    return 0


if __name__ == "__main__":
    sys.exit(main())

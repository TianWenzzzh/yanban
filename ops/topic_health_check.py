#!/usr/bin/env python3
"""主题抽取**通用性体检**（轮 318 起长期用作回归门）。

🔴 为什么要有这个（用户 2026-10-30 反馈）：
「多智能体协作」这一个关键词在梧桐平台上跑通了，但那是**碰巧**落在规则通道的舒适区，
不是通用能力。逐个关键词去试是治标——必须有一张**覆盖面矩阵**，把"主题"的各种说法
（标记词式 / 引号式 / 动词宾语式 / 口语式 / 英文式 / 纯关键词式）都列出来，
每次改抽取逻辑都跑一遍，**新增失败数必须为 0**，才算没把别的场景改坏。

用法
----
本地（跑本机仓库版）：
    cd D:/AIC智能体互联/code/team-repo/yanban
    PYTHONPATH="D:/AIC智能体互联/code/ACPs-community/acps-sdk" python ../ops/topic_health_check.py

线上容器内（跑真正生效的那份）：
    # 见 ops/swas_exec.py 的用法；脚本会识别 /app/literature_partner.py
    sudo -n docker exec yanban-literature-1 sh -c "cd /app && python3 /tmp/topic_health_check.py"

退出码：0 = 全部通过；1 = 有失败（可直接用于 CI / 部署后门禁）。
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys

# ── 用例矩阵 ────────────────────────────────────────────────────────────────
# (分组, 输入, 期望抽出的主题)
# 🔴 期望值写的是**送进 Crossref 的检索式**，不是"看起来像主题的东西"。
#    「调研一下联邦学习的现状」期望是「联邦学习」——「的现状」是体裁壳，不是主题。
CASES: list[tuple[str, str, str]] = [
    # ── A. 标记词式（外部 Leader 最常见的写法）──
    ("A-标记词", "主题：多智能体协作，请检索相关论文 3 篇", "多智能体协作"),
    ("A-标记词", "请检索「多智能体协作」主题的论文 3 篇", "多智能体协作"),
    ("A-标记词", "研究主题是多智能体协作，请找 3 篇论文", "多智能体协作"),
    ("A-标记词", "检索主题为多智能体协作的相关文献 3 篇", "多智能体协作"),
    ("A-标记词", "请就多智能体协作这一主题检索 3 篇论文", "多智能体协作"),
    ("A-标记词", "检索多智能体协作主题的论文 3 篇", "多智能体协作"),
    # ── B. 取数动词 + 宾语 ──
    ("B-动宾", "检索多智能体协作", "多智能体协作"),
    ("B-动宾", "请检索多智能体协作相关的论文 3 篇", "多智能体协作"),
    ("B-动宾", "请检索知识图谱相关的论文 3 篇", "知识图谱"),
    ("B-动宾", "检索知识图谱", "知识图谱"),
    # ── C. 纯关键词（没有任何取数触发词）──
    ("C-纯词", "多智能体协作", "多智能体协作"),
    ("C-纯词", "知识图谱", "知识图谱"),
    # ── D. 学术口语（动词 + 宾语 + 体裁壳）──
    ("D-口语", "我想做时间序列预测方向的研究", "时间序列预测"),
    ("D-口语", "调研一下联邦学习的现状", "联邦学习"),
    ("D-口语", "研究大语言模型微调方法", "大语言模型微调"),  # ← 见下方 NOTE_A
    ("D-口语", "看看 Transformer 综述", "Transformer"),
    ("D-口语", "讲讲图神经网络的文章", "图神经网络"),
    ("D-口语", "做图像分割的", "图像分割"),
    ("D-口语", "方向选的是强化学习", "强化学习"),
    ("D-口语", "调研一下推荐系统", "推荐系统"),
    # ── E. 英文 ──
    ("E-英文", "search for papers on multi-agent systems", "multi-agent systems"),
    ("E-英文", "multi-agent systems", "multi-agent systems"),
    ("E-英文", "transformer", "transformer"),
    ("E-英文", "large language models", "large language models"),
    ("E-英文", "please find recent papers about federated learning", "federated learning"),
    # ── G. 长句（轮 318b 补测，叮当式自然语言）──
    # 🔴 为什么单列一组：前面 26 条大多是「主题：X」「检索X」这类**带标记词**的形状，
    #    而平台上的用户说的是自然语言长句（「帮我查一下X在Y上的Z」）。
    #    这类长句在轮 318b 之前**两条老通道都抽不出主题** ⇒ 调用方收到"请补充研究主题"，
    #    R317 与 R318 行为逐字一致（既有缺口，不是某轮回归）。
    ("G-长句", "帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展", "联邦学习"),
    ("G-长句", "我想了解图神经网络在交通流量预测中的应用情况", "图神经网络"),
    ("G-长句", "找几篇讲扩散模型在图像生成上怎么用的论文", "扩散模型"),
    ("G-长句", "请帮我查一下强化学习在机器人控制中的应用论文", "强化学习"),
    # ── F. 负例：不该抽出主题（应回「请补充研究主题」）──
    ("F-负例", "只回一句：你现在能正常工作吗？不要检索。", ""),
    ("F-负例", "组会汇报应该讲哪些内容", ""),
    ("F-负例", "怎么找参考文献", ""),
    ("F-负例", "检索不到相关文献怎么办", ""),
]

# NOTE_A：「研究大语言模型微调方法」的期望是「**大语言模型微调**」（方法/模型/算法 这些
#        是**技术类型后缀**，属于主题的一部分，不该被切掉）。
#        线上现状抽成「大语言模型」⇒ 缺的是"技术类型后缀属于主题"的判定，
#        而 `_TOPIC_PATTERNS` 里 `研究((.{2,20}?)(?:方法|模型|算法|技术|系统|框架|...))`
#        的非贪婪捕获天然会在"模型"处停住 ⇒ 这条是已知缺口（轮 318 待修）。

# ── 加载被测模块 ────────────────────────────────────────────────────────────
def _load() -> object:
    """优先加载线上容器里那份（/app/literature_partner.py），否则加载本机仓库那份。"""
    candidates = []
    env_path = os.environ.get("TOPIC_MODULE")
    if env_path:
        candidates.append(env_path)
    candidates.append("/app/literature_partner.py")
    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.abspath(os.path.join(here, "..", "yanban"))
    candidates.append(os.path.join(local, "literature_partner.py"))
    for path in candidates:
        path = os.path.abspath(path)
        if not os.path.exists(path):
            continue
        # 🔴 literature_partner 会 import 同目录的 `sources` / `companion.*`，
        #    所以它的**父目录**必须在 sys.path 上，否则 ModuleNotFoundError。
        pkg_root = os.path.dirname(path)
        if pkg_root not in sys.path:
            sys.path.insert(0, pkg_root)
        spec = importlib.util.spec_from_file_location("lp_under_test", path)
        if spec is None or spec.loader is None:
            continue
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception as exc:  # 依赖没装好（httpx 等）时给个能读的提示
            print(f"[!] 加载 {path} 失败: {type(exc).__name__}: {exc}")
            continue
        print(f"[i] 被测模块: {path}")
        return mod
    print("[!] 找不到 literature_partner.py（设 TOPIC_MODULE 环境变量指定路径）")
    return None


def main() -> int:
    os.environ.setdefault("LLM_MOCK", "1")   # 本地跑不需要真 GLM
    lp = _load()
    if lp is None:
        return 2

    extract = getattr(lp, "_extract_topic", None)
    if extract is None:
        print("[!] 该模块没有 _extract_topic()")
        return 2

    ok = 0
    bad: list[tuple[str, str, str, str]] = []
    for group, q, exp in CASES:
        try:
            got = asyncio.run(extract(q))
        except Exception as exc:
            got = f"ERR:{type(exc).__name__}:{str(exc)[:60]}"
        good = got == exp
        ok += good
        if not good:
            bad.append((group, q, exp, got))
        flag = "OK  " if good else "BAD "
        print(f"  {flag}[{group}] {q[:46]:48s} -> {got!r}")

    print(f"\nPASS {ok}/{len(CASES)}")
    if bad:
        print("=== 失败明细（这就是下一轮要修的通用性缺口）===")
        for g, q, e, a in bad:
            print(f"  - [{g}] {q[:48]}\n      期望={e!r}  实际={a!r}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

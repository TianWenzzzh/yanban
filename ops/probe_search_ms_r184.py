# -*- coding: utf-8 -*-
"""轮 184 B3 验收③：改主题前后各测一次「检索段」真实耗时（只读，不入库、不发模型调用）。

为什么要在容器之外再要一台只量时间的探针：前台那颗「检索耗时 ms」已经由
`tests2/test_search_intent_card.py` 与 CDP 截图证明"显示的是后端读数"（桩里睡 0.42s，卡上印 420），
但**桩证的是接线，不是量级**。用户真正想知道的是"改一下范围会不会让这一步变慢"，
那需要一个真实供给下的数。

口径先钉死（这一段就是产品自己掐的那一段，不是另起一把尺）：
 P1 被测对象 = `engine.search_for_intent(intent, limit=8)`，与 `dialogue_manager.run_search` 里
    `started = perf_counter()` 到 `ms = int(...)` 之间**同一个调用**。
    不含 `paper_memory.save_many`（本地写库）——产品把入库排除在计时段外，这里跟着排除；
    也不含任何写库动作 ⇒ 本探针只读，不碰 data/yanban.db。
 P2 主题一律取**纯英文**：`_english_query` 只在 `_needs_en_translation` 为真时才发模型调用
    （engine.py:115-127），ASCII 主题直接原样返回 ⇒ 计时段内是"多源 HTTP + 去重排序"，
    一次模型调用都没有。🔴 所以本地读数**天然小于**容器里轮 180 量到的检索 7.66s（那一段含中文主题英译）。
    这不是缺陷，是口径；把这条写在这里，免得下一场拿两个数直接比。
 P3 起跑前置 = `supply_gate.supply_now()`，活的源 < 2 就地拒绝（RC=3），不消耗后面的检索配额。
    这是最高指令 5 的字面要求，不靠我记得先手动跑体检。
 P4 预登记 n=3 对（每对＝改前主题 / 改后主题，改后是改前收窄一个限定词，正是卡上"改一颗槽位"的形状）。
    逐对 try/except：抛错的对**不算样本**。有效对 < 3 ⇒ RC=4，这个数不许充当验收③的读数
    （轮 155 的教训：单样本多次调用的探针必须用独立退出码拒绝，不能拿 2/3 对换一个看起来完整的结论）。
 P5 退出码语义分开，不许共用：
       RC=0 供给健康且 3/3 对齐全 ⇒ 读数可用
       RC=2 找不到含 companion/ 的仓根 ⇒ 仪器没连上被测物
       RC=3 活的源 < 2 ⇒ 窗口不健康，别跑（此时一个检索包都没发）
       RC=4 有效对 < 3 ⇒ 样本不足，拒绝充当那份读数
     判读行永远打印「改前中位 / 改后中位 / 两臂各自逐对读数」，不做"变快了"这种两三个样本撑不起的结论。

跑法（本地，需要能直连四个文献源）：
  PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/probe_search_ms_r184.py
"""
from __future__ import annotations

import pathlib
import statistics
import sys
import time

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")
_HERE = pathlib.Path(__file__).resolve()
for _cand in ["/app", "/tmp", str(pathlib.Path.cwd()), *map(str, _HERE.parents)]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        sys.path.insert(0, _cand)
        break
else:
    print("判读：找不到含 companion/ 的仓根 ⇒ 仪器没连上被测物（RC=2）")
    sys.exit(2)

LIVE_MIN = 2
N_PAIRS = 3

# (改前主题, 改后主题)：改后一律是"多加一个限定词"的收窄，对应卡上改 topic 这颗槽位。
PAIRS = [
    ("photovoltaic power forecasting", "day-ahead photovoltaic power forecasting"),
    ("graph neural network recommendation", "session-based graph neural network recommendation"),
    ("reinforcement learning robot manipulation", "sim-to-real reinforcement learning robot manipulation"),
]


def _intent(topic: str):
    from companion.intent.model import ResearchIntent
    return ResearchIntent(project_id="probe-r184-searchms", topic=topic)


def _one(topic: str) -> tuple[int, int, str]:
    """返回 (毫秒, 引擎返回条数, 实际检索式)。掐的就是产品那一段。"""
    from companion.literature.engine import _query_from_intent, search_for_intent
    intent = _intent(topic)
    q = _query_from_intent(intent)
    t0 = time.perf_counter()
    papers = search_for_intent(intent, limit=8)
    return int((time.perf_counter() - t0) * 1000), len(papers), q


def main() -> int:
    try:
        from supply_gate import supply_now
    except Exception as exc:  # noqa: BLE001 - 共用模块没上传就等于前置体检不存在
        print(f"判读：前置体检模块不可用（{type(exc).__name__}: {exc}）⇒ 不许裸跑真检索（RC=2）")
        return 2

    # supply_now() → (逐源行, 活的源数, 真发包数, 哪些源判活)；首版按两元组解包，当场 ValueError。
    lines, live, packets, alive = supply_now()
    print(f"[前置体检] 活的源 {live}/{len(lines)}（判线 ≥{LIVE_MIN}）源名={alive} 外发包数={packets}")
    for ln in lines:
        print(f"    {ln}")
    if live < LIVE_MIN:
        print("判读：窗口不健康，一个检索包都没发（RC=3）")
        return 3

    before: list[int] = []
    after: list[int] = []
    for i, (b, a) in enumerate(PAIRS, 1):
        try:
            mb, kb, qb = _one(b)
            ma, ka, qa = _one(a)
        except Exception as exc:  # noqa: BLE001 - 逐对隔离：坏一对不连累其它对
            print(f"[pair {i}] 抛错，不计入样本：{type(exc).__name__}: {exc}")
            continue
        before.append(mb)
        after.append(ma)
        same = "🔴两臂检索式相同（改槽位没生效）" if qb == qa else "检索式确实变了"
        print(f"[pair {i}] 改前 {mb}ms/{kb}条 «{qb}»  →  改后 {ma}ms/{ka}条 «{qa}»  |  {same}")

    n = min(len(before), len(after))
    if n < N_PAIRS:
        print(f"判读：有效对 {n}/{N_PAIRS} 不足 ⇒ 这个数不许充当验收③读数（RC=4）")
        return 4

    med_b = statistics.median(before)
    med_a = statistics.median(after)
    print(f"读数：改前中位 {med_b:.0f}ms（逐对 {before}）｜改后中位 {med_a:.0f}ms（逐对 {after}）")
    print(f"读数：口径差 {med_a - med_b:+.0f}ms（n={N_PAIRS}，只报形状不下'变快/变慢'的结论）")
    print("判读：RC=0 供给健康且 3/3 对齐全，检索段读数可用")
    return 0


if __name__ == "__main__":
    sys.exit(main())

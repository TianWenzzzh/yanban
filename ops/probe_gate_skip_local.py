"""轮 106 P0 第一步：本地复现「光伏功率预测」两轮到底走没走检索。

g69b 只给了两个事实——产品入库 0 篇、intent.extra={}——它分不清是
A) run_search 因 still_clarifying 直接早退，压根没查；
B) 查了但结果在产品路径里丢了。
本探针把每一轮的闸门读数（topic / 置信度 / ready / 反问是否非空 / wants_results）
与 run_search 前后的入库数、extra 都打出来，**不改任何产品代码**。

LLM_MOCK=1：mentor 走降级模板，但闸门与状态机是规则通道，与线上同码。
DB 指到临时文件，避免污染 data/yanban.db。
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("LLM_MOCK", "1")
REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))

from companion import db                                    # noqa: E402

_tmp = Path(tempfile.mkdtemp(prefix="yb_p0_")) / "yanban.db"
db.DB_PATH = _tmp

from companion.conversation import dialogue_manager as dm    # noqa: E402
from companion.conversation import interview_agent as ia     # noqa: E402
from companion.intent import clarification as cl             # noqa: E402
from companion.memory import paper_memory                    # noqa: E402

SAY = "我们实验室在做光伏功率预测，我想找一个还没人做的点"
FOLLOW = "有两年历史数据，15 分钟采样，想赶在明年春天投一篇"


def gate(pid: str, text: str, tag: str) -> None:
    intent = dm.load_intent(pid)
    ok, conf = cl.ready_for_search(intent)
    ask = ia.compose_interview_reply(intent)
    print(f"  [{tag}] 闸门：topic={intent.topic!r} stage={intent.research_stage!r} "
          f"conf={conf:.3f} ready={ok}")
    print(f"  [{tag}] 反问非空={ask is not None} wants_results={ia.wants_results(text)} "
          f"→ still_clarifying={ask is not None and not ia.wants_results(text)}")
    print(f"  [{tag}] 反问内容={(ask or '')[:70]!r}")


print(f"DB={db.DB_PATH} exists={db.DB_PATH.exists()}")

turn = dm.prepare_context(SAY, None)
pid = turn["project_id"]
print(f"\n项目 {pid}")
gate(pid, SAY, "第1轮")
print(f"  prepare_context 给的 still_clarifying={turn['still_clarifying']}")
turn = dm.run_search(turn)
print(f"  run_search 后：papers={len(turn['papers'])} 入库={len(paper_memory.list_papers(pid))} "
      f"state={turn['state']} extra={ (dm.load_intent(pid).extra or {}) }")

turn2 = dm.prepare_context(FOLLOW, pid)
gate(pid, FOLLOW, "第2轮")
print(f"  prepare_context 给的 still_clarifying={turn2['still_clarifying']}")
turn2 = dm.run_search(turn2)
saved = paper_memory.list_papers(pid)
print(f"  run_search 后：papers={len(turn2['papers'])} 入库={len(saved)} state={turn2['state']}")
print(f"  落库的 extra={ {k: v for k, v in (dm.load_intent(pid).extra or {}).items() if k != 'papers'} }")

print("\n判读：still_clarifying=True → 假设 A（闸门压根没让它查）；"
      "两问都是 False 而入库仍 0 → 假设 B（丢在引擎/去重/未落库）。")

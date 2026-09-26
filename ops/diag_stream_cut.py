"""把 ask_stream 改造后第一次调用的真回溯打到 **stdout**（run_cloud_probe 只回传 stderr 尾部 800 字，
崩溃原因会被后面的熔断日志挤掉——这就是上一轮看不到错误的原因）。"""
import asyncio
import sys
import traceback

sys.path.insert(0, "/app")

from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor                    # noqa: E402
from companion.literature import engine                     # noqa: E402

say = "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够"


async def main() -> int:
    turn = dm.prepare_turn(say, None)
    intent = turn["intent"]
    papers = engine.search_for_intent(intent, limit=8)
    print(f"检索到 {len(papers)} 篇，开始流式", flush=True)
    n = 0
    try:
        async for d in mentor.ask_stream(user_text=say, intent=intent, papers=papers):
            n += 1
            if n == 1:
                print(f"第一个正文增量到手：{d[:40]!r}", flush=True)
            if n > 400:
                break
    except Exception:  # noqa: BLE001 — 诊断用，必须看到完整栈
        traceback.print_exc(file=sys.stdout)
        return 1
    print(f"共 {n} 段", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

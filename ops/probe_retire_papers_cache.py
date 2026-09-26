"""把轮 94 遗留的旧论文池改名让路（不删，留着做取证），P2 于是现取今天这条链路能拿到的池子。

为什么不删：轮 94 的读数要跟本轮比较时，那份"0 摘要"的池子就是解释差异的关键证据。
为什么必须让路：`probe_scored_rubric.papers_for` 按学生原话做键缓存，旧键命中就永远不会重取——
两臂都会被喂给一套轮 103 修复之前的空摘要论文池，量的就不是今天的产物。
容器内跑：python /tmp/probe_retire_papers_cache.py
"""
import pathlib
import time

SRC = pathlib.Path("/tmp/papers_cache.json")
DST = pathlib.Path(f"/tmp/papers_cache_retired_{time.strftime('%Y%m%d_%H%M')}.json")

if not SRC.exists():
    print("没有旧缓存，P2 会直接现取新池——无需改名")
    raise SystemExit(0)

raw = SRC.read_bytes()
SRC.rename(DST)
print(f"已改名：{SRC.name} → {DST.name}（{len(raw)} 字节，内容原样保留）")
print("下一跑 probe_scored_rubric 会重新检索并写出新的 papers_cache.json（摘要长度应 >0）")

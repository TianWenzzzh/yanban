"""P2 开跑前的仪器核对：云端 /tmp/papers_cache.json 里那批论文池是修复前还是修复后的。

为什么必须看：`probe_scored_rubric.papers_for` 按「学生原话」做键缓存，轮 94 留下的旧池会被直接复用。
轮 103 实测线上摘要长度中位为 0，拿那种池子量「修好之后的新基线」，两臂都在跟空池子说话，
读数和今天的检索面不是一回事——这正是本日志点过名的「测的不是发的那条链路」。
只读，不发任何模型调用。容器内跑：python /tmp/probe_papers_cache.py
"""
import json
import pathlib
import statistics

P = pathlib.Path("/tmp/papers_cache.json")
if not P.exists():
    print("papers_cache.json 不存在 —— P2 会现取新池（修复后的链路），可以直接开跑")
    raise SystemExit(0)

cache = json.loads(P.read_text(encoding="utf-8"))
print(f"papers_cache.json：{P.stat().st_size} 字节，{len(cache)} 个情景键")
lens = []
for i, (key, papers) in enumerate(cache.items(), start=1):
    abs_len = [len((p.get("abstract") or "").strip()) for p in papers]
    med = statistics.median(abs_len) if abs_len else -1
    lens.append(med)
    print(f"  [{i}] {len(papers)} 篇｜摘要长度中位 {med}｜最长 {max(abs_len) if abs_len else 0}"
          f"｜{key[:26]}…")
print(f"\n判定：全部情景摘要长度中位的最小值 = {min(lens) if lens else '—'}；"
      "\n  0 = 这是轮 103 之前的旧池，P2 必须先把缓存挪开重取，否则量的不是今天的检索面。")

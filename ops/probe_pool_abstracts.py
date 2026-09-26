"""g83 正在吃的那份论文池到底有没有摘要——只读检查，不写任何东西。

为什么要单独一支探针：轮 103 的根因就是"检索层 0 条摘要，接地一直对着空池打分"，
而 `probe_scored_rubric.papers_for()` 命中缓存时**不打印池子状况**，
所以一次几小时的净贡献测量可能整跑都在量"对空池说话"。
这条探针看的是三件事：池子条目数、每池摘要非空条数、缓存文件的 mtime（比新鲜度）。

容器内跑：python /tmp/probe_pool_abstracts.py
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time

PATH = pathlib.Path(os.environ.get("PAPERS_CACHE") or "/tmp/papers_cache.json")


def main() -> int:
    if not PATH.exists():
        print(f"❌ 缓存不存在：{PATH} —— 这轮没建池子，读数不可能来自固定池")
        return 2
    age_min = (time.time() - PATH.stat().st_mtime) / 60.0
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 — 坏缓存会让所有情景走"现取"，必须看得见
        print(f"❌ 缓存读不出来 {type(exc).__name__}: {str(exc)[:120]}")
        return 2
    if not isinstance(data, dict) or not data:
        print("❌ 缓存是空的 —— 每个情景都会现取，池子不再是固定输入")
        return 2
    print(f"缓存 {PATH}｜{len(data)} 个情景｜最后写入 {age_min:.0f} 分钟前")
    bad = 0
    for key, papers in data.items():
        n = len(papers or [])
        lens = sorted(len((p.get("abstract") or "").strip()) for p in (papers or []))
        nonempty = sum(1 for x in lens if x >= 40)
        med = lens[n // 2] if n else 0
        flag = "✅" if n >= 4 and nonempty >= 3 else "🔴"
        if flag == "🔴":
            bad += 1
        print(f"  {flag} {key[:34]}…｜{n} 篇｜摘要≥40字 {nonempty} 篇｜中位长度 {med}")
    print(f"\n无摘要池的情景 {bad}/{len(data)}"
          + ("——接地会对空池说话，这批读数不能用" if bad else "——池子可用"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

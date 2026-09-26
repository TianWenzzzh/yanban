"""只读扫对话库，找「有论文卡却整条回复零引用」的真实样本——给 `no_citation` 造一个能开火的池子。

为什么需要它：轮 115/116 两轮合成情景都量不到这条闸门的代价（48 条 / 10 条里 0 次开火），
因为合成情景的回复本来就带角标。代价只能在**真的会违规**的样本上量。

三条从实测里学到的口径（写死在这里，别重新踩）：
1. 分母只取 `kind=deliver` 的行——只有它带 `paper_count`（`companion/db.py` 写消息时只有这条路径记了卡数）。
2. `[MOCK-LLM]` 开头的回复永远不会有角标，必须剔掉。本地库里 6 条 deliver 有 4 条是 mock，
   不剔就会报出「83% 违规」这种全假的读数。
3. 🔴 meta 里的 `llm=True` **不能**当 mock 判据：mock 行同样印 True（实测）。唯一可靠的是正文前缀。

跑法（本地自检）：PYTHONUTF8=1 python 输出/scripts/probe_cite_pool_harvest.py
线上（容器内）：run_cloud_probe.py 输出/scripts/probe_cite_pool_harvest.py
只读：用 `file:...?mode=ro` 打开，写不进去；不给 SQLite 任何创建/截断的机会。
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys

# 本地跑 = 迁移包里的 code/yanban；容器里跑 = 镜像里的 /app（`python -u /tmp/x.py` 时
# sys.path[0] 是 /tmp，不显式加就 import 不到 companion）。
# 两个坑都踩过：`parents[2]` 在 /tmp 下直接 IndexError；只往上级找又在本地找不到
# （脚本在 `输出/scripts/`，`companion/` 不在它的祖先目录里）。所以候选要显式列全。
_here = pathlib.Path(__file__).resolve()
_ROOTS = ["/app", *_here.parents]
if len(_here.parents) > 2:
    _ROOTS.append(_here.parents[2] / "code" / "yanban")
for cand in _ROOTS:
    if (pathlib.Path(cand) / "companion").is_dir():
        sys.path.insert(0, str(cand))
        break
else:
    print(f"❌ 找不到含 companion/ 的仓根（试过 {list(map(str, _ROOTS))}）"
          "——import 不了产品代码，这台仪器没连上被测物")
    sys.exit(2)

from companion import db as dbmod          # noqa: E402,B008  产品自己的库路径，不另写一份
from companion.conversation import mentor  # noqa: E402,B008  与闸门同一套引用口径

MOCK = "[MOCK-LLM]"
MIN_POOL = 8    # 预登记的读判据：带卡零引用 < 8 条只印「测不了」，不印率


def preceding_user(cur: sqlite3.Connection, conv: str, msg_id: int) -> str:
    row = cur.execute(
        "select content from messages where conversation_id=? and role='user' and id<?"
        " order by id desc limit 1", (conv, msg_id)).fetchone()
    return (row[0] or "") if row else ""


def main() -> int:
    path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else dbmod.DB_PATH
    if not path.is_file():
        print(f"❌ 找不到对话库 {path}——这不是「零违规」，是仪器没连上被测物")
        return 2
    cur = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True).cursor()
    rows = cur.execute(
        """select id, conversation_id, content,
                  json_extract(meta_json,'$.paper_count') as pc
           from messages
           where role='assistant' and json_extract(meta_json,'$.kind')='deliver'
           order by id""").fetchall()
    print(f"库 {path}｜deliver 回复 {len(rows)} 条")
    if not rows:
        print("❌ 一条 deliver 都没有：先确认这个库里跑过对话，再谈违规率")
        return 2

    kept, mocked, no_card = [], 0, 0
    for mid, conv, content, pc in rows:
        if (content or "").startswith(MOCK):
            mocked += 1
            continue
        if not pc:
            no_card += 1
            continue
        kept.append((mid, conv, content, pc))
    hits = [r for r in kept if not mentor._CITE_TRACE.search(r[2] or "")]
    print(f"剔掉 mock {mocked} 条｜无卡（pc 为空或 0）{no_card} 条｜带卡的真回复 {len(kept)} 条")
    print(f"其中零引用（=闸门该开火的靶子）：{len(hits)}/{len(kept)} 条"
          f"｜distinct conversation {len({r[1] for r in hits})} 个")
    for mid, conv, content, pc in hits[:10]:
        user = preceding_user(cur, conv, mid)
        print(f"  · 卡 {pc}｜正文 {len(content)} 字｜问：{user[:44]!r}")

    if len(hits) < MIN_POOL:
        print(f"\n❌ 靶子只有 {len(hits)} 条（<{MIN_POOL}）：这条闸门的代价**仍然测不了**——"
              f"按预登记只能印这一句，不许把 0 或 1 次开火读成误伤率。")
        return 2
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path("/tmp/cite_pool.json")
    pool = [{"user_text": preceding_user(cur, conv, mid), "paper_count": pc,
             "reply_chars": len(content), "conversation_id": conv}
            for mid, conv, content, pc in hits]
    out.write_text(json.dumps(pool, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n✅ 靶子够 {MIN_POOL} 条，已写 {out}（{len(pool)} 条）→ 下一轮把这些 user_text 当情景表，"
          f"闸门会在真样本上开火，那时才谈得上长度与接地的代价")
    return 0


if __name__ == "__main__":
    sys.exit(main())

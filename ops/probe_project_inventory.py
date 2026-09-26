"""只读盘点线上库里到底有多少项目是探针造出来的（零模型调用、零写入）。

为什么要单独做这件事：整个冲刺的 A/B 与产量探针都走**产品入口** `dialogue_manager.handle_message`，
每跑一轮就往线上 `data/yanban.db` 里落真项目（轮 106 起 G10 的"项目数对账"从 83 涨到多少，就是这笔账）。
先量再谈清理：**没数不许删**，而且删项目是不可逆动作，得让人类看着清单决定。

三条硬规矩（都是这个容器里踩过的）：
1) 连接必须是 `mode=ro`。**只读打不开就退 RC=2，绝不"顺手"用可写连接**——盘点的价值一半在于它不可能改数据。
   如果只能靠 `immutable=1` 才读得到，就必须在输出里写明：那样**看不见未合并的 WAL**，计数会少报。
2) 表名/列名一律从 `sqlite_master` 现读，不照记忆写 SQL（记忆里的 `messages.deliver` 就差点让我扫错库）。
3) 收尾必须有「判读：」行；读不到项目表 ⇒ RC=2（这是仪器问题，不是"没有污染"）。

用法（容器内）：python /tmp/probe_project_inventory.py
"""
from __future__ import annotations

import pathlib
import sqlite3
import sys

# 默认线上路径；命令行可换 ⇒ 同一份代码先在本地库上跑一次**正对照**（证明它真读得到东西），
# 再去读线上。读线上时若计数为 0，才知道那是"真没有"而不是"路径/权限错了"。
DB = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/app/data/yanban.db")


def connect() -> tuple[sqlite3.Connection, str]:
    """优先 mode=ro（能看见 WAL）；只有它失败才退 immutable，并把退路印出来。"""
    try:
        return sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=5), "mode=ro（含 WAL，计数完整）"
    except sqlite3.Error as e1:
        try:
            c = sqlite3.connect(f"file:{DB}?mode=ro&immutable=1", uri=True, timeout=5)
            return c, f"immutable=1（⚠️ 看不到未合并的 WAL ⇒ 下面所有计数都是**下界**；原错：{e1}）"
        except sqlite3.Error as e2:
            print(f"判读：只读连接打不开（{type(e1).__name__}: {e1} / {type(e2).__name__}: {e2}）"
                  f"⇒ RC=2，这是仪器问题，**不能**读成「库里没有污染」")
            sys.exit(2)


def main() -> int:
    if not DB.is_file():
        print(f"判读：没找到 {DB} ⇒ RC=2（路径或挂载变了，不能当成「零污染」）")
        return 2
    con, how = connect()
    print(f"库 {DB}｜连接 {how}｜只读（本脚本没有任何 INSERT/UPDATE/DELETE）", flush=True)
    tabs = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    if not tabs:
        print("判读：表清单为空 ⇒ RC=2（读不到东西，不是没有数据）")
        return 2
    counts = {}
    for t in tabs:
        try:
            counts[t] = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        except sqlite3.Error as e:
            counts[t] = -1
            print(f"  表 {t} 计数失败：{type(e).__name__}: {e}")
    print(f"表 {len(tabs)} 张｜行数：" + "｜".join(f"{t}={counts[t]}" for t in tabs))
    if "projects" not in tabs:
        print(f"判读：没有 projects 表（现有 {tabs}）⇒ RC=2，不能凭猜列名继续")
        return 2

    cols = [r[1] for r in con.execute('PRAGMA table_info("projects")')]
    time_col = next((c for c in ("created_at", "updated_at", "ts") if c in cols), None)
    title_col = next((c for c in ("title", "name") if c in cols), None)
    if not time_col:
        print(f"判读：projects 没有时间列（列={cols}）⇒ 排不了「最近 20 个」，RC=2")
        return 2
    sel = f'SELECT id, {time_col}, {title_col or "NULL"} FROM projects ORDER BY {time_col} DESC LIMIT 20'
    print(f"\n最近 20 个项目（projects 共 {counts['projects']} 个｜列={cols}）：")
    for pid, ts, title in con.execute(sel):
        print(f"  {str(ts)[:19]}  #{pid}  {str(title or '')[:44]}")
    if time_col:
        lo, hi = con.execute(f"SELECT min({time_col}), max({time_col}) FROM projects").fetchone()
        print(f"\n项目时间跨度：{lo} → {hi}（跨度只有几天 ⇒ 见下面标题分布再判是不是自造流量）")
        print("\n按天分布（看探针集中在哪几天，便于判断哪些是真的被删得掉的）：")
        for d, n in con.execute(f"SELECT substr({time_col},1,10) d, COUNT(*) FROM projects "
                                f"GROUP BY d ORDER BY d DESC LIMIT 12"):
            print(f"  {d}  {n} 个")
    if title_col:
        # 标题直方图是这一步的**正对照**：只有当项目名逐条命中探针固定情景，
        # "这是自造流量"才算被证据支持；只要冒出几条不像的名称，那个结论就得改写。
        print(f"\n标题分布（前 12 名｜共 {con.execute(f'SELECT COUNT(DISTINCT {title_col}) FROM projects').fetchone()[0]} 种）：")
        for nm, n in con.execute(f"SELECT {title_col}, COUNT(*) FROM projects GROUP BY {title_col} "
                                 f"ORDER BY COUNT(*) DESC LIMIT 12"):
            print(f"  {n:>4}× {str(nm or '')[:52]}")
    print(f"\n判读：线上现共 {counts['projects']} 个项目、{counts.get('messages', '?')} 条消息。"
          f"**本脚本不删任何东西**——清理是不可逆动作，要人类对着这张清单点头。")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

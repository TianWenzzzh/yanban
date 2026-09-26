"""只读盘点线上库里的历史提问，给 #25 规划层 A/B 凑够预登记的 24 对分母（零模型调用、零写入）。

为什么需要它（起跑前量出来的，不是跑完找理由）：轮 122 预登记 n=24 对，轮 124 写下的起跑命令吃
`g98_cite_pool.json`，但那份池子按探针自己的去重口径（strip 后 ≥8 字）只有 **18—19 条不同提问**
⇒ `load_cases(...)[:24]` 最多给 19 对，再乘「两臂都带卡」的体检通过率 9/12，可用对预计 ~14 <
下限 16 ⇒ 三小时长跑几乎注定只印一句「未测」。这是分母不够，不是假设被否证，所以先量再跑。

三条硬规矩（沿用 `probe_project_inventory.py`）：
1) 连接必须 `mode=ro`，打不开就 RC=2，绝不「顺手」用可写连接。
2) 表名列名一律从 `sqlite_master` / `PRAGMA table_info` 现读，不照记忆写 SQL。
3) 收尾必须有「判读：」行，且**可用提问 <24 时 RC=3**（分母不足 ⇒ 不许起跑，也不许读成规划层无效）。

用法：容器内 `python /tmp/build_question_pool.py`；先在本地库上跑一次**正对照**
（`python build_question_pool.py <本地 db 路径>`），读得到东西才知道线上的 0 是真 0。
输出：每条可用提问一行 `POOL\t序号\t首次出现\t出现次数\t原文`，由本地脚本拼成用例池。
"""
from __future__ import annotations

import pathlib
import sqlite3
import sys

DB = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/app/data/yanban.db")
MIN_CASES = 24          # 预登记的 n=24 对；少一条都判不动 18/24 这道门槛
MIN_CHARS = 8           # 与探针 load_cases 的原生口径一致（自己另立一道长度闸门就是二次筛选）
LONG_CHARS = 40         # 只用于把「短追问有多少」印出来给读者看，不参与任何筛选

ROLE_COLS = ("role", "sender", "from_", "speaker")
TEXT_COLS = ("content", "text", "body", "user_text", "message")
TIME_COLS = ("created_at", "ts", "time", "created")
USER_VALUES = ("user", "human", "member", "student")


def connect() -> tuple[sqlite3.Connection, str]:
    try:
        return sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=5), "mode=ro（含 WAL）"
    except sqlite3.Error as e1:
        print(f"判读：只读连接打不开（{type(e1).__name__}: {e1}）⇒ RC=2，"
              "这是仪器问题，不能读成「库里没有提问」")
        sys.exit(2)


def pick(cols: list[str], cand: tuple[str, ...]) -> str:
    for c in cand:
        if c in cols:
            return c
    return ""


def main() -> int:
    if not DB.is_file():
        print(f"判读：没找到 {DB} ⇒ RC=2（路径或挂载变了，不能当成「零提问」）")
        return 2
    con, how = connect()
    print(f"库 {DB}｜连接 {how}｜本脚本没有任何 INSERT/UPDATE/DELETE", flush=True)
    tabs = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    if not tabs:
        print("判读：表清单为空 ⇒ RC=2（读不到东西，不是没有数据）")
        return 2
    msg_tab = next((t for t in ("messages", "message", "chat_messages") if t in tabs), "")
    if not msg_tab:
        print(f"判读：没有消息表（现有 {tabs}）⇒ RC=2，不照猜的表名继续")
        return 2
    cols = [r[1] for r in con.execute(f'PRAGMA table_info("{msg_tab}")')]
    rcol, tcol, ccol = pick(cols, ROLE_COLS), pick(cols, TEXT_COLS), pick(cols, TIME_COLS)
    if not rcol or not tcol:
        print(f"判读：消息表 {msg_tab} 的列里认不出 role/text（现有 {cols}）⇒ RC=2，"
              "列名是猜的就会扫错字段，宁可不跑")
        return 2
    print(f"消息表 {msg_tab}｜列 {len(cols)}｜取用 role={rcol} text={tcol} time={ccol or '（无时间列）'}")
    q = f'SELECT "{rcol}", "{tcol}"' + (f', "{ccol}"' if ccol else "") + f' FROM "{msg_tab}"'
    rows = con.execute(q).fetchall()
    roles: dict[str, int] = {}
    seen: dict[str, list] = {}
    raw_user = 0
    for r in rows:
        role = str(r[0] or "").strip().lower()
        roles[role] = roles.get(role, 0) + 1
        if role not in USER_VALUES:
            continue
        t = str(r[1] or "").strip()
        if not t:
            continue
        raw_user += 1
        e = seen.setdefault(t, [0, r[2] if ccol else ""])
        e[0] += 1
    print(f"消息 {len(rows)} 条｜role 分布：" + "｜".join(f"{k}={v}" for k, v in sorted(roles.items())))
    print(f"用户消息 {raw_user} 条｜去重 {len(seen)} 条")
    pool = sorted(((str(v[1]), k, v[0]) for k, v in seen.items() if len(k) >= MIN_CHARS),
                  key=lambda x: x[0])
    print(f"可用提问 {len(pool)} 条（判据：strip 后 ≥{MIN_CHARS} 字，与探针 load_cases 同口径；"
          f"精确去重，不做相似合并）")
    long_n = sum(1 for _, t, _ in pool if len(t) >= LONG_CHARS)
    print(f"长度分布：≥{LONG_CHARS} 字 {long_n} 条｜<{LONG_CHARS} 字 {len(pool) - long_n} 条"
          f"（短的多是「导师想让我投 CCF-B」这类追问，脱离上文读起来发飘）——"
          f"只报不筛，另立长度闸门就是对同一份料做二次筛选")
    for i, (first, text, occ) in enumerate(pool, 1):
        print(f"POOL\t{i}\t{first}\t{occ}\t{text}")
    if not pool:
        print("判读：一条可用提问都没读到 ⇒ RC=2（多半是 role 取值或文本列认错了，不是「线上没有提问」）")
        return 2
    if len(pool) < MIN_CASES:
        print(f"判读：可用提问 {len(pool)} <{MIN_CASES} ⇒ #25 的分母不够，**不起跑**（RC=3）。"
              "这是分母不足，不是规划层没用，也不许改用例数来凑一个能判的样本量")
        return 3
    print(f"判读：可用提问 {len(pool)} ≥{MIN_CASES} ⇒ #25 有资格按预登记的 24 对起跑（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""轮 286 呈现面夹具服务：把「反问轮（`kind=clarify`）却挂了角标」这一支渲到屏上，量点了它到底说什么。

为什么量它（未决 56 的处置③，零配额、不拍板也能走）：轮 285 用只读 SQL 量到线上 clarify 行 736 里 36 行带角标、
其中 25 行**现读点不出**（编号超出该项目 papers 条数 ⇒ `router.py:384-385` 抛 404），但「屏上那格印什么文案」
至今只有代码路径推论（`Companion.tsx:679-681` 的 `.catch` 落 true_gap）〔推断〕。闸门侧本轮一字未动（§0.6）。

桩法沿用轮 246/265：只换**回复文本通道**（`mentor.chat_stream`/`mentor.chat`）与检索返回，
`db_module.DB_PATH` 指到临时目录 ⇒ 不碰被跟踪的 `data/yanban.db`；`LLM_MOCK=1` ⇒ 零真模型调用；
检索桩带计数器 ⇒ 能证「反问轮真的没检索」（不是我以为没检索）。
闸门链、清洗、Markdown 渲染、`/cite/context` 全部照跑（后者是本轮被测对象，绝不可桩）。

两轮的形状（编号都写 `[1]`，但两轮的 papers 条数不同 ⇒ 同一颗角标一支能落地、一支点不出）：
  轮 1  用户文本＝"在吗，我有件事想请教"（tests2/test_evidence_basis.py:85 现读到的真 clarify 触发句，
        产品自己判成 still_clarifying）⇒ 回复里塞 `[1]`，papers=[] ⇒ 点它走 404。
  轮 2  用户文本带明确主题与限定 ⇒ 判成交付轮 ⇒ 检索桩给 1 篇（标题含 "spectral outlier scoring"）
        ⇒ `[1]` 能落地 ⇒ 作为**正向对照**：证明这条通道出得来面板，轮 1 那句才不是"面板压根没接上"。

申报（不粉饰）：轮 1 的回复文本是**夹具**（真线上那 25 行的原句本轮没取，本轮问的是"这格文案说什么"，
文案出自前端代码不是库里的句子）；`[1]` 这颗角标在真反问轮里由模型自发写出（轮 285 的 36/736 就是证据）。

读数落地：守护线程每 0.4s 把临时库里的 assistant 行（含 meta 的 kind / paper_count、正文里的角标编号）
连同"检索桩被调用过几次"写进 handoff JSON，仪器在**两轮之后**读它自证两轮的形状。
"""
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import threading
import time

os.environ.setdefault("LLM_MOCK", "1")

import mimetypes

mimetypes.init()
for _ext, _mt in ((".js", "application/javascript"), (".mjs", "application/javascript"),
                  (".css", "text/css"), (".svg", "image/svg+xml"), (".json", "application/json"),
                  (".woff2", "font/woff2"), (".png", "image/png")):
    mimetypes.add_type(_mt, _ext)

REPO = r"E:\AIC智能体迁移包\code\yanban"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r286badge-"))
HANDOFF = TMP / "handoff.json"

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402
from companion.memory import paper_memory               # noqa: E402

db_module.DB_PATH = TMP / "badge.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

CLARIFY_TEXT = "在吗，我有件事想请教"
DELIVER_TEXT = ("我想做图异常检测，聚焦 public graph anomaly benchmarks 上的无标签方法，"
                "要近 2 年的英文文献，别给我综述")

ONE = {"id": "badge-1", "title": "Spectral outlier scoring for unlabeled graphs",
       "abstract": "We propose spectral outlier scoring that flags anomalous nodes without labels "
                   "and validate it on three public graph anomaly benchmarks.",
       "citation_count": 45, "year": 2024, "open_access": False}

SEARCH_CALLS = []


def stub_search(intent, limit=8):
    """返回一篇；把每轮的 project_id 记下来 ⇒ 仪器能分辨「这一轮到底检索没检索」。"""
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    SEARCH_CALLS.append(suffix)
    return [{**ONE, "id": f"badge-1-{suffix}"}]


engine.search_for_intent = stub_search

CLARIFY_REPLY = ("先别急着查文献——「图异常检测」这个题目太大了，我暂时没法确定该给你哪一类东西[1]。"
                 "你先告诉我两件事：打算投哪个会议或期刊，以及手上有没有已标注的数据集。"
                 "有这两条我就能把范围收到能跑的那一小片。")
DELIVER_REPLY = ("这轮按「无标签 + public graph anomaly benchmarks」找到 1 篇："
                 "这篇给 spectral outlier scoring，无标签也能挑出异常节点[1]。"
                 "要不要我顺着它的三个基准再往近两年扩一圈？")

CALLS = {"n": 0}


async def fake_stream(*args, **kwargs):
    CALLS["n"] += 1
    text = CLARIFY_REPLY if CALLS["n"] == 1 else DELIVER_REPLY
    for i in range(0, len(text), 40):
        yield text[i:i + 40]


from companion.conversation import mentor                # noqa: E402

mentor.chat_stream = fake_stream
mentor.chat = lambda *args, **kwargs: (
    CLARIFY_REPLY if CALLS["n"] == 1 else DELIVER_REPLY)

from companion.conversation import dialogue_manager      # noqa: E402


def fake_template_fallback(turn):
    """🔴 本轮实测补上的**第二条文本通道**（不桩它就没有读数）：`LLM_MOCK=1` 时 leader 走
    `dialogue_manager._template_fallback`（:315—318 ＝ `DEGRADE_PREFIX + compose_interview_reply(intent)`），
    **根本不调 `mentor.chat_stream`**。第一版只桩了后者，于是落库那行的正文角标数＝0
    （handoff 实测 `badges: []`；屏上 `a[href^="#paper-"]` 也就一颗都没有 ⇒ K1 判 RC=2）。
    现在两条通道接到同一份文案上：闸门链、清洗、Markdown 渲染、`/cite/context` 一律照旧，
    被测的只是"反问轮那句带角标的话，点下去屏上印什么"。
    分流不靠计数器而靠**产品自己的判据** `turn["still_clarifying"]`（计数器在这条通道上可能一次都没涨）。"""
    return CLARIFY_REPLY if turn.get("still_clarifying") else DELIVER_REPLY


dialogue_manager._template_fallback = fake_template_fallback

BADGE = re.compile(r"\[(\d{1,2})\]|#paper-(\d{1,2})")


def dump():
    """只读临时库，把两轮的**形状**写进 handoff（kind/paper_count 取自产品自己落的 meta，
    编号取自正文，papers 条数走产品自己的 list_papers——不另起一把尺）。"""
    out = []
    if not db_module.DB_PATH.exists():
        # 产品建库是惰性的（第一次业务读写才落文件），而起线程先于 uvicorn ⇒ 首几拍根本没有文件。
        # 🔴 实测来历：本夹具首跑被仪器 K0「起手 handoff 不在盘上」判 RC=2，容器里 dump_error.txt
        # 是 OperationalError('unable to open database file')＝mode=ro 打不开不存在的文件。
        # 这里只** tolerate 空库**并照常写出 `rounds: []`，K0 的判据（起手必须 0 轮）一字未放宽。
        con = None
    else:
        con = sqlite3.connect(f"file:{db_module.DB_PATH}?mode=ro", uri=True)
        con.execute("PRAGMA query_only=ON")
        rows = con.execute(
            "SELECT m.id, c.project_id, m.content, m.meta_json, m.created_at "
            "FROM messages m LEFT JOIN conversations c ON c.id=m.conversation_id "
            "WHERE m.role='assistant' ORDER BY m.id").fetchall()
        for mid, pid, content, meta, created in rows:
            try:
                kind = json.loads(meta or "{}").get("kind")
                pc = json.loads(meta or "{}").get("paper_count")
            except Exception:
                kind = pc = None
            nums = sorted({int(a or b) for a, b in BADGE.findall(content or "")})
            out.append({"id": mid, "pid": pid, "kind": kind, "paper_count": pc,
                        "badges": nums, "papers_now": len(paper_memory.list_papers(pid)) if pid else None})
        con.close()
    HANDOFF.write_text(json.dumps({"rounds": out, "search_calls": len(SEARCH_CALLS),
                                   "db": str(db_module.DB_PATH)}, ensure_ascii=False),
                       encoding="utf-8")


def loop():
    while True:
        try:
            dump()
        except Exception as exc:                     # noqa: BLE001
            (TMP / "dump_error.txt").write_text(repr(exc), encoding="utf-8")
        time.sleep(0.4)


threading.Thread(target=loop, daemon=True).start()

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8286
    print(f"[r286-badge] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"HANDOFF={HANDOFF} 端口 {port}（只换回复文本与检索返回；/cite/context、闸门、渲染全照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")

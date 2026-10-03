# -*- coding: utf-8 -*-
"""轮 265 呈现面夹具服务：造一个「召回得到、面板画不出」的项目，把缺失提示渲到屏上。

出处＝v24 接棒件 §2 预登记的轮 265 Step 1 的 S1。**为什么要造**：S3（`输出/scripts/probe_r265_jump_constructability.py`）
现读到本地种群 17 个项目里**没有任何一个**项目的跳转目标落在 40 条窗口外（0/16，`S3_RC=3`，
留档 `输出/_logs/r265_s3_probe2.log`），机制＝全库没有一个项目的事件数 >40（同一份读数的「事件数>40 的 0」）。
⇒ 「学生点了『看这一条』但那条不在清单里」这一支在本地**不可自然构造**；要把那一句渲到屏上，
只能按产品自己的机制造一个窗口已饱和的项目（造的是**数据状态**，不是 UI、也不是判据）。

机制（现读 file:line，不是猜）：召回侧 `companion/memory/retriever.py:58-61` 取
`ORDER BY id DESC LIMIT 100`，面板侧 `companion/api/router.py:491-493` 取 `LIMIT 40`
⇒ 事件排在第 41 名之后就"召回得到、面板画不出"，前端 `MemoryPanel.tsx:14` 的 `focusHit` 为假
⇒ `:145-149` 那支 `data-testid="memory-focus-missing"` 画出来。

造法（全部只落在这台服务自己的**副本**上）：
  1. `sqlite3.backup` 从被跟踪库派生 `输出/_scratch/<tag>_copy.db`；
  2. `dm.create_project` 建项目（产品自己的写入口，顺带建 `research_intents` 那行）；
  3. 按 id 递增顺序灌 events：先 3 条「窗口外」旧事件（带稀有词）→ 45 条不含稀有词的填充
     → 2 条「窗口内」新事件（同稀有词）⇒ 面板窗口＝最新 40 条＝2 条内＋38 条填充，3 条旧的必然被挤出；
  4. 桩只有一处：`prepare_context` 的 pid（首轮 None→SEED），与轮 259/263/264 同一形状。
     检索仍只桩 `engine.search_for_intent`（止住真检索＝零配额），`LLM_MOCK=1`＝产品自带离线通道。

SRV 判据（跑前写死；不过就不起服务）
  R0 被跟踪库 sha256[:16] 在派生副本之前取一次并写进 handoff（跑后由屏面仪器回读对账）。
  R1 面语义自证：**现调** `router.list_memories(SEED)` ⇒ 窗口必须恰好 40 条、3 条旧 id 全部不在窗口、
     2 条新 id 全部在窗口。不满足 ⇒ SRV_RC=2（造错了，别拿它出结论）。
  R2 预测自证（只申报不判红）：`retriever.retrieve(SEED, 稀有词, k=8)` 里带 id 的那些必须同时出现
     「窗口内」与「窗口外」两种目标；若两种缺一种，打印申报 ⇒ 屏面那一腿会按自己的牙判"构造不出来"。
  R3 唯一性自证：SEED 项目 id 在副本的 projects 里恰好 1 行，且 events 计数 == 50。
退出码：0 起服务（前面三门全过）／2 任一门不过。
用法（逐字，两臂各一条）：
  PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_missing_server_r265.py --tag r265m --port 8231
  PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_missing_server_r265.py --tag r265n --port 8232
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import pathlib
import sqlite3
import sys

os.environ.setdefault("LLM_MOCK", "1")

mimetypes.init()
for _ext, _mt in ((".js", "application/javascript"), (".mjs", "application/javascript"),
                  (".css", "text/css"), (".svg", "image/svg+xml"), (".json", "application/json"),
                  (".woff2", "font/woff2"), (".png", "image/png")):
    mimetypes.add_type(_mt, _ext)

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
TRK = REPO / "data" / "yanban.db"
SCR = ROOT / "输出" / "_scratch"


def flag(name, default):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


TAG = flag("--tag", "r265m")
COPY = SCR / (TAG + "_copy.db")
HANDOFF = SCR / (TAG + "_handoff.json")
TOKEN = "紫色香蕉光谱"                       # 稀有词：填充文本里一个字母都不出现（分词按单字）
OUT_TEXT = f"{TOKEN}的早期一次记录（{TOKEN}旧条目）"
IN_TEXT = f"{TOKEN}的近期一次记录（{TOKEN}新条目）"
N_OUT, N_FILL, N_IN = 3, 45, 2
PANEL_LIMIT = 40                             # router.py:485 默认 limit

sha0 = hashlib.sha256(TRK.read_bytes()).hexdigest()[:16]


def bail(msg: str) -> None:
    print("判读：" + msg + " ⇒ SRV_RC=2", flush=True)
    sys.exit(2)


if COPY.exists():
    COPY.unlink()
src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
dst = sqlite3.connect(str(COPY))
src.backup(dst)
src.close()
dst.close()

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
import companion.db as db_module                        # noqa: E402

db_module.DB_PATH = COPY                                 # 🔴 早于任何产品函数
db_module._CONN = None

import companion.conversation.dialogue_manager as dm    # noqa: E402
from companion.api import router                        # noqa: E402
from companion.memory import retriever                  # noqa: E402
from companion.literature import engine                 # noqa: E402
from companion import knowledge                         # noqa: E402
from companion.paper import downloader                  # noqa: E402

knowledge.KB_ROOT = SCR / "r265_kb"
downloader.PDF_DIR = SCR / "r265_pdf"

SEED = dm.create_project(user_id="default", name=f"{TOKEN}补检索")
conn = db_module.get_conn()
# 🔴 现读基线：`create_project` 自己会写一行 `project_created` 事件（dialogue_manager.py:46）
#    ⇒ 期望值从这里取，不写死 50（首跑 R3 就是被这一行判红的：51 ≠ 50，留档 `输出/_logs/r265_server_m.log`）
n_base = conn.execute("SELECT COUNT(*) c FROM events WHERE project_id=?", (SEED,)).fetchone()["c"]


def put(kind: str, summary: str) -> int:
    cur = conn.execute("INSERT INTO events (project_id, kind, summary, detail_json, created_at) "
                       "VALUES (?,?,?,?,?)", (SEED, kind, summary, "{}", db_module.utcnow()))
    return int(cur.lastrowid)


out_ids = [put("state_change", OUT_TEXT + f"#{i}") for i in range(N_OUT)]
for i in range(N_FILL):
    put("transition", f"阶段推进 {i} 次：文献筛选与归纳的常规记录")
in_ids = [put("state_change", IN_TEXT + f"#{i}") for i in range(N_IN)]
conn.commit()

n_seed = conn.execute("SELECT COUNT(*) c FROM events WHERE project_id=?", (SEED,)).fetchone()["c"]
n_proj = conn.execute("SELECT COUNT(*) c FROM projects WHERE id=?", (SEED,)).fetchone()["c"]
if n_proj != 1:
    bail("R3 SEED 项目在 projects 里不是恰好 1 行：" + str(n_proj))
if n_seed - n_base != N_OUT + N_FILL + N_IN:
    bail("R3 这一跑造的增量对不上：跑前 %d 行、跑后 %d 行、应当 +%d" % (n_base, n_seed, N_OUT + N_FILL + N_IN))

win = [int(m["id"]) for m in router.list_memories(SEED)["memories"]]
if len(win) != PANEL_LIMIT:
    bail("R1 面板窗口不是 40 条：" + str(len(win)))
if any(i in win for i in out_ids):
    bail("R1 那三条旧事件仍在窗口里 ⇒ 造法没把它挤出窗口，缺失态没有对象")
if not all(i in win for i in in_ids):
    bail("R1 那两条新事件没全在窗口里 ⇒ 正向对照（命中态）没有对象")

recalled = [int(m["id"]) for m in retriever.retrieve(SEED, TOKEN, k=8) if isinstance(m.get("id"), int)]
pred_out = [i for i in recalled if i not in win]
pred_in = [i for i in recalled if i in win]
R2_OK = bool(pred_out) and bool(pred_in)
print("SRV R1/R3 通过｜SEED=" + SEED + " 窗口 40 条｜窗口外旧 id=" + str(out_ids) +
      " 窗口内新 id=" + str(in_ids), flush=True)
print("SRV R2 预测自证（retrieve 用稀有词、k=8）：召回带 id 的 " + str(recalled) +
      " ⇒ 预计窗口外 " + str(pred_out) + "／窗口内 " + str(pred_in) +
      ("（两态齐备）" if R2_OK else "（**缺一种**）"), flush=True)
if not (pred_out and pred_in):
    bail("R2 预测自证：召回里两种目标没齐（窗口外 " + str(pred_out) + "／窗口内 " + str(pred_in) +
         "）⇒ 造完的项目在这一跑撑不起两态，别起服务")

_real_prepare_context = dm.prepare_context


def prepare_context_pinned(user_text: str, project_id=None):
    """唯一的桩：首轮（pid 为假值）落到 SEED。其余一律原样转调真函数。"""
    if not project_id:
        project_id = SEED
    return _real_prepare_context(user_text, project_id)


dm.prepare_context = prepare_context_pinned

HANDOFF.write_text(json.dumps({
    "target": SEED, "copy": str(COPY), "tracked_sha16_before": sha0, "token": TOKEN,
    "outside_ids": out_ids, "inside_ids": in_ids, "panel_window": len(win),
    "events_seeded": n_seed, "events_before_seed": n_base,
    "predicted_recall": {"ids": recalled, "outside": pred_out, "inside": pred_in},
    "stub": "只包 dialogue_manager.prepare_context 的 pid 参数（首轮 None→SEED）＋ engine.search_for_intent 止真检索",
    "why": "S3 读到本地种群不可自然构造缺失态（0/16）⇒ 按产品机制（召回 100 vs 面板 40）造窗口已饱和的项目"},
    ensure_ascii=False, indent=2), "utf-8")

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(flag("--port", "8231"))
    print(f"[r265-missing-pair] LLM_MOCK={os.environ['LLM_MOCK']} 副本={COPY.name} 主库跑前 sha16={sha0} "
          f"SEED={SEED} 端口 {port}｜桩＝prepare_context 的 pid 一处（handoff: {HANDOFF.name}）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")

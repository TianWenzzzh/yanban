# -*- coding: utf-8 -*-
"""轮 259 呈现面夹具服务：把**被跟踪库里那两个真有同文 `state_change` 的项目**渲到记忆面板上。

为什么还要再出一张图（本轮唯一的动机）：轮 258 的图里那一对逐字相同的行是「记住」点两次造的，
不是未决 41/42 那两个 `state_change` 项目。我在轮 258 的落档里把这条写成了收窄——
"它们在屏上同样不可区分"是由"渲染段对所有行只有一条 `items.map`、无按 kind 折叠"**推**出来的推断，不是照片。
这一轮就是去把那张照片拍出来，或者拍到相反的结果然后**公开撤回那句推断**。

出处＝v18 接棒件 §2 预登记的轮 259 Step 1（逐字照走 T0/T1）。

T0 现读（跑前写死，不是抄本文）：
  `webui/src/pages/Companion.tsx` 里 `setProjectId` **只有一个写点**：`:377` `if (d.project_id) setProjectId(d.project_id)`
  （`useState` 在 `:123`）；请求体 `:441`/`:497` 都带 `project_id: projectId` ⇒ 首轮它是 `null`。
  服务端解析 pid 的**唯一**落点：`companion/conversation/dialogue_manager.py:162-168`
  `prepare_context(user_text, project_id)` 里 `if not project_id: project_id = create_project(name=user_text[:24])`，
  给了 pid 但库里没有 ⇒ `raise ValueError`（`:167-168`）；`prepare_turn:308-311` 只是转调它。
  ⇒ UI 侧没有"选一个已存在项目"的入口，只能从服务端这一侧把首轮落到指定 pid。

🔴 本轮**只多桩一处**（预登记里说"找不到干净桩点就判 RC=2、不许为出图改前端"）：
  包一层 `dialogue_manager.prepare_context`：**只在传进来的 pid 为假值时**换成 TARGET pid，其余原样转调真函数。
  被桩的那一格只有"这一轮属于哪个项目"；意图读取、历史、`add_message`、转移、闸门链、清洗、渲染、
  `/memory/{pid}/all` 全部是产品代码在跑，**面板上的数据全部来自产品路由与产品库里的真行**。
  代价照写：这一轮会往 TARGET 项目里**真写**一条 user 消息（可能再带派生事件）⇒ 副本上的行数会比
  跑前多，跑前跑后各数一次并申报（🔴 这是副本，被跟踪库一个字节都不碰）。

数据源＝被跟踪库的 `sqlite3.backup` 副本（不是主库，也不是空库）。TARGET/CONTROL 的 pid **现读**
`输出/_scratch/r257_transition_pair.json` 的 `pair_projects`（不手抄），CONTROL 从副本里挑一个
"按 (tag,text,分钟串) 归组后没有任何重复组"的项目。零真检索（只桩 `engine.search_for_intent`）、
零模型调用（`LLM_MOCK=1` 是产品自带离线通道）。

判据不在这个文件里（本文件只出货＋落 handoff），在 `ui_verify_r259_state_pair.mjs` 文件头，跑前写死。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_state_pair_server_r259.py [端口]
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
    """轮 260 加的开关：`--pair-index 1` 拍种群里的第二个项目，`--tag r260` 换落点名。
    默认值就是轮 259 那一跑，不加参数 ⇒ 旧读数可复现。"""
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


TAG = flag("--tag", "r259")
PAIR_INDEX = int(flag("--pair-index", "0"))
COPY = SCR / (TAG + "_copy.db")
HANDOFF = SCR / (TAG + "_handoff.json")
PAIRS = SCR / "r257_transition_pair.json"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

sha0 = hashlib.sha256(TRK.read_bytes()).hexdigest()[:16]


def bail(msg: str) -> None:
    """起跑门不过一律 RC=2（仪器/夹具没接上），别用 SystemExit(str)——那个退出码是 1，会被读成别的。"""
    print("判读：" + msg + " ⇒ SRV_RC=2", flush=True)
    sys.exit(2)


import companion.db as db_module                        # noqa: E402  🔴 下面立刻钉副本，早于任何产品函数

con = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
dst = sqlite3.connect(str(COPY))
con.backup(dst)
con.close()
dst.close()

# ---------------- 现读 TARGET / CONTROL（键名与判据口径都照轮 258 那把尺） ----------------
pair_projects = json.loads(PAIRS.read_text("utf-8")).get("pair_projects") or []
if not pair_projects:
    bail("RC=2 现读不到 pair_projects ⇒ 不猜 pid")

rc = sqlite3.connect("file:" + COPY.as_posix() + "?mode=ro", uri=True)
rc.row_factory = sqlite3.Row
projects = [r["id"] for r in rc.execute("SELECT id FROM projects ORDER BY id")]
names = {r["id"]: r["name"] for r in rc.execute("SELECT id, name FROM projects")}


def minute(s: str) -> str:
    return (s or "")[5:16].replace("T", " ")            # 逐字照 MemoryPanel.tsx:179


def dup_ids(pid: str) -> list:
    rows = rc.execute("SELECT id, kind, summary, created_at FROM events WHERE project_id=? "
                      "ORDER BY id DESC LIMIT 40", (pid,)).fetchall()
    groups: dict = {}
    for r in rows:
        groups.setdefault((r["kind"], (r["summary"] or "")[:200], minute(r["created_at"])), []).append(int(r["id"]))
    return [v for v in groups.values() if len(v) > 1]


missing = [p for p in pair_projects if p not in projects]
if missing:
    bail("RC=2 副本里找不到 pair_projects 这些项目：" + str(missing))
if PAIR_INDEX >= len(pair_projects):
    bail("RC=2 --pair-index 越界：" + str(PAIR_INDEX) + "／种群只有 " + str(len(pair_projects)) + " 个项目")
TARGET = pair_projects[PAIR_INDEX]
target_groups = dup_ids(TARGET)
if not target_groups:
    bail("RC=2 副本里 TARGET 项目已经没有同文组了 ⇒ 这一腿没有对象，先量副本为什么变了")
CONTROL = next((p for p in projects if not dup_ids(p)), "")
if not CONTROL:
    bail("RC=2 副本里挑不出" + '"' + "无同文组" + '"' + "的项目 ⇒ 正对照没对象，读数会自证不过")
state_change_ids = [i for g in target_groups for i in g]
rc.close()

db_module.DB_PATH = COPY
db_module._CONN = None

import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

knowledge.KB_ROOT = SCR / "r259_kb"
downloader.PDF_DIR = SCR / "r259_pdf"

A = {"id": "sp-a", "title": "Graph neural networks for anomaly detection",
     "abstract": "This paper surveys graph based anomaly detection on public benchmarks and "
                 "reports recall under unified evaluation protocols.",
     "citation_count": 120, "year": 2023, "open_access": True}
B = {"id": "sp-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines.",
     "citation_count": 8, "year": 2021, "open_access": True}


def stub_search(intent, limit=8):
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"sp-a-{suffix}"}, {**B, "id": f"sp-b-{suffix}"}]


engine.search_for_intent = stub_search                      # 只为止住真检索（配额），不改任何呈现逻辑

import companion.conversation.dialogue_manager as dm        # noqa: E402

_real_prepare_context = dm.prepare_context
STUB_LOG: list = []


def prepare_context_pinned(user_text: str, project_id=None):
    """唯一的桩：首轮（pid 为假值）落到 TARGET。其余一律原样转调真函数。"""
    if not project_id:
        STUB_LOG.append({"was": project_id, "pinned_to": TARGET})
        project_id = TARGET
    return _real_prepare_context(user_text, project_id)


dm.prepare_context = prepare_context_pinned

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

HANDOFF.write_text(json.dumps({
    "target": TARGET, "target_name": names.get(TARGET, ""), "control": CONTROL,
    "control_name": names.get(CONTROL, ""), "copy": str(COPY), "tracked_sha16_before": sha0,
    "pair_projects": pair_projects, "target_dup_groups": target_groups,
    "target_state_change_ids": state_change_ids, "projects": len(projects),
    "stub": "只包 dialogue_manager.prepare_context 的 pid 参数（首轮 None→TARGET），别的全照跑"},
    ensure_ascii=False, indent=2), "utf-8")

if __name__ == "__main__":
    port = int(flag("--port", sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].isdigit() else "8197"))
    print(f"[r259-state-pair] LLM_MOCK={os.environ['LLM_MOCK']} 副本={COPY} 主库跑前 sha16={sha0} "
          f"TARGET={TARGET}（同文组 {len(target_groups)} 个，行 id {state_change_ids}）CONTROL={CONTROL} "
          f"端口 {port}｜桩＝prepare_context 的 pid 一处（handoff: {HANDOFF.name}）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")

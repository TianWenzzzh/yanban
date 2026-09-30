# -*- coding: utf-8 -*-
"""轮 183 B1 取证夹具服务：本地起一个**检索走桩**的 leader，用来目视验收证据底座计数条。

为什么要在本地演（与 force_outage_ui_server.py 同族）：
① 计数条要同时看到三种形状——「后端给了数」「后端没这个数（未记录）」「库里确实是零」，
   真跑检索既花配额又给不出反问轮那一半；
② 判据要三方对账：DOM 上的数字 == 页面真收到的 meta/done.evidence_basis == 夹具写死的期望值。

🔴 两处本会话踩过的坑，这版按现场读数改过：
 · 浏览器每一页自己建项目（`Companion.tsx:72` 的 projectId 只在 React state 里，没有 URL/localStorage
   能把它带进来），所以**不能在服务启动时往另一个项目里种料**——那样库内两格的真值就是 0，
   首跑正是这样被判红的（library_pdfs=0、search_stored=0）。改成"首次检索那一刻，按 intent.project_id
   现种"，才是浏览器真正在用的那个项目。
 · 跨项目复用同一批 paper id 会撞 `papers.id` 主键 ⇒ 整次入库被打成 0（首跑就是这么把
   search_stored 打成 0 的，不是产品缺陷，是夹具的错）。种到同一个项目里，去重路径才走得通。

只在**本进程内**换掉 search_for_intent 并把 DB/KB/PDF 目录指到临时目录，不改任何产品代码，
也绝不碰仓库里那份被跟踪的 data/yanban.db。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_basis_fixture_server_r183.py [端口]
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile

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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r183basis-"))

import companion.db as db_module                      # noqa: E402
import companion.knowledge as knowledge                # noqa: E402
from companion.paper import downloader                 # noqa: E402
from companion.literature import engine                # noqa: E402

db_module.DB_PATH = TMP / "fixture.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

from companion.memory import paper_memory              # noqa: E402

P1 = {"id": "fx-1", "title": "Visual phishing detection with image embeddings",
      "abstract": "We embed URLs and train a classifier over 50k labelled pages."}
P2 = {"id": "fx-2", "title": "A survey of URL reputation features", "abstract": "   "}
P3 = {"id": "fx-3", "title": "Lightweight phishing detectors on laptops",
      "abstract": "A CPU-only baseline runs on a thin client and reports recall."}
P4 = {"id": "fx-4", "title": "Contrastive learning for URL classification",
      "abstract": "Contrastive pairs over URL tokens improve few-shot triage."}
P5 = {"id": "fx-5", "title": "Zero-day phishing domain detection at scale",
      "abstract": "Newly registered domains are scored before content exists."}
P6 = {"id": "fx-6", "title": "Browser-side features for fraudulent site triage",
      "abstract": "DOM timing and certificate signals collected in-page."}
HIT = [P1, P2, P3, P4, P5, P6]

_seeded: list[str] = []

# 浏览器第一轮建项目 → 含糊句判成反问轮（不检索，库内两格 = 真零）；
# 第二轮放行 → 桩在这里先按本项目种 2 篇（1 篇有摘要且有 PDF、1 篇摘要空白），
# 再"返回 6 篇"，其中那 2 篇同名 ⇒ 去重吃掉 2 ⇒ 真入库 4。
EXPECT = {
    "clarify": {"search_engine_returned": None, "search_stored": None,
                "off_topic_dropped": None, "query_variants": None,
                "library_pdfs": 0, "library_abstracts": 0},
    "rich": {"search_engine_returned": 6, "search_stored": 4,
             "off_topic_dropped": 1, "query_variants": 2,
             "library_pdfs": 1, "library_abstracts": 5},
}


def stub_search(intent, limit: int = 8):
    pid = intent.project_id
    if pid not in _seeded:
        _seeded.append(pid)
        paper_memory.save_many(pid, [P1, P2])
        out = downloader.PDF_DIR / pid
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{P1['id']}.pdf").write_bytes(b"%PDF-1.4 fixture")
    intent.extra["query_variants"] = 2
    intent.extra["off_topic_dropped"] = 1
    return list(HIT)


engine.search_for_intent = stub_search

# 🔴 别学"往 leader.app 上加一条 /_fixture 路由"：leader.py 末尾把 webui/dist 挂在 "/" 上，
#    Starlette 按注册顺序匹配，后加的路由永远排在 mount 之后 ⇒ 请求被静态目录吃掉（实测 404）。
#    期望值写成文件，由 CDP 判据直接读。
EXPECT_FILE = pathlib.Path(__file__).resolve().parent / "_r183_fixture_expect.json"
EXPECT_FILE.write_text(json.dumps({"seeded_projects": _seeded, "expect": EXPECT},
                                  ensure_ascii=False, indent=2), encoding="utf-8")

import uvicorn                                               # noqa: E402
import leader                                                # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8163
    print(f"[r183-basis] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"PDF_DIR={downloader.PDF_DIR} 端口 {port} 期望文件={EXPECT_FILE}", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")

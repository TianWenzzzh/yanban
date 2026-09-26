"""本地起一个「所有检索源都挂掉」的 leader，用来取证降级提示是否真的渲染出来。

为什么要在本地演：线上没法安全地制造全体 provider 同时失败（真去撞限流既不可靠也会污染实例），
而那句「这轮文献检索没成功，下面的话暂时没有文献依据」如果从没被眼睛看过，
就等于只写了个单测然后宣称 UI 存在（本项目定过的规矩：渲染产物必须亲眼看图）。

只在**本进程内**把 provider 的 search 换成抛错，不改任何产品代码、不写任何文件。
用法：PYTHONUTF8=1 .venv/Scripts/python.exe 输出/scripts/force_outage_ui_server.py [端口]
"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("LLM_MOCK", "1")          # 回复走 MOCK 通道，取证只关心检索降级这一件事
# Windows 的 mimetypes 会把 .js 报成 text/plain，StaticFiles 照着发就让浏览器拒收 ES module
# （云上 Linux 没这问题）。这是取证环境的事，只在这里补，不改产品代码。
import mimetypes                                                 # noqa: E402

mimetypes.init()
for _ext, _mt in ((".js", "application/javascript"), (".mjs", "application/javascript"),
                  (".css", "text/css"), (".svg", "image/svg+xml"), (".json", "application/json"),
                  (".woff2", "font/woff2"), (".png", "image/png"), (".webp", "image/webp")):
    mimetypes.add_type(_mt, _ext)

REPO = r"E:\AIC智能体迁移包\code\yanban"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from companion.literature.providers import base as pbase            # noqa: E402
from companion.literature.providers.crossref_arxiv import (         # noqa: E402
    ArxivProvider, CrossrefProvider)
from companion.literature.providers.openalex import OpenAlexProvider        # noqa: E402
from companion.literature.providers.semantic_scholar import (               # noqa: E402
    SemanticScholarProvider)


async def dead(self, query, limit=10):
    raise pbase.ProviderUnavailable(self.name, "HTTP 429 (UI 取证用的人工故障)")


for _cls in (CrossrefProvider, ArxivProvider, OpenAlexProvider, SemanticScholarProvider):
    _cls.search = dead

import uvicorn                                                      # noqa: E402
import leader                                                       # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8137
    print(f"[force_outage] 四个源全部人工失效，LLM_MOCK={os.environ['LLM_MOCK']}，端口 {port}", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")

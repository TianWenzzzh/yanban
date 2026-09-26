r"""本地起一个只读静态服务器：渲 webui/dist，并用**线上真取回的** /stats 两份 JSON 应答。

为什么要有它：改完图型必须先看见再部署（红线：渲染给人看的东西要亲眼看图），
而线上此刻还跑着轮 130 那份、探针在跑又不许部署。所以拿线上真数据在本地渲一份，
数据面与线上同口径，只有前端是新的。

零第三方依赖；只读，不写任何文件；端口挑冷门的（多会话并行共用机器）。
"""
from __future__ import annotations

import http.server
import json
import pathlib
import sys

DIST = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\webui\dist")
STATS = {
    "/stats/bench": pathlib.Path(r"C:\Users\Public\stats_bench.json"),
    "/stats/quality": pathlib.Path(r"C:\Users\Public\stats_quality.json"),
}
PORT = 8931


class Handler(http.server.SimpleHTTPRequestHandler):
    # 🔴 Windows 的注册表把 .js 报成 text/plain，浏览器对 module script 做严格 MIME 检查
    #    ⇒ 整页白屏且**没有任何报错**。本地渲 SPA 必须自己钉 extension_map。
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".css": "text/css",
        ".html": "text/html",
        ".svg": "image/svg+xml",
        ".json": "application/json",
        ".woff2": "font/woff2",
    }

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(DIST), **kw)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in STATS:
            body = STATS[path].read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/__probe__":   # 自检：证明这份服务器真的会读那两份 JSON
            n = {k: len(json.loads(v.read_text(encoding="utf-8"))) for k, v in STATS.items()}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(n).encode())
            return
        super().do_GET()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    if not DIST.exists():
        print(f"找不到 dist：{DIST}（先跑 npx vite build）")
        sys.exit(2)
    print(f"serving {DIST} on http://127.0.0.1:{PORT}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

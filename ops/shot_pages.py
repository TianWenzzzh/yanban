"""批量 headless 截图：把「渲染给人看的页面」变成一条不会自欺的命令。

为什么要有它（轮 142 的两个静默失真）：那批截图四张里三张字节完全相同——
① URL 拼接把路由参数丢了（`?page=` 空值），整批渲成默认页；② 复用同一个 `--user-data-dir`，
上一张里前端写进 localStorage 的主题开关带进了下一张，名义"浅色"的那张其实渲成深色。
两种都**不报错、退出码 0**。所以这台仪器把两条教训做成结构：URL 由 (base, page, theme) 参数
拼（不手抄字符串），每张一个独立 profile，跑完**先看字节是否彼此不同**——相同就 RC=2。

用法：
  PYTHONUTF8=1 python 输出/scripts/shot_pages.py --base http://127.0.0.1:8931 \
      --outdir code/yanban/docs/evidence --prefix g136 --pages history,settings,data --themes light,dark
  深色走 `dark=1`（App.tsx 的 readQuery），浅色不写该参数；本地渲产品 dist 时先起
  `serve_local_dist.py`（🔴 它自己钉了 extension_map，Windows 注册表把 .js 报成 text/plain 会白页）。
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
FLAGS = ["--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--run-all-compositor-stages-before-draw", "--virtual-time-budget=9000"]


def shoot(edge: str, url: str, out: pathlib.Path, w: int, h: int) -> int:
    profile = tempfile.mkdtemp(prefix="shotprofile-")     # 每张独立：不共享 localStorage
    try:
        p = subprocess.run([edge, *FLAGS, f"--window-size={w},{h}", f"--user-data-dir={profile}",
                            f"--screenshot={out}", url], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return p.returncode
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--pages", required=True, help="逗号分隔的路由名，如 history,settings,data")
    ap.add_argument("--themes", default="light,dark")
    ap.add_argument("--size", default="1280,1600")
    ap.add_argument("--edge", default="")
    a = ap.parse_args()

    edge = a.edge or next((p for p in EDGE if pathlib.Path(p).is_file()), "")
    if not edge:
        print("判读：找不到 Edge ⇒ 不出图（RC=2）")
        return 2
    w, h = (int(x) for x in a.size.split(","))
    if w < 500:
        print(f"判读：宽 {w}px 低于 `png_right_edge` 的可靠下限 500px ⇒ 拒跑，"
              "免得产出一批仪器自己都不认的图（RC=2）")
        return 2
    out = pathlib.Path(a.outdir).expanduser().resolve()   # 🔴 必须绝对：Edge 对相对 --screenshot
    out.mkdir(parents=True, exist_ok=True)                #    路径不出文件也不报错（实测 RC=0 零产物）

    made, rc_all = [], 0
    for page in [p for p in a.pages.split(",") if p]:
        for theme in [t for t in a.themes.split(",") if t]:
            q = {"page": page}
            if theme == "dark":
                q["dark"] = "1"
            url = f"{a.base.rstrip('/')}/?{urllib.parse.urlencode(q)}"
            name = f"{a.prefix}_{page}_{theme}.png"
            dest = out / name
            rc = shoot(edge, url, dest, w, h)
            if not dest.is_file():
                print(f"[!] {name} 没落盘（Edge RC={rc}）⇒ 这台仪器没出图")
                rc_all = 2
                continue
            b = dest.read_bytes()
            made.append((name, len(b), hashlib.sha256(b).hexdigest()[:12], url))
            print(f"{name}｜{len(b)} 字节｜sha {hashlib.sha256(b).hexdigest()[:12]}｜{url}")

    dup = {s for _, _, s, _ in made if [x[2] for x in made].count(s) > 1}
    if made and len(dup) == 0:
        print(f"判读：{len(made)} 张，两两 sha 不同 ⇒ 路由与主题各归各位（RC=0）")
    else:
        print(f"判读：{len(made)} 张里有重复 sha {sorted(dup) or '（一张都没出）'} ⇒ "
              "整批渲成同一页或同一主题，这批图**作废**，先修 URL/profile 再谈产品（RC=2）")
        rc_all = 2
    return rc_all


if __name__ == "__main__":
    sys.exit(main())

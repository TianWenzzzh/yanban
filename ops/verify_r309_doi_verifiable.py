#!/usr/bin/env python3
"""轮 309 业务验收③：把线上那发返回的三颗 DOI **逐颗回库核验**，并比题名是否与产物一致。

为什么这台不是多余：产物里写「题名＋DOI」是我们自己说的；只有拿 DOI 回到 Crossref 再取一次元数据，
才叫"可核验"。判线（跑前写死）：
  D1 每颗 DOI 在 Crossref 都能取到记录（HTTP 200）
  D2 库里的题名与产物里那行的题名**归一后互为前缀**（长度差 0——出版方偶有大小写/撇号差异，按归一化比）
  D3 库里确有年份与作者字段（验收原话点名的三项：题名、作者、年份，DOI 之外不许缺）
退出码：0=三颗全过｜3=有一颗不过（把哪颗、差在哪印出来）。
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
ANSWER = ROOT / "输出" / "证据" / "轮309" / "线上应答原样_全修复后.json"
UA = {"User-Agent": "YanbanResearchAgent/1.0 (mailto:yanban-team@example.org)"}


def norm(s: str) -> str:
    return re.sub(r"\W+", "", (s or "").lower())


def product_lines() -> list[tuple[str, str]]:
    """从线上那发的产物里取 (题名, DOI) 对——**读产物本身**，不在脚本里重抄一遍条目。"""
    doc = json.loads(ANSWER.read_bytes().decode("utf-8", "replace"))
    texts = []
    for p in doc["result"].get("products") or []:
        for it in p.get("dataItems") or []:
            if (it.get("type") or it.get("kind")) == "text":
                texts.append(it["text"])
    body = "\n".join(texts)
    pairs = re.findall(r"\d+\.\s+\*\*(.+?)\*\*\n\s+\[.*?\].*?｜\s*(10\.[^\s｜]+)", body)
    return pairs


def main() -> int:
    pairs = product_lines()
    print("D0|从线上产物里取到 %d 对（题名, DOI）" % len(pairs), flush=True)
    if len(pairs) < 3:
        print("D0|🔴 产物里凑不满 3 对 ⇒ 这一格失去分母，AC_RC=3", flush=True)
        return 3
    problems = []
    for title, doi in pairs[:3]:
        req = urllib.request.Request("https://api.crossref.org/works/" + doi, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                meta = json.loads(r.read().decode("utf-8", "replace"))["message"]
        except Exception as e:  # noqa: BLE001
            problems.append("D1|%s 取不到记录（%r）" % (doi, e))
            continue
        lib_title = (meta.get("title") or [""])[0]
        year = ((meta.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        authors = meta.get("author") or []
        a_ok = bool(authors) and all(("family" in a or "name" in a) for a in authors)
        nt, nl = norm(title), norm(lib_title)
        prefix_ok = bool(nt) and bool(nl) and (nt.startswith(nl) or nl.startswith(nt))
        line = ("D2|%s ｜ 产物题名=%s ｜ 库题名=%s ｜ 题名一致=%s ｜ 年份=%s ｜ 作者 %d 位=%s"
                % (doi, title[:44], lib_title[:44], prefix_ok, year, len(authors), a_ok))
        print(line, flush=True)
        if not prefix_ok:
            problems.append("D2|%s 题名对不上" % doi)
        if not year or not a_ok:
            problems.append("D3|%s 缺年份或作者字段" % doi)
    for p in problems:
        print("FAIL|%s" % p, flush=True)
    print("AC_RC=%d" % (0 if not problems else 3), flush=True)
    return 0 if not problems else 3


if __name__ == "__main__":
    sys.exit(main())

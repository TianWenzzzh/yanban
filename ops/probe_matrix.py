"""对比表探针：真实对话 → 只用摘要抽一次 → 下载并解析 OA 全文后再抽一次 → 报填充率与落地复核。

用法：python 输出/scripts/probe_matrix.py [base_url] [尝试下载全文的篇数]
退出码 0 = 表非空且没有任何"编造"单元格；非 0 = 功能不可用或闸门漏了。
"""
from __future__ import annotations

import os
import pathlib
import sys

import httpx

REPO = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
sys.path.insert(0, str(REPO))
os.environ.pop("LLM_MOCK", None)
from companion.literature import matrix  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://47.114.38.125:8041").rstrip("/")
API = f"{BASE}/companion"
TRY_PDFS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
SAYS = ("我想做多模态钓鱼网站检测，第一次做科研，深度学习学过一点，"
        "目标是三个月内发一篇 SCI，只看 2020 年以后的开放获取论文，我有两块 3080")


def score(rows: list[dict], cols: list) -> tuple[int, int]:
    filled = sum(1 for r in rows for k, _ in cols if r["cells"][k] != matrix.UNKNOWN)
    return filled, len(rows) * len(cols)


def review(c: httpx.Client, pid: str, data: dict, stored: dict) -> int:
    """服务端之外独立重跑落地校验，返回判编造格数。

    本机没有云端 PDF，所以 basis=全文 的行不复核（拿摘要去验全文依据会误报）。
    """
    cols, rejected = data["columns"], 0
    for row in data["rows"]:
        if row.get("basis") == "全文":
            continue
        text = stored.get(row["id"], "")
        for key, label in cols:
            cell = row["cells"][key]
            if cell != matrix.UNKNOWN and matrix.fabricated(cell, text):
                rejected += 1
                print(f"   ✗ 漏网：{row['title'][:32]} · {label} = {cell}")
    return rejected


def main() -> int:
    with httpx.Client(timeout=240.0) as c:
        pid = c.post(f"{API}/project", json={"name": "矩阵探针"}).json()["project_id"]
        turn = c.post(f"{API}/chat", json={"user_text": SAYS, "project_id": pid}).json()
        papers = turn.get("papers") or []
        print(f"1) 对话出论文：state={turn.get('state')} papers={len(papers)}")
        if not papers:
            print("   没有论文 → RED"); return 1

        first = c.post(f"{API}/literature/{pid}/matrix", json={}).json()
        f1, t1 = score(first["rows"], first["columns"])
        print(f"2) 只用摘要：{f1}/{t1} 格有依据 = {f1 / t1:.0%}，全文行={first.get('fulltext_rows')}")

        got = 0
        for p in papers[:TRY_PDFS]:
            if not p.get("open_access"):
                continue
            try:
                r = c.post(f"{API}/paper/fetch-pdf", json={"project_id": pid, "paper": p})
                if r.status_code != 200:
                    continue
                name = pathlib.Path(r.json()["path"]).name
                pr = c.post(f"{API}/paper/{pid}/{name}/parse")
                got += int(pr.status_code == 200)
            except Exception as exc:  # noqa: BLE001 — 下载/解析失败只影响这一篇
                print(f"   全文获取失败 {p.get('title', '')[:30]}: {str(exc)[:60]}")
        print(f"3) 已下载并解析全文：{got} 篇")

        second = c.post(f"{API}/literature/{pid}/matrix", json={}).json()
        f2, t2 = score(second["rows"], second["columns"])
        print(f"4) 接上全文：{f2}/{t2} 格有依据 = {f2 / t2:.0%}，全文行={second.get('fulltext_rows')} "
              f"cached={second.get('cached')}")
        print(f"   填充率变化：{f1 / t1:.0%} → {f2 / t2:.0%}")

        stored = {p.get("id") or p.get("title"): matrix.source_text(p, matrix.full_text(pid, p))
                  for p in c.get(f"{API}/paper/{pid}").json()["papers"]}
        rejected = review(c, pid, second, stored) + review(c, pid, first, stored)
        filled_rows = sum(1 for r in second["rows"] if any(v != matrix.UNKNOWN for v in r["cells"].values()))
        print(f"5) 独立复核：判编造 {rejected} 格；至少填了一格的行 {filled_rows}/{len(second['rows'])}")
        for row in second["rows"][:2]:
            print(f"   · [{row.get('basis')}] {row['title'][:40]}")
            for k, label in second["columns"]:
                if row["cells"][k] != matrix.UNKNOWN:
                    print(f"       {label}：{row['cells'][k]}")
        ok = f2 > 0 and rejected == 0 and filled_rows > 0
        print("   VERDICT=" + ("GREEN" if ok else "RED"))
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

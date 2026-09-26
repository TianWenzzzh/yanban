"""对比表 A/B：同一批论文、同一个模型，只用摘要 vs 接上 PDF 全文，各抽 k 次量填充率与方差。

用法：python 输出/scripts/probe_matrix_ab.py [base_url] [每臂次数 k]
退出码 0 = 两臂都跑通且没有任何"编造"单元格；非 0 = 有漏网或跑不通。
"""
from __future__ import annotations

import os
import pathlib
import statistics as st
import sys

import httpx

REPO = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
sys.path.insert(0, str(REPO))
os.environ.pop("LLM_MOCK", None)
from companion.literature import matrix  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://47.114.38.125:8041").rstrip("/")
K = int(sys.argv[2]) if len(sys.argv) > 2 else 3
API = f"{BASE}/companion"
SAYS = ("我想做多模态钓鱼网站检测，第一次做科研，深度学习学过一点，"
        "目标是三个月内发一篇 SCI，只看 2020 年以后的开放获取论文，我有两块 3080")


def post(c: httpx.Client, url: str, **kw):
    """重启窗口里可能拿到空 body，重试两次再说。"""
    for attempt in range(3):
        r = c.post(url, **kw)
        try:
            return r.json()
        except Exception:  # noqa: BLE001
            print(f"   （{url} 第{attempt + 1}次返回非 JSON，status={r.status_code}，重试）")
    raise RuntimeError(f"{url} 连续返回非 JSON")


def get(c: httpx.Client, url: str, **kw):
    for attempt in range(3):
        r = c.get(url, **kw)
        try:
            return r.json()
        except Exception:  # noqa: BLE001
            print(f"   （{url} 第{attempt + 1}次返回非 JSON，status={r.status_code} body={r.text[:40]!r}，重试）")
    raise RuntimeError(f"{url} 连续返回非 JSON")


def arm(c: httpx.Client, pid: str, deep: bool, srcs: dict[str, dict[str, str]]) -> tuple[list[float], int]:
    """落地复核只用与服务端一致的原文：本机没有云端 PDF，所以 basis=全文 的行跳过复核（如实报数）。"""
    rates, rejected, skipped = [], 0, 0
    for i in range(K):
        data = post(c, f"{API}/literature/{pid}/matrix",
                    params={"fresh": 1, "deep": 1 if deep else 0}, json={})
        rows, cols = data["rows"], data["columns"]
        filled = sum(1 for r in rows for k, _ in cols if r["cells"][k] != matrix.UNKNOWN)
        rates.append(filled / max(1, len(rows) * len(cols)))
        for r in rows:
            if r.get("basis") == "全文":
                skipped += 1
                continue
            src = srcs[deep].get(r["id"], "")
            for k, _ in cols:
                cell = r["cells"][k]
                if cell != matrix.UNKNOWN and matrix.fabricated(cell, src):
                    rejected += 1
                    print(f"   ✗ 漏网 {r['title'][:28]}：{cell}")
        print(f"   {'全文臂' if deep else '摘要臂'} 第{i + 1}次：{filled}/{len(rows) * len(cols)} = "
              f"{rates[-1]:.0%}，全文行={data.get('fulltext_rows')}，跳过复核 {skipped} 行")
    return rates, rejected


def main() -> int:
    with httpx.Client(timeout=240.0) as c:
        pid = post(c, f"{API}/project", json={"name": "矩阵A/B"})["project_id"]
        turn = post(c, f"{API}/chat", json={"user_text": SAYS, "project_id": pid})
        papers = turn.get("papers") or []
        print(f"1) 对话出论文：{len(papers)} 篇")
        if not papers:
            return 1

        parsed = 0
        for p in papers[:5]:
            if not p.get("open_access"):
                continue
            r = c.post(f"{API}/paper/fetch-pdf", json={"project_id": pid, "paper": p})
            if r.status_code != 200:
                continue
            name = pathlib.Path(r.json()["path"]).name
            parsed += int(c.post(f"{API}/paper/{pid}/{name}/parse").status_code == 200)
        print(f"2) 已下载并解析全文：{parsed} 篇")

        stored = get(c, f"{API}/paper/{pid}")["papers"]
        srcs = {False: {p.get("id") or p.get("title"): matrix.source_text(p) for p in stored},
                True: {p.get("id") or p.get("title"): matrix.source_text(p, matrix.full_text(pid, p))
                       for p in stored}}

        print("3) 臂 A：只用摘要")
        ra, ja = arm(c, pid, False, srcs)
        print("4) 臂 B：接上全文")
        rb, jb = arm(c, pid, True, srcs)
        print(f"摘要臂 均值 {st.mean(ra):.0%} 单次={['%.0f%%' % (x * 100) for x in ra]} 判编造 {ja}")
        print(f"全文臂 均值 {st.mean(rb):.0%} 单次={['%.0f%%' % (x * 100) for x in rb]} 判编造 {jb}")
        print(f"差值 {st.mean(rb) - st.mean(ra):+.0%}；臂内极差 摘要 {max(ra) - min(ra):.0%}、"
              f"全文 {max(rb) - min(rb):.0%}")
        bad = ja + jb
        print("   VERDICT=" + ("RED" if bad else "GREEN"))
        return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

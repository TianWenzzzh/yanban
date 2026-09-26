"""综述报告探针：真实对话 → 对比表 → 一键综述 → 独立复核引用完整性 + 知识库落盘。

用法：python 输出/scripts/probe_report.py [base_url]
退出码 0 = 五节齐全、无越界角标、无检索结果之外的标题、笔记已进知识库并可被论文笔记反向链接。
"""
from __future__ import annotations

import os
import pathlib
import re
import sys

import httpx

REPO = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
sys.path.insert(0, str(REPO))
os.environ.pop("LLM_MOCK", None)
from companion.conversation import mentor  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://47.114.38.125:8041").rstrip("/")
API = f"{BASE}/companion"
SAYS = ("我想做多模态钓鱼网站检测，第一次做科研，深度学习学过一点，"
        "目标是三个月内发一篇 SCI，只看 2020 年以后的开放获取论文，我有两块 3080")
WANT_SECTIONS = ["研究背景与问题", "相关工作分类", "方法对比", "研究空白与可切入方向", "下一步建议"]


def _sections(body: str) -> dict[str, str]:
    """把 markdown 切成 {节标题: 正文}，用来逐字比对哪几节被动过。"""
    out: dict[str, str] = {}
    for i, chunk in enumerate(re.split(r"^## ", body or "", flags=re.M)):
        if i == 0:
            continue
        head, _, rest = chunk.partition("\n")
        out[head.strip()] = rest
    return out


def main() -> int:
    bad = 0
    with httpx.Client(timeout=240.0) as c:
        pid = c.post(f"{API}/project", json={"name": "综述探针"}).json()["project_id"]
        turn = c.post(f"{API}/chat", json={"user_text": SAYS, "project_id": pid}).json()
        papers = turn.get("papers") or []
        print(f"1) 对话：papers={len(papers)} state={turn.get('state')}")
        if not papers:
            print("   没有论文 → RED"); return 1

        mx = c.post(f"{API}/literature/{pid}/matrix", json={}).json()
        print(f"2) 对比表：{len(mx['rows'])} 行 × {len(mx['columns'])} 列")

        rep = c.post(f"{API}/report/{pid}").json()
        body = rep.get("body", "")
        print(f"3) 综述：ok={rep.get('ok')} 字数={rep.get('words')} 依据={rep.get('papers')}篇 "
              f"用了对比表={rep.get('used_matrix')} 降级={rep.get('degraded')}")
        print(f"   小节：{rep.get('sections')}")
        missing = [s for s in WANT_SECTIONS if s not in (rep.get("sections") or [])]
        if missing:
            print(f"   ✗ 缺小节 {missing}"); bad += 1

        # 独立复核①：正文里出现的《标题》必须都在本轮论文里
        ghosts = mentor.unverified_titles(body, papers)
        print(f"4) 标题复核：正文《》命中 {len(re.findall(mentor.TITLE_RE, body))} 处，"
              f"其中检索结果之外的 {len(ghosts)} 处")
        if ghosts:
            print(f"   ✗ 漏网标题：{ghosts}"); bad += 1

        # 独立复核②：角标不得越界（前端按 [n] 跳 paper-n）
        anchors = [int(n) for n in re.findall(r"\[(\d{1,2})\]", body)]
        out_of_range = [n for n in anchors if not 1 <= n <= len(papers)]
        print(f"5) 角标：{sorted(set(anchors))}，越界 {out_of_range}")
        if out_of_range:
            print("   ✗ 有越界角标"); bad += 1

        # 独立复核③：笔记真的落进知识库，且论文笔记能反向链接到它
        notes = c.get(f"{API}/knowledge/{pid}").json()["notes"]
        titles = [n["note"] for n in notes]
        hit = [t for t in titles if t.startswith("综述：")]
        print(f"6) 知识库：{len(titles)} 条笔记，综述笔记 = {hit}")
        if not hit:
            print("   ✗ 综述没进知识库"); bad += 1
        else:
            paper_note = next((t for t in titles if t.startswith("论文：")), None)
            if paper_note:
                bl = c.get(f"{API}/knowledge/{pid}/note", params={"title": paper_note}).json()
                linked = hit[0] in (bl.get("backlinks") or [])
                print(f"7) 双链：{paper_note[:24]}… 的反向链接含综述 = {linked}（backlinks={bl.get('backlinks')}）")
                if not linked:
                    print("   ✗ 综述没被论文笔记反向链接"); bad += 1
            else:
                print("7) 双链：本项目还没有「论文：」笔记（收藏/排除时才生成），跳过")

        # 逐节重写：只允许动目标节，其余节必须逐字不变
        target = "方法对比"
        before = _sections(body)
        r = c.post(f"{API}/report/{pid}/section",
                   json={"title": rep["title"], "section": target,
                         "instruction": "把每条方法对应的数据集和指标写出来"})
        if r.status_code != 200:
            print(f"8) 逐节重写：HTTP {r.status_code} {r.text[:140]}"); bad += 1
        else:
            d = r.json()
            after = _sections(d["body"])
            changed = [k for k in after if before.get(k) != after.get(k)]
            untouched_ok = all(before.get(k) == after.get(k) for k in before if k != target)
            print(f"8) 逐节重写：变动节={changed} 其余节逐字不变={untouched_ok} "
                  f"剔除假标题={d.get('removed_titles')}")
            print(f"   新内容：{after.get(target, '').strip()[:170]}")
            ghosts2 = mentor.unverified_titles(after.get(target, ""), papers)
            anchors2 = [int(n) for n in re.findall(r"\[(\d{1,2})\]", after.get(target, ""))]
            over = [n for n in anchors2 if not 1 <= n <= len(papers)]
            print(f"   落地复核：列表外标题 {len(ghosts2)} 处，角标 {sorted(set(anchors2))} 越界 {over}")
            if changed != [target] or not untouched_ok or ghosts2 or over:
                print("   ✗ 重写越界或编造"); bad += 1
            if not after.get(target, "").strip():
                print("   ✗ 目标节被改空了"); bad += 1

        print("   VERDICT=" + ("RED" if bad else "GREEN"))
        print("--- 正文前 700 字 ---\n" + body[:700])
        return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

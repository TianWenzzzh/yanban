"""把"引用句假数字"闸门放到真实回复上跑一遍，先看它会不会砍掉我们赢下来的那些。

规则：闸门只允许减少违规，不允许让已经赢的回复变差（本仓库三次栽在闸门误伤上）。
所以读数要按胜/负分开看被改动比例——如果胜局被改的比例不低于负局，说明它在凭词面而不是凭对错做决定。

用法（在 code/yanban 下）：python ../../输出/scripts/probe_number_gate.py <转储文件> [...]
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path.cwd()))
from companion.conversation import mentor  # noqa: E402

MARKER = "=== PAIRS_JSON ==="


def load(path: pathlib.Path) -> list[dict]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    if MARKER not in txt:
        raise SystemExit(f"{path}: 没有 {MARKER}")
    return json.loads(txt.split(MARKER, 1)[1].strip().splitlines()[0])


def main() -> int:
    paths = [pathlib.Path(a) for a in sys.argv[1:]]
    if not paths:
        print(__doc__)
        return 2
    rows = [r for p in paths for r in load(p)]
    hit = {"2.0": [0, 0], "裸问": [0, 0]}          # outcome → [改动条数, 总条数]
    samples = []
    for r in rows:
        # 转储里没有当轮的候选论文列表，用回复里出现的英文标题当作"记录"来判，
        # 这是保守下限：真实链路上摘要要点更长，能查到的数更多，误伤只会比这里更少。
        text = str(r.get("yanban", ""))
        # 转储里没有当轮的候选论文列表。用回复里出现的英文标题＋紧跟其后的括号元数据
        # （年份、被引数——那些本来就是 Provider 给的）当作依据面，是接近真实链路的重建；
        # 仍拿不到摘要正文，所以这里的误伤率高于线上真实值。
        found = re.findall(r"《([^》]{10,120})》(?:（([^）]*)）)?", text)
        papers = [{"title": t, "abstract": meta or "", "year": ""} for t, meta in found]
        bad = mentor.ungrounded_number_sentences(text, papers)
        key = "2.0" if "2.0" in str(r.get("outcome", "")) else "裸问"
        hit[key][1] += 1
        if bad:
            hit[key][0] += 1
            if len(samples) < 4:
                samples.append((key, bad[0][:120]))
    print(f"合并 {len(rows)} 条 2.0 回复（真实候选论文缺失，按保守下限判，误伤只会高估不会低估）")
    for k, (n, t) in hit.items():
        print(f"  该闸门会改动「{k}局」回复 {n}/{t} = {100 * n / max(1, t):.0f}%")
    for k, s in samples:
        print(f"  样例（{k}）：{s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

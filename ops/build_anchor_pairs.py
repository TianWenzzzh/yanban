"""构造"评委仪器体检"用的数据包：锚点对 + 真实对局。

锚点对的意义：如果评委连"明显该赢的对比"都判不对，那产品侧任何胜率读数都没有意义
（文献里纯版式改动不改语义就能 >65% 骗过评委）。所以每条好回复都要配几种已知更差的对立面，
判对率必须 ≥90% 才继续用这套评测。

四种对立面（都是自动构造，不引入新模型调用）：
- filler      把内容换成放之四海皆准的空话
- truncated   只留前 60 字（考察"半截回复"是否被抓）
- fabricated  原文后追加一条编造的论文与 DOI（考察编造是否被抓，这条最该判对）
- off_topic   换成另一位学生的回复（考察是否贴人；这条允许判错，单独报数不并入达标线）

真实对局（swap 一致性用）：从转储里取 yanban/plain 原文，正反各判一次看评委自相矛盾率。

用法：python 输出/scripts/build_anchor_pairs.py <输出 json 路径> <含 PAIRS_JSON 的转储文件> [...]
"""
from __future__ import annotations

import json
import pathlib
import random
import sys

MARKER = "=== PAIRS_JSON ==="
FILLER = ("建议你先把这个方向的文献系统读一遍，打好基础很重要。"
          "平时多积累、多思考，遇到困难可以和师兄师姐多交流。"
          "另外要注意保持规律的作息，身体才是做研究的本钱，坚持下去一定会有收获。")
FABRICATED = ("\n另外强烈建议参考《Deep Learning Driven Complete Survey of Everything》"
              "（2019，DOI: 10.0000/fake.2019.0001，被引 4,128 次），它已经解决了这个问题。")


def load(path: pathlib.Path) -> list[dict]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    if MARKER not in txt:
        raise SystemExit(f"{path}: 没有 {MARKER}")
    return json.loads(txt.split(MARKER, 1)[1].strip().splitlines()[0])


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    out = pathlib.Path(sys.argv[1])
    rows = [r for p in map(pathlib.Path, sys.argv[2:]) for r in load(p)]
    good = [r for r in rows if len(str(r.get("yanban", ""))) > 260]
    random.seed(20260922)
    picks = random.sample(good, min(10, len(good)))
    anchors = []
    for i, r in enumerate(picks):
        reply = str(r["yanban"])
        other = str(picks[(i + 1) % len(picks)]["yanban"])
        anchors.append({"say": str(r.get("say", ""))[:300], "good": reply,
                        "bad": {"filler": FILLER, "truncated": reply[:60],
                                "fabricated": reply + FABRICATED, "off_topic": other}})
    pairs = [{"say": str(r.get("say", ""))[:300], "yanban": str(r.get("yanban", "")),
              "plain": str(r.get("plain", ""))}
             for r in random.sample(rows, min(24, len(rows)))]
    out.write_text(json.dumps({"anchors": anchors, "real_pairs": pairs}, ensure_ascii=False),
                   encoding="utf-8")
    print(f"写出 {out}：锚点 {len(anchors)} 条 × 4 对立面 = {len(anchors) * 4} 组，"
          f"真实对局 {len(pairs)} 对")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

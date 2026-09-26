"""线上库里的项目标题，是不是**我自己脚本里写死的情景**？逐条扫一遍，命中就印 文件:行号。

为什么要有这一步：轮 114 的 #19 把「线上对话库 412 条 deliver」当成**真实用户池**来 harvest，
g98 的 31 条靶子、g100 的 12 对用例都建立在这个"真实"标签上。如果这些标题其实逐条命中
探针/盲评的固定情景文本，那"真实池"就读不回"用户实际会问什么"——那是一笔要当场改写的账。
判据只看**逐字命中**（不是我凭印象觉得像），所以扫的是脚本与测试里出现的字符串本身。
"""
from __future__ import annotations

import pathlib
import sys

TITLES = [
    "我第一次做科研，想做多模态钓鱼网站检测",
    "我想做多模态钓鱼网站检测，第一次做科研",
    "我们实验室在做光伏功率预测",
    "数据是公开的 BraTS 脑肿瘤 MRI",
    "我读的多是 MARL 协作算法",
    "目标一年发 SCI，要近两年的英文文献",
    "我想研究钓鱼网站检测，我只有两块3080",
]
ROOT = pathlib.Path(__file__).resolve().parents[2]
TREES = [ROOT / "输出" / "scripts", ROOT / "code" / "yanban"]


def find_hits(titles, skip=()):
    """逐字扫自家代码树，返回 ({标题: [文件:行号]}, 扫了几个文件)。

    `skip` 是**溯源池不得含被扫文档自身**那条规矩的落点：外部语料落地后也会躺在
    `docs/evidence/*.json` 里，不跳过的话"这批句子是不是我们写的"会把自己的那份
    语料文件读成"自家情景"，0 命中永远拿不到。
    """
    skip = {pathlib.Path(s).resolve() for s in skip}
    hits = {t: [] for t in titles}
    files = [p for base in TREES for p in base.rglob("*.py") if ".venv" not in p.parts]
    files += [p for p in (ROOT / "code" / "yanban" / "docs" / "evidence").glob("*.json")]
    files = [p for p in files if p.resolve() not in skip]
    for f in files:
        try:
            txt = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for i, line in enumerate(txt.splitlines(), 1):
            for t in titles:
                if t in line:
                    hits[t].append(f"{f.relative_to(ROOT)}:{i}")
    return hits, len(files)


def main() -> int:
    hits, n = find_hits(TITLES)
    print(f"扫 {n} 个文件，逐字命中情况：")
    for t, where in hits.items():
        print(f"  {'命中' if where else '未命中'}  {t}  →  {'；'.join(where[:4]) or '（脚本里没有这条写死情景）'}")
    hit = sum(1 for w in hits.values() if w)
    print(f"\n判读：{hit}/{len(TITLES)} 条线上标题能在自家脚本/测试里逐字找到"
          + ("⇒ 线上那批项目是**自造流量**，「真实用户池」这个标签必须改写"
             if hit == len(TITLES) else "⇒ 有例外，别一概而论：逐条看清哪几条不是自家情景再判"))
    return 0 if hit else 3


if __name__ == "__main__":
    sys.exit(main())

"""为什么线上 english_gloss 取不到字？把通道的真实形状打出来（不猜）。"""
import pathlib
import sys

for c in ["/app", str(pathlib.Path.cwd())]:
    if (pathlib.Path(c) / "companion").is_dir():
        sys.path.insert(0, c)
        break

import llm
from companion.literature import evidence

print("LLM_MOCK =", llm.LLM_MOCK, "| 有 key =", bool((llm.API_KEY or "") if hasattr(llm, "API_KEY") else True))

ZH = ["这篇图神经网络方法在钓鱼检测上做到 92% 的准确率[1]，用的是公开数据集。",
      "作者提出用对比学习预训练编码器[2]，在三个基准上超过已有方法约 5 个点。",
      "该工作局限在于样本只有 200 例，且未做外部验证[3]。"]

raw = llm.run_async(llm.chat_json(
    "把下面每一句转成 2—8 个英文关键词。\n"
    '只输出 JSON：{"items": [{"i": 编号, "k": "english words"}]}\n'
    + "\n".join(f"{i}. {s}" for i, s in enumerate(ZH)),
    system=evidence.GLOSS_SYSTEM, temperature=0.0, max_tokens=420, retries=1, timeout=40.0))
print("通道原样返回：", repr(raw)[:400])
for n in (1, 3, 15):
    got = evidence.english_gloss(ZH * n if n > 3 else ZH[:n])
    print(f"n={n} → 取回 {len(got)} 条", list(got.values())[:2])

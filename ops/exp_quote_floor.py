"""落地率的地板实验：中文首句里夹多长的原文连续词组，`survey` 才数得出「相反」？

零模型调用、纯函数。它回答的是 P1 的下一步该写什么样的写法要求——
现在闸门 3 次里 2 次退回，退回的都是「编号挂上了、接地还升了，但复算数不出反证」。
"""
import sys

sys.path.insert(0, r"E:\AIC智能体迁移包\code\yanban")

from companion.literature import evidence  # noqa: E402

SRC = ("We forecast photovoltaic output with a hybrid LSTM model trained on two years "
       "of interval data. However, nonstationarity and protracted cloud transients "
       "remain unresolved in operational photovoltaic dispatch across seasons.")
PAPERS = [{"id": "a1", "title": "Hybrid LSTM photovoltaic forecasting", "abstract": SRC}]
LIMIT = ("nonstationarity and protracted cloud transients remain unresolved "
         "in operational photovoltaic dispatch across seasons")
WORDS = LIMIT.split()

print(f"MIN_TOKENS={evidence.MIN_TOKENS}｜原局限句 {len(WORDS)} 词")
for n in (1, 2, 3, 4, 6, 8, len(WORDS)):
    run = " ".join(WORDS[:n])
    claim = f"这套做法在真实调度里仍有做不到的地方（原文：{run}）[1]。"
    sv = evidence.survey(claim, PAPERS)
    hit = sv["hits"][0]["text"][:38] if sv["hits"] else "—"
    print(f"照抄 {n:2d} 词 → support {sv['support']} against {sv['against']} "
          f"checked {sv['checked']}｜命中句 {hit}")

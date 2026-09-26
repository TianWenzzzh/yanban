"""真实 GLM 通道体检：结构化输出到底长什么样，旧解析口径会静默作废多少轮。

在云端容器里跑（那里才有密钥）。对每个真实调用点各发若干次，抓 chat 的原始返回，
分别用「旧口径」（只认完整 ```json 围栏）和「新口径」（llm.parse_json）解析，
统计围栏率、旧口径失败率、新口径失败率。

用法：docker exec <leader> python -u /tmp/probe_json_channel.py [每档次数]
"""
import asyncio
import json
import pathlib
import re
import sys

sys.path.insert(0, "/app")

import llm  # noqa: E402

REPEATS = int(sys.argv[1]) if len(sys.argv) > 1 else 3

RAW = []
_chat = llm.chat


async def spy_chat(prompt, **kw):
    text = await _chat(prompt, **kw)
    RAW.append(text)
    return text


llm.chat = spy_chat


def old_parse(text: str):
    """修复前的口径：只认带收尾的围栏，否则整段丢给 json.loads。"""
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    try:
        return json.loads(m.group(1) if m else text)
    except json.JSONDecodeError:
        return None


def matrix_calls(n: int) -> None:
    from companion.literature import matrix
    papers = [
        {"title": "Multimodal phishing detection using URL and HTML features", "year": 2024,
         "abstract": "We combine URL lexical features with page screenshots. A CLIP-style encoder is "
                     "trained on 12k captured pages and reaches 97.1% accuracy on a public dataset."},
        {"title": "Graph-based phishing analysis with domain links", "year": 2023,
         "abstract": "Domains are linked by shared hosting. A graph neural network over 1.8M nodes "
                     "reports 93.4% precision without visual features."},
    ]
    sources = matrix.collect_sources("probe-json", papers, use_fulltext=False)
    for _ in range(n):
        asyncio.run(llm.chat_json(matrix._prompt(papers, matrix.BASE_COLUMNS, sources),
                                  max_tokens=1800, timeout=120.0, temperature=0.0))


def followup_calls(n: int) -> None:
    from companion.conversation import mentor

    class _I:
        topic = "多模态钓鱼网站检测"
        research_stage = "formulate"
        user_goal = "一年内发一篇 SCI"

    for _ in range(n):
        mentor.followups(user_text="我没有 GPU，只有一台轻薄本", intent=_I(),
                         reply="可以先从 URL 词法特征入手。")


def main() -> int:
    print(f"LLM_MOCK={llm.LLM_MOCK} 每档次数={REPEATS}")
    verdicts = []
    for name, fn in (("matrix 对比表", matrix_calls), ("followups 追问", followup_calls)):
        RAW.clear()
        try:
            fn(REPEATS)
        except Exception as exc:  # noqa: BLE001 — 探针要如实报告炸在哪
            print(f"{name}: 调用炸了 → {type(exc).__name__}: {str(exc)[:160]}")
            continue
        fenced = sum(1 for t in RAW if t.lstrip().startswith("```"))
        unclosed = sum(1 for t in RAW if t.lstrip().startswith("```") and t.count("```") < 2)
        prose = sum(1 for t in RAW if not t.lstrip().startswith("```")
                    and not t.lstrip().startswith(("{", "[")))
        old_ok = sum(1 for t in RAW if old_parse(t) is not None)
        new_ok = sum(1 for t in RAW if llm.parse_json(t) is not None)
        n = len(RAW)
        print(f"{name}: 实发 {n} 次｜带围栏 {fenced}｜围栏未闭合 {unclosed}｜JSON 前有散文 {prose}"
              f"｜旧口径解析成功 {old_ok}/{n}｜新口径 {new_ok}/{n}")
        verdicts.append((name, n, old_ok, new_ok, fenced, unclosed, prose))
    total = sum(v[1] for v in verdicts)
    if total:
        print(f"合计 {total} 次：旧口径丢 {sum(v[1] - v[2] for v in verdicts)} 轮，"
              f"新口径丢 {sum(v[1] - v[3] for v in verdicts)} 轮")
    return 0


if __name__ == "__main__":
    sys.exit(main())

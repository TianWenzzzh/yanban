"""给 mentor.py 接上"先规划再写"的合成阶段（轮 52）。

用脚本而不是手改，是因为要同时改 5 处且必须逐条命中：任一处锚点没匹配上就整体失败退出，
绝不做"改了一半也写盘"的事。
"""
import pathlib
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

OLD = {}
NEW = {}

# ── 1. repair：违规判定与重采样提示词都带上计划 ──────────────────────────
OLD["repair_violations"] = "        v = violations(text, papers=papers, history=history)"
NEW["repair_violations"] = "        v = violations(text, papers=papers, history=history, plan=plan)"

OLD["repair_prompt"] = """        prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                              memory_ctx=memory_ctx, papers=papers, gaps=gaps) + suffix"""
NEW["repair_prompt"] = """        prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                              memory_ctx=memory_ctx, papers=papers, gaps=gaps, plan=plan) + suffix"""

# ── 2. ask：先生成计划，再按计划写，再按同一个计划做闸门判定 ───────────────
OLD["ask_body"] = """    prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                         memory_ctx=memory_ctx, papers=papers, gaps=gaps)
    try:
        text = run_async(chat(prompt, system=SYSTEM, temperature=0.7, max_tokens=REPLY_MAX_TOKENS,
                              retries=1, timeout=timeout))
    except LLMError:
        return "", True
    text = repair(clean(text), user_text=user_text, intent=intent, history=history,
                  memory_ctx=memory_ctx, papers=papers, gaps=gaps)"""
NEW["ask_body"] = """    plan = make_plan(user_text=user_text, intent=intent, history=history,
                     memory_ctx=memory_ctx, papers=papers)
    prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                         memory_ctx=memory_ctx, papers=papers, gaps=gaps, plan=plan)
    try:
        text = run_async(chat(prompt, system=SYSTEM, temperature=0.7, max_tokens=REPLY_MAX_TOKENS,
                              retries=1, timeout=timeout))
    except LLMError:
        return "", True
    text = repair(clean(text), user_text=user_text, intent=intent, history=history,
                  memory_ctx=memory_ctx, papers=papers, gaps=gaps, plan=plan)"""

# ── 3. ask_stream：产品主路径必须与测量路径同一个 build ────────────────────
OLD["stream_body"] = """async def ask_stream(*, user_text: str, intent: Any, history: list[dict] | None = None,
                     memory_ctx: str = "", papers: list[dict] | None = None,
                     gaps: list[str] | None = None) -> AsyncIterator[str]:
    \"\"\"流式生成，逐段 yield 文本增量；LLM 失败抛 LLMError 交由端点降级。\"\"\"
    prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                         memory_ctx=memory_ctx, papers=papers, gaps=gaps)"""
NEW["stream_body"] = """async def ask_stream(*, user_text: str, intent: Any, history: list[dict] | None = None,
                     memory_ctx: str = "", papers: list[dict] | None = None,
                     gaps: list[str] | None = None) -> AsyncIterator[str]:
    \"\"\"流式生成，逐段 yield 文本增量；LLM 失败抛 LLMError 交由端点降级。

    规划阶段在这里也跑（与 ask 同一条链路），否则测出来的质量与线上发的不是同一个 build。
    代价是首字延迟多一次规划调用，实测后如实记进 G5。
    不能在这条 async 路径里调 run_async，所以直接 await chat_json。
    \"\"\"
    from llm import LLM_MOCK, chat_json
    plan = None
    if not LLM_MOCK:
        try:
            data = await chat_json(plan_prompt(user_text=user_text, intent=intent, history=history,
                                               memory_ctx=memory_ctx, papers=papers),
                                   system=PLAN_SYSTEM, temperature=0.2,
                                   max_tokens=PLAN_MAX_TOKENS, retries=1, timeout=PLAN_TIMEOUT)
            plan = normalize_plan(data, len(papers or []))
        except LLMError:
            plan = None
    prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                         memory_ctx=memory_ctx, papers=papers, gaps=gaps, plan=plan)"""

# ── 4. make_plan 拆成"提示词 + 归一化"两件，好让 async 路径复用 ─────────────
OLD["make_plan_head"] = '''    MOCK 或失败返回 None → 整条链路退回单次生成，不阻塞回复。
    """
    from llm import LLM_MOCK, chat_json

    if LLM_MOCK:
        return None
    parts = [f"学生这轮说：{user_text[:400]}", f"研究状态快照：\\n{intent_snapshot(intent)}"]'''
NEW["make_plan_head"] = '''    MOCK 或失败返回 None → 整条链路退回单次生成，不阻塞回复。
    """
    from llm import LLM_MOCK, chat_json

    if LLM_MOCK:
        return None
    try:
        data = run_async(chat_json(plan_prompt(user_text=user_text, intent=intent, history=history,
                                               memory_ctx=memory_ctx, papers=papers),
                                   system=PLAN_SYSTEM, temperature=0.2,
                                   max_tokens=PLAN_MAX_TOKENS, retries=1, timeout=PLAN_TIMEOUT))
    except LLMError:
        return None
    return normalize_plan(data, len(papers or []))


def plan_prompt(*, user_text: str, intent: Any, history: list[dict] | None = None,
                memory_ctx: str = "", papers: list[dict] | None = None) -> str:
    """规划阶段的提示词：只喂学生说过的、快照里的与真检索到的，不给任何自由发挥空间。"""
    parts = [f"学生这轮说：{user_text[:400]}", f"研究状态快照：\\n{intent_snapshot(intent)}"]'''

OLD["make_plan_tail"] = '''    try:
        data = run_async(chat_json("\\n\\n".join(parts), system=PLAN_SYSTEM, temperature=0.2,
                                   max_tokens=PLAN_MAX_TOKENS, retries=1, timeout=PLAN_TIMEOUT))
    except LLMError:
        return None
    if not isinstance(data, dict):
        return None
    actions = []
    for a in (data.get("actions") or [])[:5]:'''
NEW["make_plan_tail"] = '''    parts.append('只输出 JSON：{"situation": "用学生自己的词复述 ta 的处境，不超过 40 字，'
                 '不得加入 ta 没说过的信息",'
                 ' "actions": [{"do": "要做的事", "with": "用什么工具/数据集/指标",'
                 ' "dose": "多大量或多久", "check": "做完的判据，一眼能核对"}]，3 到 5 条，彼此独立；'
                 ' "evidence": [可引用的论文编号，最多 3 个，没有合适的给空数组]；'
                 ' "question": "只有缺了就没法往下走才问的一句话，否则空字符串"}')
    return "\\n\\n".join(parts)


def normalize_plan(data: Any, n_papers: int) -> dict | None:
    """只接受结构过关的计划；动作少于 2 条就不如不规划——多一次调用换一条更差回复不划算。"""
    if not isinstance(data, dict):
        return None
    actions = []
    for a in (data.get("actions") or [])[:5]:'''

OLD["make_plan_norm"] = '''    n_papers = len(papers or [])
    ev = [i for i in (data.get("evidence") or []) if isinstance(i, int) and 1 <= i <= n_papers][:3]
    plan = {"situation": str(data.get("situation", "")).strip()[:80], "actions": actions,
            "evidence": ev, "question": str(data.get("question", "")).strip()[:80]}
    return plan if len(actions) >= 2 else None'''
NEW["make_plan_norm"] = '''    ev = [i for i in (data.get("evidence") or []) if isinstance(i, int) and 1 <= i <= n_papers][:3]
    plan = {"situation": str(data.get("situation", "")).strip()[:80], "actions": actions,
            "evidence": ev, "question": str(data.get("question", "")).strip()[:80]}
    return plan if len(actions) >= 2 else None'''

for key in list(OLD):
    if src.count(OLD[key]) != 1:
        print(f"锚点 {key} 命中 {src.count(OLD[key])} 次（需要正好 1 次）", file=sys.stderr)
        sys.exit(1)
for key, new in NEW.items():
    src = src.replace(OLD[key], new, 1)

P.write_text(src, encoding="utf-8")
import py_compile
py_compile.compile(str(P), doraise=True)
print("5 处锚点全部命中，编译通过")

"""轮 53：把"内容型评审回炉"接进 repair()（R2）。

用脚本一次改 3 处并逐条断言锚点命中；任一处不匹配就整体不写盘。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

OLD_CORR = '''CORRECTIVE_P = ("\\n\\n注意：你上一版完全没按给定的动作清单来写，学生拿不到规划好的那几件事。"
                "请重写：把清单里每一条动作都写成一句完整的话，保留它带的工具/数据集/指标、量，"
                "以及「做完的判据」；一条都不许丢，也不许另外加没在清单里的动作。")'''
NEW_CORR = OLD_CORR + r'''
CORRECTIVE_C = ("\\n\\n注意：另一位导师复核后指出这一版有这些毛病：{failed}。"
                "请只针对这些点重写，其余内容保持不动；不要靠加客套话或第二个问题来糊过去。")'''

OLD_TAIL = '''    body = _tokens(text)
    if not body:
        return False
    for a in plan["actions"]:
        keys = _tokens(a["with"]) | _tokens(a["dose"]) | _tokens(a["check"]) | _tokens(a["do"])
        if body & keys:
            return False
    return len(plan["actions"]) >= 2'''
NEW_TAIL = OLD_TAIL + r'''


CRITIC_SYSTEM = "你是严格但保守的复核者，只判给到的检查项，不改写、不评分、不评风格。只输出 JSON。"
CRITIC_CHECKS = {
    "measurable": "没有一条建议带「做到什么程度/多少量/多久」",
    "constraint": "没有一条建议落到学生自己说过的约束（时间、算力、数据、水平、截止）",
    "generic": "存在放之四海皆准的空话（如「打好基础」「多读文献」）",
    "grounded": "出现了没给过的论文、数字，或学生没说过的话",
}
CRITIC_TIMEOUT = 30.0


def critic_prompt(*, user_text: str, intent: Any, papers: list[dict] | None = None,
                  plan: dict | None = None, reply: str = "") -> str:
    parts = [f"学生这轮说：{user_text[:400]}",
             f"研究状态快照：\n{intent_snapshot(intent)}"]
    if plan and plan.get("actions"):
        parts.append("规划好的动作：\n" + plan_block(plan))
    titles = [f"{i}. {(p.get('title') or '')[:70]}" for i, p in enumerate(papers or [], 1)
              if p.get("title")]
    if titles:
        parts.append("允许引用的论文（只有这些）：\n" + "\n".join(titles[:8]))
    parts.append("待复核的回复：\n" + (reply or "")[:1800])
    parts.append('逐项判断这一版有没有下面这些毛病，只输出 JSON：'
                 '{"failed": ["measurable", "constraint", "generic", "grounded"]}；'
                 '没有毛病就给空数组。判据：'
                 "measurable＝是否至少有一条建议写清做到什么程度或多少量；"
                 "constraint＝是否至少有一条建议用了学生自己说过的约束；"
                 "generic＝是否有句子去掉后不影响任何可执行内容（空话）；"
                 "grounded＝是否所有论文与数字都来自上面给到的材料。"
                 "拿不准的那一项一律判通过。")
    return "\n\n".join(parts)


def critic_checks(*, user_text: str, intent: Any, papers: list[dict] | None = None,
                  plan: dict | None = None, reply: str = "") -> list[str]:
    """内容型评审：返回没通过的检查项。MOCK 或通道失败返回空列表——评审是加固件，不能自己变成故障点。

    出处：LiRA（评审回炉，引用 F1 0.63→0.76、写作 3.78→4.11）、TICK（二值检查单回灌，
    判官-人类一致 46.4→52.2%）。形式闸门管得住"问号几个、标题真不真"，管不住"建议是否贴着这个人"。
    """
    from llm import LLM_MOCK, chat_json

    if LLM_MOCK or not (reply or "").strip():
        return []
    try:
        data = run_async(chat_json(critic_prompt(user_text=user_text, intent=intent, papers=papers,
                                                plan=plan, reply=reply),
                                   system=CRITIC_SYSTEM, temperature=0.0,
                                   max_tokens=200, retries=1, timeout=CRITIC_TIMEOUT))
    except LLMError:
        return []
    failed = data.get("failed") if isinstance(data, dict) else data
    return [CRITIC_CHECKS[k] for k in (failed or []) if k in CRITIC_CHECKS]'''

OLD_REPAIR = '''    text = strip_empty_numbering(strip_dangling_citations(strip_unverified(text, papers), papers))
    return text if history else rewrite_false_memory(text)   # 改写兜底：重采样也挡不住时至少不假称记得'''
NEW_REPAIR = r'''    text = strip_empty_numbering(strip_dangling_citations(strip_unverified(text, papers), papers))
    failing = critic_checks(user_text=user_text, intent=intent, papers=papers, plan=plan, reply=text)
    if failing:      # 内容型回炉：只针对复核点名的毛病重写一次，形式闸门管不到"贴着不贴着这个学生"
        prompt = build_prompt(user_text=user_text, intent=intent, history=history,
                              memory_ctx=memory_ctx, papers=papers, gaps=gaps,
                              plan=plan) + CORRECTIVE_C.format(failed="；".join(failing))
        try:
            retry = clean(run_async(chat(prompt, system=SYSTEM, temperature=0.3,
                                         max_tokens=REPLY_MAX_TOKENS, retries=1,
                                         timeout=REPLY_TIMEOUT)))
        except LLMError:
            retry = ""
        if retry:
            text = strip_empty_numbering(strip_dangling_citations(strip_unverified(retry, papers), papers))
    return text if history else rewrite_false_memory(text)   # 改写兜底：重采样也挡不住时至少不假称记得'''

for name, old in (("CORR", OLD_CORR), ("TAIL", OLD_TAIL), ("REPAIR", OLD_REPAIR)):
    if src.count(old) != 1:
        print(f"锚点 {name} 命中 {src.count(old)} 次", file=sys.stderr)
        sys.exit(1)
for name, old, new in (("CORR", OLD_CORR, NEW_CORR), ("TAIL", OLD_TAIL, NEW_TAIL),
                       ("REPAIR", OLD_REPAIR, NEW_REPAIR)):
    src = src.replace(old, new, 1)

P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("3 处锚点全部命中，编译通过")

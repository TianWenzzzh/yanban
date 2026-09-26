"""轮 52c：两条从"0/5 全败人设"里读出来的修复。

① 收窄型提问闸门：学生已经说"我只想把 X 跑通 / 别给我讲理论"时，结尾再问"你现在处于哪个阶段"
   等于没听见对方的话——而且这条问句会被抽取步当成一个"可执行条目"，直接稀释我们的清单。
② options 轴：赢家给的是"三个候选 + 各自什么时候用"，我们给的是"去做某件事"。
   学生问"该用哪个方法"时，回复必须是决策式而不是任务式。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

# ── ① 收窄型提问：计划里已经决定要问的那句，遇到学生已明确收窄就不问 ──────────
OLD_Q = '''def plan_block(plan: dict | None) -> str:'''
NEW_Q = '''NARROW_RE = re.compile(r"我只想|我只想|只要|别给我讲|不需要(讲)?理论|不用讲理论|直接告诉(我)?|"
                       r"简单(点|说)|就说|跑通|先不管|不关心")


def narrows_scope(user_text: str) -> bool:
    """学生已经自己收窄了范围：这轮就该给答案，不该再把问题抛回去。"""
    return bool(NARROW_RE.search(user_text or ""))


def apply_ask_policy(plan: dict | None, user_text: str) -> dict | None:
    """把"要不要提问"从模型的手里收回代码里判一次。

    实测依据：0/5 全败的那个人设里，学生说"别给我讲太多理论"，我方仍结尾问"你现在处于哪个阶段"；
    那句问句还会被评测的抽取步算成一条"可执行条目"（实测条目『告知当前研究阶段』），
    等于自己把清单里的名额让给了一条不是动作的东西。
    """
    if plan and plan.get("question") and narrows_scope(user_text):
        plan = dict(plan, question="")
    return plan


def plan_block(plan: dict | None) -> str:'''

# ── ② options 轴进计划 JSON、归一化与渲染 ────────────────────────────────
OLD_SPEC = '''                 ' "artifact": "这一段做完会留下什么可交付的东西（一张表/一份脚本/一节初稿），'
                 '并且说明怎么顺手把它写进论文或开题报告"；\''''
NEW_SPEC = '''                 ' "options": [{"pick": "候选做法/方法/工具名", "when": "什么情况下来选它"}]'
                 '，学生问"该用哪个/怎么选"时给 2—4 条，其他情况给空数组；'
                 ' "artifact": "这一段做完会留下什么可交付的东西（一张表/一份脚本/一节初稿），'
                 '并且说明怎么顺手把它写进论文或开题报告"；\''''

OLD_NORM = '''            "artifact": str(data.get("artifact", "")).strip()[:90],'''
NEW_NORM = '''            "options": [{"pick": str(o.get("pick", "")).strip()[:40],
                         "when": str(o.get("when", "")).strip()[:60]}
                        for o in (data.get("options") or [])[:4]
                        if isinstance(o, dict) and str(o.get("pick", "")).strip()],
            "artifact": str(data.get("artifact", "")).strip()[:90],'''

OLD_BLOCK = '''    if plan.get("artifact"):
        parts.append("这一段做完留下的可交付物：" + plan["artifact"])'''
NEW_BLOCK = '''    if plan.get("options"):
        parts.append("候选与选择规则（学生问到怎么选时必须写全，说清每种情况选哪个）："
                     + "；".join(f"{o['pick']}→{o['when']}" for o in plan["options"]))
    if plan.get("artifact"):
        parts.append("这一段做完留下的可交付物：" + plan["artifact"])'''

# ── ③ make_plan 与 ask_stream 两条出口都要过提问策略 ──────────────────────
OLD_MP = '''    return normalize_plan(data, len(papers or []))'''
NEW_MP = '''    return apply_ask_policy(normalize_plan(data, len(papers or [])), user_text)'''

OLD_STREAM = '''            plan = normalize_plan(data, len(papers or []))'''
NEW_STREAM = '''            plan = apply_ask_policy(normalize_plan(data, len(papers or [])), user_text)'''

for name, old in (("提问闸门", OLD_Q), ("options 规格", OLD_SPEC), ("options 归一化", OLD_NORM),
                  ("options 渲染", OLD_BLOCK), ("make_plan 出口", OLD_MP), ("流式出口", OLD_STREAM)):
    if src.count(old) != 1:
        print(f"锚点「{name}」命中 {src.count(old)} 次", file=sys.stderr)
        sys.exit(1)
for old, new in ((OLD_Q, NEW_Q), (OLD_SPEC, NEW_SPEC), (OLD_NORM, NEW_NORM),
                 (OLD_BLOCK, NEW_BLOCK), (OLD_MP, NEW_MP), (OLD_STREAM, NEW_STREAM)):
    src = src.replace(old, new, 1)
P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("6 处锚点全部命中，编译通过")

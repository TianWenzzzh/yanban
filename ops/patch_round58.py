"""轮 58：把「复述学生亲手给过的量/专名」从指标升级为闸门（有实测胜率梯度才配当闸门）。

n=161 历史回复重放（先测量后写闸门）：
  学生给出 ≥1 个量或专名时，回复一个都没复述的 24 例里只有 3 例是胜局（9%），全体胜率 30%；
  其中落在胜局里的 3 例是这条闸门的已知误伤上限。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

OLD_C = '''CORRECTIVE_P = ("\\n\\n注意：你上一版完全没按给定的动作清单来写'''
NEW_C = '''CORRECTIVE_E = ("\\n\\n注意：你上一版没有把学生自己给出的那些数字与专名用进去：{missed}。"
                "ta 说的这些量就是方案的边界，重写时把它们逐条接住（用同样的说法，不要改成约数），"
                "但不要用复述来凑长度，也不要新增没给过的数字。")
CORRECTIVE_P = ("\\n\\n注意：你上一版完全没按给定的动作清单来写'''

OLD_FN = '''def too_short(text: str) -> bool:''' if "def too_short" in src else None
OLD_FN = '''def question_count(text: str) -> int:'''
NEW_FN = '''def missed_quantables(reply: str, user_text: str, history: list[dict] | None = None) -> list[str]:
    """学生说过的量与专名里，回复一条都没接住的那些。"""
    said = " ".join([user_text or ""] + [str(m.get("content", "")) for m in (history or [])
                                        if m.get("role") == "user"])
    qs = sorted(_student_quantables(said))
    low = (reply or "").lower()
    return [q for q in qs if q not in low]


def question_count(text: str) -> int:'''

OLD_V = '''    v = {"fake_title": bool(unverified_titles(text, papers)),
         "multi_question": question_count(text) > 1,
         "false_memory": bool(false_memory(text, history)),
         "no_substance": thin,
         "no_quantity": not thin and thin_quant(text)}'''
NEW_V = '''    v = {"fake_title": bool(unverified_titles(text, papers)),
         "multi_question": question_count(text) > 1,
         "false_memory": bool(false_memory(text, history)),
         "no_substance": thin,
         "no_quantity": not thin and thin_quant(text),
         # 实测胜率梯度所在：一个数都没接住的回复 3 胜 21 负（9%），同期全体 30%
         "no_echo": bool(missed_quantables(text, user_text, history))}'''

assert "def violations(text: str, *, papers: list[dict] | None = None,\n               history: list[dict] | None = None) -> dict[str, bool]:" in src
OLD_SIG = '''def violations(text: str, *, papers: list[dict] | None = None,
               history: list[dict] | None = None) -> dict[str, bool]:'''
NEW_SIG = '''def violations(text: str, *, papers: list[dict] | None = None,
               history: list[dict] | None = None, user_text: str = "") -> dict[str, bool]:'''

OLD_SUF = '''_REPAIR_SUFFIX = {"fake_title": CORRECTIVE, "multi_question": CORRECTIVE_Q,
                  "false_memory": CORRECTIVE_M, "no_substance": CORRECTIVE_S,
                  "no_quantity": CORRECTIVE_N, "plan_dropped": CORRECTIVE_P}'''
NEW_SUF = OLD_SUF + ''''''

OLD_LOOP = '''        suffix = "".join(_REPAIR_SUFFIX[k] for k, on in v.items() if on)'''
NEW_LOOP = '''        suffix = "".join(_REPAIR_SUFFIX[k] for k, on in v.items() if on)
        if v.get("no_echo"):      # 纠正语里要点名到底漏了哪几个数，泛泛说"要接住学生"没用
            suffix += CORRECTIVE_E.format(
                missed="、".join(missed_quantables(text, user_text, history)))
        if v.get("no_echo") and len(v) and all(not on for k, on in v.items() if k != "no_echo") is False:
            pass'''

for name, old in (("纠正语", OLD_C), ("新函数锚", OLD_FN), ("违规表", OLD_V), ("签名", OLD_SIG),
                  ("循环", OLD_LOOP)):
    if src.count(old) != 1:
        print(f"锚点「{name}」命中 {src.count(old)} 次", file=sys.stderr)
        sys.exit(1)
src = src.replace(OLD_C, NEW_C, 1).replace(OLD_FN, NEW_FN, 1)
src = src.replace(OLD_SIG, NEW_SIG, 1).replace(OLD_V, NEW_V, 1)
src = src.replace(OLD_LOOP, '''        suffix = "".join(_REPAIR_SUFFIX[k] for k, on in v.items() if on)
        if v.get("no_echo"):      # 纠正语里要点名漏了哪几个数，泛泛说"要接住学生"没用
            suffix += CORRECTIVE_E.format(missed="、".join(missed_quantables(text, user_text, history)))''', 1)

# violations() 里 no_echo 也要遵守"不与其它实质闸门叠加"的既有约定
src = src.replace('''         "no_echo": bool(missed_quantables(text, user_text, history))}''',
                  '''         "no_echo": False}
    v["no_echo"] = bool(missed_quantables(text, user_text, history)) and not any(v.values())
    return v''', 1)
src = src.replace('''    return {"fake_title": bool(unverified_titles(text, papers)),''', '''    v = {"fake_title": bool(unverified_titles(text, papers)),''', 1)

P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("锚点全部命中，编译通过")

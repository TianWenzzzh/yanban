"""轮 51b：给规划阶段补上真实败局里缺的三条轴（时间线 / 产出与写作 / 一个坑）。

依据不是灵感，是逐条读过的败局：对手赢我们的那几条普遍多覆盖了三件事——
逐月里程碑、"边做边写"的产出安排、以及明确不要做什么；而 plan 的 JSON 里没有这些字段，
模型就不会去想。用脚本改，锚点不命中就整体不写盘。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

OLD = '''    parts.append('只输出 JSON：{"situation": "用学生自己的词复述 ta 的处境，不超过 40 字，'
                 '不得加入 ta 没说过的信息",'
                 ' "actions": [{"do": "要做的事", "with": "用什么工具/数据集/指标",'
                 ' "dose": "多大量或多久", "check": "做完的判据，一眼能核对"}]，3 到 5 条，彼此独立；'
                 ' "evidence": [可引用的论文编号，最多 3 个，没有合适的给空数组]；'
                 ' "question": "只有缺了就没法往下走才问的一句话，否则空字符串"}')
    return "\\n\\n".join(parts)'''

NEW = '''    parts.append('只输出 JSON：{"situation": "用学生自己的词复述 ta 的处境，不超过 40 字，'
                 '不得加入 ta 没说过的信息",'
                 ' "actions": [{"do": "要做的事", "with": "用什么工具/数据集/指标",'
                 ' "dose": "多大量或多久", "check": "做完的判据，一眼能核对"}]，3 到 5 条，彼此独立；'
                 ' "milestones": ["第 1 段：几个月做到什么", "第 2 段：…", "第 3 段：…"]，'
                 '按 ta 自己给的总时长切段，覆盖到"投稿/开题/答辩"那个节点为止；'
                 ' "artifact": "这一段做完会留下什么可交付的东西（一张表/一份脚本/一节初稿），'
                 '并且说明怎么顺手把它写进论文或开题报告"；'
                 ' "pitfall": "这一轮最该避开的一个具体坑（点名到工具、指标或做法，不要写通用告诫）"；'
                 ' "evidence": [可引用的论文编号，最多 3 个，没有合适的给空数组]；'
                 ' "question": "只有缺了就没法往下走才问的一句话，否则空字符串"}')
    return "\\n\\n".join(parts)'''

OLD_NORM = '''    ev = [i for i in (data.get("evidence") or []) if isinstance(i, int) and 1 <= i <= n_papers][:3]
    plan = {"situation": str(data.get("situation", "")).strip()[:80], "actions": actions,
            "evidence": ev, "question": str(data.get("question", "")).strip()[:80]}
    return plan if len(actions) >= 2 else None'''

NEW_NORM = '''    ev = [i for i in (data.get("evidence") or []) if isinstance(i, int) and 1 <= i <= n_papers][:3]
    plan = {"situation": str(data.get("situation", "")).strip()[:80], "actions": actions,
            "milestones": [str(m).strip()[:70] for m in (data.get("milestones") or [])[:4]
                           if str(m).strip()],
            "artifact": str(data.get("artifact", "")).strip()[:90],
            "pitfall": str(data.get("pitfall", "")).strip()[:90],
            "evidence": ev, "question": str(data.get("question", "")).strip()[:80]}
    return plan if len(actions) >= 2 else None'''

OLD_BLOCK = '''    parts = ["【本轮已规划好的动作清单，正文必须逐条写全，不得增删、不得只挑一半】"]
    if plan.get("situation"):
        parts.append("处境复述（用学生自己的词）：" + plan["situation"])
    parts += lines'''

NEW_BLOCK = '''    parts = ["【本轮已规划好的动作清单，正文必须逐条写全，不得增删、不得只挑一半】"]
    if plan.get("situation"):
        parts.append("处境复述（用学生自己的词）：" + plan["situation"])
    parts += lines
    if plan.get("milestones"):
        parts.append("时间线（按学生给的总时长切段，要写到投稿/开题那个节点）："
                     + "；".join(plan["milestones"]))
    if plan.get("artifact"):
        parts.append("这一段做完留下的可交付物：" + plan["artifact"])
    if plan.get("pitfall"):
        parts.append("要避开的具体坑：" + plan["pitfall"])'''

for name, old in (("计划字段", OLD), ("归一化", OLD_NORM), ("渲染", OLD_BLOCK)):
    if src.count(old) != 1:
        print(f"锚点「{name}」命中 {src.count(old)} 次", file=sys.stderr)
        sys.exit(1)
for old, new in ((OLD, NEW), (OLD_NORM, NEW_NORM), (OLD_BLOCK, NEW_BLOCK)):
    src = src.replace(old, new, 1)
P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("3 处锚点全部命中，编译通过")

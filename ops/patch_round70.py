"""轮 70（机制 A）：候选组织线 + 互斥性结构检查。

调研依据：《From Papers to Panoramas》(2025, arxiv.org/abs/2504.13834) 只用标题+摘要、零微调，
同时给 problem/solution/result/topic 四条组织线让用户选；CLAC(2024, arxiv.org/abs/2410.00927)
把聚类改写成"先出标签、后单选进唯一标签"，互斥性由结构保证；
《Reference-Free Evaluation of Taxonomies》(2025, arxiv.org/abs/2505.11470) 用逻辑一致性体检替代金标。
我们线上翻车的那一类是"把 MARL 与 RL 并列"——那是父子当兄弟，靠提示词祈愿不管用，得能判真伪。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
s = P.read_text(encoding="utf-8")

A1 = """                 ' "pitfall": "这一轮最该避开的一个具体坑（点名到工具、指标或做法，不要写通用告诫）"；'"""
N1 = A1 + """
                 ' "axes": [{"axis": "组织线名称（如按任务 / 按算法 / 按数据类型）",'
                 ' "buckets": [{"name": "类别名", "test": "一篇要归进这类，能在题录或摘要里核对到的一句话判据"}],'
                 ' "relation": "这些类别之间是并列还是包含（写清楚，不要把子集与它的父集并列）",'
                 ' "when_bad": "这条线在什么情况下不适用"}]，'
                 '学生问"该按什么线组织 / 怎么分类 / 综述骨架怎么搭"时给 2—3 条候选线、每条 3—6 个类别；'
                 '其他情况给空数组；'"""

A2 = "def plan_block(plan: dict | None) -> str:"
N2 = r'''AXIS_PROBLEMS_MAX = 4


def _norm_bucket(name: str) -> str:
    return re.sub(r"[\s（）()、，,./·\-]+", "", str(name or "")).lower()


def axes_problems(plan: dict | None) -> list[str]:
    """候选组织的结构体检：类别必须两两互斥、数量合规、线不重复、关系要声明。

    线上实测的翻车形态是"强化学习"与"多智能体强化学习"并列——父子当兄弟。
    归一化后互为子串即判不合格：这条不依赖模型自觉，所以它下次不会再犯。
    """
    problems: list[str] = []
    seen_axis: set[str] = set()
    for ax in ((plan or {}).get("axes") or []):
        name = str(ax.get("axis", "")).strip()
        buckets = [b for b in (ax.get("buckets") or []) if str(b.get("name", "")).strip()]
        if not name or len(buckets) < 2 or len(buckets) > 6:
            problems.append(f"「{name or '(无名线)'}」的类别数不合规")
            continue
        if name in seen_axis:
            problems.append(f"组织线重复：{name}")
            continue
        seen_axis.add(name)
        norm = [_norm_bucket(b.get("name")) for b in buckets]
        for i in range(len(norm)):
            for j in range(i + 1, len(norm)):
                if norm[i] and norm[j] and (norm[i] in norm[j] or norm[j] in norm[i]):
                    problems.append(f"「{name}」把父子当兄弟：{buckets[i]['name']} × {buckets[j]['name']}")
        if not str(ax.get("relation", "")).strip():
            problems.append(f"「{name}」没声明类别之间是并列还是包含")
    return problems[:AXIS_PROBLEMS_MAX]


''' + A2

A3 = '''    if plan.get("pitfall"):
        parts.append("要避开的具体坑：" + plan["pitfall"])'''
N3 = A3 + '''
    for ax in (plan.get("axes") or []):
        buckets = [b for b in (ax.get("buckets") or []) if str(b.get("name", "")).strip()]
        if not buckets:
            continue
        parts.append(f"候选组织线：{ax.get('axis', '')}（{ax.get('relation') or '未声明关系'}）｜"
                     + "；".join(f"{b['name']}＝{b.get('test', '')}" for b in buckets)[:900]
                     + (f"｜不适用：{ax['when_bad']}" if ax.get("when_bad") else ""))
    bad = axes_problems(plan)
    if bad:
        parts.append("上面这些线有结构问题，写正文前必须改对：" + "；".join(bad))'''

A4 = '''    v["no_echo"] = bool(said) and len(missed_quantables(text, user_text, history)) == len(said) \\
        and not thin and not v["false_memory"]
    return v'''
N4 = '''    v["no_echo"] = bool(said) and len(missed_quantables(text, user_text, history)) == len(said) \\
        and not thin and not v["false_memory"]
    # 组织线不互斥时正文写得再顺也是错的分类；真人最容易被这种骨架带偏
    v["bad_axes"] = bool(axes_problems(plan)) and not any(v.values())
    return v'''

A5 = '''                  "no_echo": CORRECTIVE_E}'''
N5 = '''                  "no_echo": CORRECTIVE_E, "bad_axes": CORRECTIVE_A}'''

A6 = '''CORRECTIVE_E = ("\\n\\n注意：你上一版把学生自己给出的数字与专名一个都没用进去。"'''
N6 = '''CORRECTIVE_A = ("\\n\\n注意：你上一版给的组织线里有类别互相包含或父子并列，这种分类会直接误导综述骨架。"
                "请只改分类结构：同一条线里的类别必须两两互斥（一个父集不能与它的子集并列），"
                "每个类别配一句能在题录或摘要里核对的归入判据，并写清这条线在什么情况下不适用。")
''' + A6

NEW_BLOCKS = {"axes 规格": (A1, N1), "体检函数": (A2, N2), "渲染": (A3, N3), "违规表": (A4, N4),
              "纠正语表": (A5, N5), "纠正语": (A6, N6)}
for tag, (old, _new) in NEW_BLOCKS.items():
    if s.count(old) != 1:
        print(f"锚点「{tag}」命中 {s.count(old)} 次", file=sys.stderr)
        sys.exit(1)
for tag, (old, new) in NEW_BLOCKS.items():
    s = s.replace(old, new, 1)

A7 = '''    plan = {"situation": str(data.get("situation", "")).strip()[:80], "actions": actions,'''
N7 = '''    axes = []
    for ax in (data.get("axes") or [])[:3]:
        if not isinstance(ax, dict):
            continue
        buckets = [{"name": str(b.get("name", "")).strip()[:40],
                    "test": str(b.get("test", "")).strip()[:90]}
                   for b in (ax.get("buckets") or [])[:6]
                   if isinstance(b, dict) and str(b.get("name", "")).strip()]
        axes.append({"axis": str(ax.get("axis", "")).strip()[:40], "buckets": buckets,
                     "relation": str(ax.get("relation", "")).strip()[:40],
                     "when_bad": str(ax.get("when_bad", "")).strip()[:60]})
    plan = {"situation": str(data.get("situation", "")).strip()[:80], "actions": actions,
            "axes": axes,'''
if s.count(A7) != 1:
    print(f"锚点「归一化」命中 {s.count(A7)} 次", file=sys.stderr)
    sys.exit(1)
s = s.replace(A7, N7, 1)

P.write_text(s, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("7 处锚点全部命中，编译通过")

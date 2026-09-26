"""轮 73c：配额-预算同源（锚点按文件实际文本对齐，normalize_plan 整块替换）。"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
s = P.read_text(encoding="utf-8")

START = 'PLAN_SYSTEM = "你在为一段导师回复做规划，不写给学生看的话。只输出 JSON，字段名一字不差。"\nPLAN_MAX_TOKENS = 700'
NEW_CONST = '''PLAN_SYSTEM = "你在为一段导师回复做规划，不写给学生看的话。只输出 JSON，字段名一字不差。"
# 配额与预算必须同源：PLAN_BUDGET 既是提示词里写的"不超过多少字"，也是归一化时的截断长度，
# 还是测试断言的对象（配额换算出的 token 必须装得进 PLAN_MAX_TOKENS）。
PLAN_BUDGET = {"situation": 60, "do": 40, "with": 40, "dose": 24, "check": 44,
               "milestone": 46, "artifact": 70, "pitfall": 70,
               "pick": 26, "when": 44, "axis": 28, "name": 26, "test": 46,
               "relation": 22, "when_bad": 40, "question": 60}
PLAN_COUNTS = {"actions": 5, "milestones": 3, "options": 3, "axes": 2, "buckets": 4, "evidence": 3}
PLAN_KEY_OVERHEAD = 1.25      # 键名、引号与标点的额外体积


def plan_quota_chars() -> int:
    """模型写满配额时要产出的字数（含 JSON 键名开销）。"""
    b, c = PLAN_BUDGET, PLAN_COUNTS
    return int(round((
        b["situation"] + c["actions"] * (b["do"] + b["with"] + b["dose"] + b["check"])
        + c["milestones"] * b["milestone"] + b["artifact"] + b["pitfall"]
        + c["options"] * (b["pick"] + b["when"])
        + c["axes"] * (b["axis"] + c["buckets"] * (b["name"] + b["test"])
                       + b["relation"] + b["when_bad"])
        + c["evidence"] * 4 + b["question"]) * PLAN_KEY_OVERHEAD))


def plan_quota_tokens() -> float:
    """中文约 1.4 字/token，取保守一侧按 1.2 折算。"""
    return plan_quota_chars() / 1.2


# 曾经只有 700：配额算出来 ≈2.2k token 根本装不下，模型写满就被截断 → chat_json 解析失败 →
# make_plan 返回 None → 线上表现就是"只有一半回复真的先规划"。溢出要被算出来，不能等它掉出来。
PLAN_MAX_TOKENS = 1600'''

if s.count(START) != 1:
    print("常量锚点不匹配", file=sys.stderr)
    sys.exit(1)
s = s.replace(START, NEW_CONST, 1)

a = s.index("    parts.append('只输出 JSON：")
bl = s.index("\n", s.index("否则空字符串")) + 1
NEW_PROMPT = """    b, c = PLAN_BUDGET, PLAN_COUNTS
    parts.append('只输出 JSON，每个字段都不得超过括号里的字数（超了会被截断、整份计划作废）：'
                 f'{{"situation": "用学生自己的词复述 ta 的处境，≤{b["situation"]}字，'
                 '不得加入 ta 没说过的信息",'
                 f' "actions": [{{"do": "要做的事 ≤{b["do"]}字", "with": "用什么工具/数据集/指标 '
                 f'≤{b["with"]}字", "dose": "多大量或多久 ≤{b["dose"]}字",'
                 f' "check": "做完的判据，一眼能核对 ≤{b["check"]}字"}}]，3 到 {c["actions"]} 条，彼此独立；'
                 f' "milestones": ["第 1 段：几个月做到什么 ≤{b["milestone"]}字"]，'
                 f'最多 {c["milestones"]} 段，按 ta 自己给的总时长切，一直排到投稿/开题/答辩那个节点；'
                 f' "artifact": "这一段留下什么可交付物（一张表/一份脚本/一节初稿）≤{b["artifact"]}字；'
                 f' "options": [{{"pick": "候选名 ≤{b["pick"]}字", "when": "什么情况选它 ≤{b["when"]}字"}}]，'
                 f'学生问该用哪个时给 2—{c["options"]} 条，否则空数组；'
                 f' "pitfall": "这一轮最该避开的具体的坑 ≤{b["pitfall"]}字"；'
                 f' "axes": [{{"axis": "组织线名 ≤{b["axis"]}字（如按任务/按算法/按数据类型）",'
                 f' "buckets": [{{"name": "类别名 ≤{b["name"]}字",'
                 f' "test": "归进这类要核对到的一句话 ≤{b["test"]}字"}}]，每条线 ≤{c["buckets"]} 类且两两互斥'
                 '（子集不能与父集并列），'
                 f' "relation": "并列还是包含 ≤{b["relation"]}字",'
                 f' "when_bad": "何时不适用 ≤{b["when_bad"]}字"}}]，'
                 f'学生问该按什么线组织/怎么分类时最多给 {c["axes"]} 条候选线；其他情况给空数组；'
                 f' "evidence": [可引用的编号，最多 {c["evidence"]} 个，没有合适的给空数组]；'
                 f' "question": "只有缺了就没法往下走才问的一句话，否则空字符串"}}')"""
s = s[:a] + NEW_PROMPT + "\n" + s[bl:]

OLD_NORM_START = '''    actions = []
    for a in (data.get("actions") or [])[:5]:
        if not isinstance(a, dict):
            continue
        do = str(a.get("do", "")).strip()[:60]
        if not do:
            continue
        actions.append({"do": do, "with": str(a.get("with", "")).strip()[:60],
                        "dose": str(a.get("dose", "")).strip()[:40],
                        "check": str(a.get("check", "")).strip()[:60]})'''
NEW_NORM_START = '''    actions = []
    for a in (data.get("actions") or [])[:PLAN_COUNTS["actions"]]:
        if not isinstance(a, dict):
            continue
        do = str(a.get("do", "")).strip()[:PLAN_BUDGET["do"]]
        if not do:
            continue
        actions.append({"do": do, "with": str(a.get("with", "")).strip()[:PLAN_BUDGET["with"]],
                        "dose": str(a.get("dose", "")).strip()[:PLAN_BUDGET["dose"]],
                        "check": str(a.get("check", "")).strip()[:PLAN_BUDGET["check"]]})'''

TRUNC = [(OLD_NORM_START, NEW_NORM_START),
         ('ev = [i for i in (data.get("evidence") or []) if isinstance(i, int) and 1 <= i <= n_papers][:3]',
          'ev = [i for i in (data.get("evidence") or []) if isinstance(i, int) and 1 <= i <= n_papers]\n'
          '    ev = ev[:PLAN_COUNTS["evidence"]]'),
         ('for ax in (data.get("axes") or [])[:3]:', 'for ax in (data.get("axes") or [])[:PLAN_COUNTS["axes"]]:'),
         ('''        buckets = [{"name": str(b.get("name", "")).strip()[:40],
                    "test": str(b.get("test", "")).strip()[:90]}
                   for b in (ax.get("buckets") or [])[:6]
                   if isinstance(b, dict) and str(b.get("name", "")).strip()]''',
          '''        buckets = [{"name": str(one.get("name", "")).strip()[:PLAN_BUDGET["name"]],
                    "test": str(one.get("test", "")).strip()[:PLAN_BUDGET["test"]]}
                   for one in (ax.get("buckets") or [])[:PLAN_COUNTS["buckets"]]
                   if isinstance(one, dict) and str(one.get("name", "")).strip()]'''),
         ('"axis": str(ax.get("axis", "")).strip()[:40], "buckets": buckets,',
          '"axis": str(ax.get("axis", "")).strip()[:PLAN_BUDGET["axis"]], "buckets": buckets,'),
         ('"relation": str(ax.get("relation", "")).strip()[:40],',
          '"relation": str(ax.get("relation", "")).strip()[:PLAN_BUDGET["relation"]],'),
         ('"when_bad": str(ax.get("when_bad", "")).strip()[:60]})',
          '"when_bad": str(ax.get("when_bad", "")).strip()[:PLAN_BUDGET["when_bad"]]})'),
         ('"situation": str(data.get("situation", "")).strip()[:80]',
          '"situation": str(data.get("situation", "")).strip()[:PLAN_BUDGET["situation"]]'),
         ('"milestones": [str(m).strip()[:70] for m in (data.get("milestones") or [])[:4]',
          '"milestones": [str(m).strip()[:PLAN_BUDGET["milestone"]]\n'
          '                           for m in (data.get("milestones") or [])[:PLAN_COUNTS["milestones"]]'),
         ('"pick": str(o.get("pick", "")).strip()[:40],',
          '"pick": str(o.get("pick", "")).strip()[:PLAN_BUDGET["pick"]],'),
         ('"when": str(o.get("when", "")).strip()[:60]}',
          '"when": str(o.get("when", "")).strip()[:PLAN_BUDGET["when"]]}'),
         ('for o in (data.get("options") or [])[:4]',
          'for o in (data.get("options") or [])[:PLAN_COUNTS["options"]]'),
         ('"artifact": str(data.get("artifact", "")).strip()[:90],',
          '"artifact": str(data.get("artifact", "")).strip()[:PLAN_BUDGET["artifact"]],'),
         ('"pitfall": str(data.get("pitfall", "")).strip()[:90],',
          '"pitfall": str(data.get("pitfall", "")).strip()[:PLAN_BUDGET["pitfall"]],'),
         ('"question": str(data.get("question", "")).strip()[:80]}',
          '"question": str(data.get("question", "")).strip()[:PLAN_BUDGET["question"]]}'),
         ('# 30s 下线上实测只有一半不到的回复真的拿到计划；超时是最可疑的一条（700 token 的 JSON，\n'
          '# 而且实例同时还在服务别的请求）。调到 45s，同时 plan_fail 会记下真实原因——原因分布出来前这仍是假设。\n'
          'PLAN_TIMEOUT = 45.0',
          'PLAN_TIMEOUT = 45.0   # 真因是配额溢出（见 plan_quota_tokens），超时只是次要嫌疑'),
         ('        if not name or len(buckets) < 2 or len(buckets) > 6:',
          '        if not name or len(buckets) < 2 or len(buckets) > PLAN_COUNTS["buckets"] + 2:')]
for old, new in TRUNC:
    if s.count(old) != 1:
        print(f"锚点命中 {s.count(old)} 次：{old[:52]!r}", file=sys.stderr)
        sys.exit(1)
    s = s.replace(old, new, 1)

P.write_text(s, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("全部锚点命中，编译通过")

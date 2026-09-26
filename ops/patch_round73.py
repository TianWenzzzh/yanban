"""轮 73：把计划的「字段配额」与「token 预算」绑成同一个来源。

根因（算出来而不是猜出来的）：连着三轮加字段之后，计划要求模型产出的 JSON 配额合计 ≈4889 字
（≈3500 token），而 PLAN_MAX_TOKENS 只有 700 → 模型真按配额写满就必然被截断，
chat_json 解析失败 → make_plan 返回 None → 线上表现为"只有 44% 的回复真的走到先规划再写"。
只把上限调大不解决问题：下次再加一个字段又会悄悄溢出。所以配额、截断长度、提示词里的数字
三处必须来自同一份常量，并让测试守着"配额之和 ≤ 预算"。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
s = P.read_text(encoding="utf-8")

OLD_CONST = """PLAN_SYSTEM = "你在为一段导师回复做规划，不写给学生看的话。只输出 JSON，字段名一字不差。"
PLAN_MAX_TOKENS = 700"""
NEW_CONST = '''PLAN_SYSTEM = "你在为一段导师回复做规划，不写给学生看的话。只输出 JSON，字段名一字不差。"
# 配额与预算必须同源：PLAN_BUDGET 既是提示词里写的"不超过多少字"，也是归一化时的截断长度，
# 更是测试断言的对象（配额合计换算的 token 必须装得进 PLAN_MAX_TOKENS）。
PLAN_BUDGET = {"situation": 60, "do": 40, "with": 40, "dose": 24, "check": 44,
               "milestone": 46, "artifact": 70, "pitfall": 70,
               "pick": 26, "when": 44, "axis": 28, "name": 26, "test": 46,
               "relation": 22, "when_bad": 40, "question": 60}
PLAN_COUNTS = {"actions": 5, "milestones": 3, "options": 3, "axes": 2, "buckets": 4, "evidence": 3}
# 一次规划要产出的最坏字数：模型写满配额时的 JSON 体积（含键名与标点，按 1.25 倍算）
PLAN_KEY_OVERHEAD = 1.25


def plan_quota_chars() -> int:
    b, c = PLAN_BUDGET, PLAN_COUNTS
    return int(round((
        b["situation"] + c["actions"] * (b["do"] + b["with"] + b["dose"] + b["check"])
        + c["milestones"] * b["milestone"] + b["artifact"] + b["pitfall"]
        + c["options"] * (b["pick"] + b["when"])
        + c["axes"] * (b["axis"] + c["buckets"] * (b["name"] + b["test"])
                       + b["relation"] + b["when_bad"])
        + c["evidence"] * 4 + b["question"]) * PLAN_KEY_OVERHEAD))


def plan_quota_tokens() -> float:
    """中文约 1.4 字/token，取保守一侧按 1.2 折算成 token。"""
    return plan_quota_chars() / 1.2


# 700 曾经装不下要求产出的量（配额 ≈2.6k token），结果一半以上回复静默退回单次生成
PLAN_MAX_TOKENS = 1600'''

OLD_TIMEOUT = '''# 30s 下线上实测只有一半不到的回复真的拿到计划；超时是最可疑的一条（700 token 的 JSON，
# 而且实例同时还在服务别的请求）。调到 45s，同时 plan_fail 会记下真实原因——原因分布出来前这仍是假设。
PLAN_TIMEOUT = 45.0'''
NEW_TIMEOUT = "PLAN_TIMEOUT = 45.0   # 真因是配额溢出（见 plan_quota_tokens），超时只是次要嫌疑"

OLD_PROMPT = """    parts.append('只输出 JSON：{"situation": "用学生自己的词复述 ta 的处境，不超过 40 字，'
                 '不得加入 ta 没说过的信息",'
                 ' "actions": [{"do": "要做的事", "with": "用什么工具/数据集/指标",'
                 ' "dose": "多大量或多久", "check": "做完的判据，一眼能核对"}]，3 到 5 条，彼此独立；'
                 ' "milestones": ["第 1 段：几个月做到什么", "第 2 段：…", "第 3 段：…"]，'
                 '按 ta 自己给的总时长切段，覆盖到"投稿/开题/答辩"那个节点为止；'
                 ' "artifact": "这一段做完会留下什么可交付的东西（一张表/一份脚本/一节初稿），'
                 '并且说明怎么顺手把它写进论文或开题报告"；'
                 ' "options": [{"pick": "候选做法/方法/工具名", "when": "什么情况下来选它"}]'
                 '，学生问"该用哪个/怎么选"时给 2—4 条，其他情况给空数组；'
                 ' "pitfall": "这一轮最该避开的一个具体坑（点名到工具、指标或做法，不要写通用告诫）"；'"""
NEW_PROMPT = """    b, c = PLAN_BUDGET, PLAN_COUNTS
    parts.append(f'只输出 JSON（每个字段都不得超过括号里的字数，超了会被截断作废）：'
                 f'{{"situation": "用学生自己的词复述 ta 的处境，≤{b["situation"]}字，'
                 f'不得加入 ta 没说过的信息",'
                 f' "actions": [{{"do": "要做的事 ≤{b["do"]}字", "with": "用什么工具/数据集/指标 '
                 f'≤{b["with"]}字", "dose": "多大量或多久 ≤{b["dose"]}字",'
                 f' "check": "做完的判据，一眼能核对 ≤{b["check"]}字"}}]，3 到 {c["actions"]} 条，彼此独立；'
                 f' "milestones": ["第 1 段：几个月做到什么 ≤{b["milestone"]}字"]，'
                 f'最多 {c["milestones"]} 段，按 ta 自己给的总时长切，覆盖到投稿/开题/答辩那个节点；'
                 f' "artifact": "这一段留下什么可交付物（一张表/一份脚本/一节初稿）≤{b["artifact"]}字；'
                 f' "options": [{{"pick": "候选名 ≤{b["pick"]}字", "when": "什么情况选它 ≤{b["when"]}字"}}]'
                 f'，学生问该用哪个时给 2—{c["options"]} 条，否则空数组；'
                 f' "pitfall": "这一轮最该避开的具体的坑 ≤{b["pitfall"]}字"；'"""

for tag, old in (("常量", OLD_CONST), ("超时注释", OLD_TIMEOUT), ("提示词", OLD_PROMPT)):
    if s.count(old) != 1:
        print(f"锚点「{tag}」命中 {s.count(old)} 次", file=sys.stderr)
        sys.exit(1)
    s = s.replace(old, {"常量": NEW_CONST, "超时注释": NEW_TIMEOUT, "提示词": NEW_PROMPT}[tag], 1)

# axes 段的配额也改成从常量来，并把条数压到 2 条 × 4 类
s = s.replace("""                 ' "axes": [{"axis": "组织线名称（如按任务 / 按算法 / 按数据类型）",'
                 ' "buckets": [{"name": "类别名", "test": "一篇要归进这类，能在题录或摘要里核对到的一句话判据"}],'
                 ' "relation": "这些类别之间是并列还是包含（写清楚，不要把子集与它的父集并列）",'
                 ' "when_bad": "这条线在什么情况下不适用"}]，'
                 '学生问"该按什么线组织 / 怎么分类 / 综述骨架怎么搭"时给 2—3 条候选线、每条 3—6 个类别；'
                 '其他情况给空数组；'""",
              """                 f' "axes": [{{"axis": "组织线名 ≤{b["axis"]}字（如按任务/按算法/按数据类型）",'
                 f' "buckets": [{{"name": "类别名 ≤{b["name"]}字",'
                 f' "test": "归进这类要核对到的一句话 ≤{b["test"]}字"}}]，每条线 ≤{c["buckets"]} 类，'
                 f'两两互斥（子集不能与父集并列），'
                 f' "relation": "并列还是包含 ≤{b["relation"]}字",'
                 f' "when_bad": "何时不适用 ≤{b["when_bad"]}字"}}]，'
                 f'学生问该按什么线组织/怎么分类时最多给 {c["axes"]} 条候选线；其他情况给空数组；'""", 1)

# 归一化的截断长度改用同一份配额
TRUNC = [('"plan": {"situation": str(data.get("situation", "")).strip()[:80]',
          '"plan": {"situation": str(data.get("situation", "")).strip()[:PLAN_BUDGET["situation"]]'),
         ('"do": str(a.get("do", "")).strip()[:60],',
          '"do": str(a.get("do", "")).strip()[:PLAN_BUDGET["do"]],'),
         ('"with": str(a.get("with", "")).strip()[:60],',
          '"with": str(a.get("with", "")).strip()[:PLAN_BUDGET["with"]],'),
         ('"dose": str(a.get("dose", "")).strip()[:40],',
          '"dose": str(a.get("dose", "")).strip()[:PLAN_BUDGET["dose"]],'),
         ('"check": str(a.get("check", "")).strip()[:60]})',
          '"check": str(a.get("check", "")).strip()[:PLAN_BUDGET["check"]]})'),
         ('for m in (data.get("milestones") or [])[:4]\n                           if str(m).strip()],',
          'for m in (data.get("milestones") or [])[:PLAN_COUNTS["milestones"]]\n                           if str(m).strip()],'),
         ('"milestones": [str(m).strip()[:70]', '"milestones": [str(m).strip()[:PLAN_BUDGET["milestone"]]'),
         ('"artifact": str(data.get("artifact", "")).strip()[:90],',
          '"artifact": str(data.get("artifact", "")).strip()[:PLAN_BUDGET["artifact"]],'),
         ('"pitfall": str(data.get("pitfall", "")).strip()[:90],',
          '"pitfall": str(data.get("pitfall", "")).strip()[:PLAN_BUDGET["pitfall"]],'),
         ('"question": str(data.get("question", "")).strip()[:80]}',
          '"question": str(data.get("question", "")).strip()[:PLAN_BUDGET["question"]]}'),
         ('for o in (data.get("options") or [])[:4]', 'for o in (data.get("options") or [])[:PLAN_COUNTS["options"]]'),
         ('"pick": str(o.get("pick", "")).strip()[:40],',
          '"pick": str(o.get("pick", "")).strip()[:PLAN_BUDGET["pick"]],'),
         ('"when": str(o.get("when", "")).strip()[:60]}',
          '"when": str(o.get("when", "")).strip()[:PLAN_BUDGET["when"]]}'),
         ('for ax in (data.get("axes") or [])[:3]:', 'for ax in (data.get("axes") or [])[:PLAN_COUNTS["axes"]]:'),
         ('for b in (ax.get("buckets") or [])[:6]', 'for bucket in (ax.get("buckets") or [])[:PLAN_COUNTS["buckets"]]'),
         ('"axis": str(ax.get("axis", "")).strip()[:40], "buckets": buckets,',
          '"axis": str(ax.get("axis", "")).strip()[:PLAN_BUDGET["axis"]], "buckets": buckets,'),
         ('"relation": str(ax.get("relation", "")).strip()[:40],',
          '"relation": str(ax.get("relation", "")).strip()[:PLAN_BUDGET["relation"]],'),
         ('"when_bad": str(ax.get("when_bad", "")).strip()[:60]})',
          '"when_bad": str(ax.get("when_bad", "")).strip()[:PLAN_BUDGET["when_bad"]]})')]
for old, new in TRUNC:
    if s.count(old) != 1:
        print(f"截断锚点命中 {s.count(old)} 次：{old[:40]!r}", file=sys.stderr)
        sys.exit(1)
    s = s.replace(old, new, 1)
s = s.replace('''        buckets = [{"name": str(b.get("name", "")).strip()[:40],
                    "test": str(b.get("test", "")).strip()[:90]}
                   for bucket in (ax.get("buckets") or [])[:PLAN_COUNTS["buckets"]]
                   if isinstance(b, dict) and str(b.get("name", "")).strip()]''',
              '''        buckets = [{"name": str(bucket.get("name", "")).strip()[:PLAN_BUDGET["name"]],
                    "test": str(bucket.get("test", "")).strip()[:PLAN_BUDGET["test"]]}
                   for bucket in (ax.get("buckets") or [])[:PLAN_COUNTS["buckets"]]
                   if isinstance(bucket, dict) and str(bucket.get("name", "")).strip()]''', 1)
P.write_text(s, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("配额-预算同源改造完成，编译通过")

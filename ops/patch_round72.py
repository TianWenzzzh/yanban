"""轮 72：给"计划没产出"装上归因出口（44% 产出率必须能查原因）。"""
import pathlib
import py_compile
import sys

M = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
PR = pathlib.Path(r"E:\AIC智能体迁移包\输出\scripts\probe_gate_yield_v2.py")
m = M.read_text(encoding="utf-8")

REPL_M = [
    ("PLAN_TIMEOUT = 30.0",
     '# 30s 下线上实测只有一半不到的回复真的拿到计划；超时是最可疑的一条（700 token 的 JSON，\n'
     '# 而且实例同时还在服务别的请求）。调到 45s，同时 plan_fail 会记下真实原因——原因分布出来前这仍是假设。\n'
     'PLAN_TIMEOUT = 45.0'),
]
s_block = """        except LLMError:
            plan = None"""
s_block_new = """        except LLMError as exc:
            _plan_fail(intent, f"通道:{type(exc).__name__} {exc}")
            plan = None"""
for old, new in REPL_M:
    if m.count(old) != 1:
        print(f"mentor 锚点命中 {m.count(old)} 次：{old[:30]!r}", file=sys.stderr)
        sys.exit(1)
    m = m.replace(old, new, 1)
if m.count(s_block) != 1:
    print(f"ask_stream 锚点命中 {m.count(s_block)} 次", file=sys.stderr)
    sys.exit(1)
m = m.replace(s_block, s_block_new, 1)
M.write_text(m, encoding="utf-8")
py_compile.compile(str(M), doraise=True)

p = PR.read_text(encoding="utf-8")
old_p = """    if kw.get("plan"):
        plan_ok += 1"""
new_p = """    if kw.get("plan"):
        plan_ok += 1
    else:   # 计划没产出时把 intent.extra 里的原因收上来（44% → 归因，不再靠猜）
        intent = kw.get("intent")
        why = str(getattr(intent, "extra", {}).get("plan_fail", "未记录"))[:70] if intent else "无 intent"
        fail_reasons[why] += 1"""
assert p.count(old_p) == 1
p = p.replace(old_p, new_p, 1)
p = p.replace("plan_ok = 0\nn = 0", "plan_ok = 0\nn = 0\nfail_reasons = collections.Counter()", 1)
p = p.replace("""    print(f"规划阶段产出计划的比例：{plan_ok}/{n} = {100 * plan_ok / max(1, n):.0f}%")""",
              """    print(f"规划阶段产出计划的比例：{plan_ok}/{n} = {100 * plan_ok / max(1, n):.0f}%")
    if fail_reasons:
        print("没产出计划的原因分布：")
        for why, cnt in fail_reasons.most_common(6):
            print(f"  {cnt:>2}× {why}")""", 1)
PR.write_text(p, encoding="utf-8")
py_compile.compile(str(PR), doraise=True)
print("mentor 与探针都已接上 plan_fail 归因，编译通过")

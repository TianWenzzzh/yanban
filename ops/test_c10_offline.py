"""轮 134：C10 判据的离线体检——跑探针**自己那段代码**，不复制一份（复制就会各漂各的）。

正例：产品真渲染出来的 g119（三种形态齐活）。
负控制：把 headline 的「2 篇整篇没撑住」虚报成 3 ⇒ C10 必须判 False，
        否则这条判据是恒真的装饰，接进线上验收也没有意义。
"""
import pathlib
import re

SRC = pathlib.Path("E:/AIC智能体迁移包/输出/scripts/probe_artifact_online.py").read_text(encoding="utf-8")
BLOCK = SRC[SRC.index('sup_n = body.count(\'class="sup\''):SRC.index('print(f"C10')]
HTML = pathlib.Path("C:/Users/Public/g119_refs_precision.html").read_text(encoding="utf-8")
IDS = set(re.findall(r'id="ref-(\d+)"', HTML))
SF = re.search(r"可核对性</strong>：.*?<strong>(\d+)/(\d+)</strong>", HTML, re.S)
print(f"参考文献 id {len(IDS)} 个｜计数分支 {'有' if SF else '没有'}")

good = {"re": re, "body": HTML, "ids": IDS, "sf": SF}
exec(BLOCK, good)
print(f"正例 prec_ok={good['prec_ok']}｜{good['p_msg']}")

bad_html = HTML.replace("其中 <strong>2</strong> 篇整篇没撑住任何一句",
                        "其中 <strong>3</strong> 篇整篇没撑住任何一句")
assert bad_html != HTML, "负控制没改到东西 ⇒ 这条判据看不见被改的那一行"
bad = {"re": re, "body": bad_html, "ids": IDS, "sf": SF}
exec(BLOCK, bad)
print(f"负控制（headline 虚报 3 篇）prec_ok={bad['prec_ok']}｜{bad['p_msg']}")

# 第二条负控制：抽掉一条标签 ⇒ 「每条都该有读数」必须开火
short = bad_html.replace('<span class="sup">挂 0 次</span>', "", 1)
assert short != bad_html
ns = {"re": re, "body": short, "ids": IDS, "sf": SF}
exec(BLOCK, ns)
print(f"负控制（漏一条标签）prec_ok={ns['prec_ok']}｜{ns['p_msg']}")

ok = good["prec_ok"] and not bad["prec_ok"] and not ns["prec_ok"]
print("判读：" + ("正例过、两条负控制都开火 ⇒ C10 接进线上验收有意义" if ok
                else "C10 有判据不咬人，别当它是验收"))
raise SystemExit(0 if ok else 1)

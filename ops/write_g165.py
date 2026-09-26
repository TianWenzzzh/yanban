"""拼 g165：A/B 那场的文献源窗口实况（熔断日志摘录 + 起跑前体检的本地镜像）。"""
import pathlib

BR = pathlib.Path(r"C:/Users/Public/g165_breakers.txt")
OUT = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/evidence/g165_provider_supply_window.txt")
CHECK = """
【起跑前体检 probe_provider_supply.py 的本地镜像（runner stdout，容器里没留这份）】
起跑命令：MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/run_cloud_probe.py \\
            E:/AIC智能体迁移包/输出/scripts/probe_provider_supply.py        => RC=3
  crossref           1643ms 回 3 条 => 活
  arxiv              抛 ProviderUnavailable：arXiv 不可用：HTTP 406 => 不可用
  openalex           抛 ProviderUnavailable：https://api.openalex.org/works 不可用：HTTP 429 => 不可用
  semantic_scholar   抛 ProviderUnavailable：https://api.semanticscholar.org/graph/v1/paper/search 不可用：HTTP 429 => 不可用

P3 httpx 传输层实数外发 8 包（判据 <=4）：https://api.crossref.org/works、https://export.arxiv.org/api/query、
  https://api.openalex.org/works、https://api.openalex.org/works、https://api.openalex.org/works、
  https://api.semanticscholar.org/graph/v1/paper/search、https://api.semanticscholar.org/graph/v1/paper/search、
  https://api.semanticscholar.org/graph/v1/paper/search
   对照：产品自己的 provider_stats() 在这里报 {'calls': 0, 'cache_hits': 0} —— 它数不到探针走的这条路，
   所以本判据不拿它当证据（首版拿了，于是那条线恒真）
判读：一台体检发超过 4 包（多半是内部重试）=> 它自己在刷配额，读数作废（RC=2）
P2/P4 活的源 1 个 | 起跑下限 2 个
（两次跑的差别：第一次还没换包计数器、拿 provider_stats() 读到恒 0，所以那一次只出「活的源 1 个 ⇒ RC=3」，
  没数出包数；换表后这第二次才数出 8 包并当场判 RC=2。两次的「活的源 1 个」一致。）
"""
head = (
    "g165：事项二那场 A/B 的文献源窗口实况（为什么可用对只剩 10/15）\n"
    "来源一：容器裸日志 /tmp/probe_run_probe_gap_subquery_ab_v2.log 里 grep 429 / grep 406 的逐行摘录\n"
    "        （取回命令：remote_sh.py \"grep -c 429 …; grep 429 … | cut -c1-160; grep 406 …\" —— 只读，零外呼）\n"
    "来源二：起跑前体检 probe_provider_supply.py（冻进 tools/snapshots/measure-20260926h）\n"
    "判读：这一场损耗的 5 对全部是「走到检索轮但两臂都 0 卡」，与两臂开关无关；\n"
    "      窗口里 OpenAlex 与 Semantic Scholar 各自把 120→240→480→900s 连击打满、arXiv 406，\n"
    "      只剩 Crossref 活着 => 可用对分母是**供给**的函数，不是料的函数。\n"
    "      下一场起跑前先过 probe_provider_supply.py（活的源 >=2 才许跑）。\n"
    + "=" * 70 + "\n"
)
body = head + "\n【A/B 运行窗口内的熔断日志摘录】\n" + BR.read_text(encoding="utf-8", errors="replace") + CHECK
OUT.write_bytes(body.replace("\n", "\r\n").encode("utf-8"))
txt = OUT.read_bytes().decode("utf-8")
need = ["熔断 900s", "provider openalex", "semantic_scholar", "P2/P4", "8 包"]
print(f"落地 {OUT.stat().st_size} 字节｜缺项={[k for k in need if k not in txt] or '无'}")

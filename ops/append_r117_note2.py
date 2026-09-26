"""轮 117 补记二：g98 第一次跑被我自己叫停 —— 探针读错键名，接地率的分母恒为 0。纯 append。"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """### 轮 117 补记二（2026-09-24 02:4x）：g98 第一次跑到第 12 条被我停 —— 仪器读错了键名

现场：`[7] 长度 1093（前置 1093）｜卡 8｜…｜接地 3/0`。**接地句数 > 带角标句数在结构上不可能**，
只可能是仪器自己读错：`grounding_report` 返回的键是 `cited_sentences`，我在写 rows 那行时
凭猜测用了 `.get("cited", 0)` ⇒ 分母恒 0、分子照常非零。这就是"失败要印返回体形状，别照猜测写归一化"
在同一天以另一种形状复发：不是失败，是**静默的 0**。

🔴 最阴的一点：**两档对账看不见它**。还原器与探针读同一个错键 ⇒ 两边一起错，`✅ 对上了` 照样印。
对账只防"两个消费者分叉"，防不了"共同源头读错"。补的两道：
- 自检 J：直接调产品 `grounding_report`，断言两个键**存在**且 `grounded ≤ cited_sentences`；
- 自检 K + `tier_report` 运行时守卫：任何一条样本 grounded>cited 就印「❌ 结构不可能 ⇒ 这份代价整体作废」。
- 变异 M8（把键名改回我写错的那个）与 M9（把不变量守卫关掉）——**夹具就是今天的事故本身**。
现在自检 **11 项全过**、变异 **M1—M9 九条全部被抓到**。

叫停过程也记一笔（三次踩同一个坑的第四次）：`TaskStop` 只杀本地 SSH 抓取，**容器里的探针还在跑**；
容器里没有 `pkill`，而 `ps -eo args | grep probe_` 把它报成"无进程"——
新增 `输出/scripts/probe_ps_check.py` 扫 `/proc/*/cmdline` 才看见 PID 2730，带 `kill` 参数发 SIGTERM，
边车字节数不再增长 ⇒ 真停了。**判"探针还在不在跑"今后只认 /proc，不认 ps。**
半份现场留档当反面教材：`docs/evidence/g98a_gate_yield_keybug_LOST.txt`（结构不可能的行就在里面）。

h 因此**同轮第三次重冻**（`probe_gate_yield_v2.py` 当前 sha256 前缀 5be1011e）；
理由仍然只成立一次：这份字节**从未产出过被采信的读数**（12 条当场作废）。
`freeze_r117_snapshot.py` 每次重冻都拿快照里那份字节重跑 `--selfcheck`（RC=0）才登记哈希。
"""


def main() -> int:
    old = PATH.read_bytes().decode("utf-8")
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"补记二已 append → {PATH.name}：CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

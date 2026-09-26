"""轮 116 实测段：g97 读数进 ITERATION_LOG + RUNTIME_STATE 顶部改到现状。

两份文件都是 CRLF：先归一换行再落盘，并且断言"追加后仍含原前缀 / 每处锚点只命中一次"。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs")
LOG = ROOT / "ITERATION_LOG.md"
STATE = ROOT / "RUNTIME_STATE.md"

LOG_SECTION = """

### 实测段（g97 回来后补写；判据一字未改）

量具字节已核：容器 `/tmp/probe_gate_yield_v2.py` 的 `sha256sum` == `measure-20260923g` 钉住的
`f24bc80b…` —— 所以"跑的就是钉的这一份"是核过的，不是假设。
产物 `docs/evidence/g97_gate_yield_n50.txt`（50 条、100 次模型调用、探针 RC=0），
`parse_gate_yield_lines.py` 独立复算的逐闸门数字与探针自己印的汇总逐行一致。

- **N0（分母）：过**。带论文卡的回复 **20/50**（空池 30 条：arXiv 406 熔断 3600s、S2 429 反复）
  ⇒ 20 ≥ 8，这条闸门的代价**第一次可读**。轮 115 那轮是"0/48 且没有分母"，两回事。
- **N1（开火即有效）：没有反例，但 n=2 撑不起「有效」**。`no_citation` 在带卡池上开火 **2/20 = 10%**
  （占全量 2/50 = 4%），两条（#34、#40）闸门后都是「无」⇒ 没有一条修不好 ⇒ 不触发回退条款。
  按 N5 的规矩把话说准：**10% 是开火率；2/2 只是"没有反例"，不是"有效率 100%"。**
- **N4（成本）：过**。平均 **2.00 次调用/回复**（线 ≤2.3；轮 115 也是 2.00）。
  开火那 2 条最多多烧 4 次调用，摊在 100 次里看不出来。
- 🔴 **N2、N3 这两条判据写空了——这台仪器根本不产出那两个数。**
  逐样本行只有闸门后的最终长度（`长度 779`），**没有闸门前那份的长度**；汇总里"回复长度中位 516 字"
  也是闸门后的 ⇒ 我预登记的"带卡样本中位长度 闸门后 vs 闸门前 下降 ≤15%"**无从计算**。
  接地率（N3）同理：这台不跑 `grounding_report`。
  ⇒ 两条都记**未测**：既不是"闸门安全"，也不是"闸门有害"。
  教训在轮 115 那条（率判据要两侧有分母）之上再进一格：**预登记的每条判据都必须绑定这台仪器
  真会打印的字段**；写不出对应字段的判据等于事后随便找块地方解释。
  g98 之前给逐样本行补两列：开火样本的 `前置长度` 与 `接地率（产品 `grounding_report` 口径）`。
- **两处顺带看到的**：
  ① `bad_axes` 1/50 → 1/50 是这批里唯一没变好的，而探针旧结论行印的是「全部闸门都在减少违规」——
  那句话把**持平**也说成了减少。已改工作副本（钉住的 g 代字节不动，下次产出读数再开新快照目录），
  现在印「没有闸门让违规变多；但 ['bad_axes'] 前后持平——「没变多」不等于「已修好」」。
  ② **触发过重采样的回复 31/50 = 62%**：整池的闸门都很活跃，`no_citation` 只是其中最小的一条；
  以后谈"某条闸门的代价"别拿全池调用数当它的成本。
- 规划产出 49/50 = 98%，唯一一次失败是 `LLMError: LLM 输出不是合法 JSON`（JSON 写到一半）。

**回退条款回看**：预登记写的是"N1—N4 任一在带卡 ≥8 的池上超标即 `git revert`"。
实测没有一条超标（N2/N3 判「未测」，按同一份预登记「未测」不构成回退理由，也不构成安全证据）
⇒ **闸门留下**，代价维度回到"待有靶子的池子再量"（任务 #19）。
探针本轮在生产库新建 50 个项目（id 在证据文件里），按既有决定不清理、只登记为已知污染。
"""

STATE_PAIRS = [
    ("clock: 轮 1-116 收口（2026-09-23 23:3x，🆕 **轮 116 只动量具、产品代码零改动**：",
     "clock: 轮 1-116 收口（2026-09-24 00:4x，🆕 **g97 回来了：分母第一次读得出，代价仍欠一笔**——"
     "带论文卡的回复 **20/50**（≥8 ⇒ 代价可读），`no_citation` 在带卡池上**开火 2/20 = 10%**，"
     "两条闸门后都归零（**没有反例，但 n=2 不叫「有效」**）；平均 **2.00 次调用/回复**（线 ≤2.3）"
     "⇒ 按预登记**闸门留下**。🔴 但**我预登记的 N2（长度代价）与 N3（接地率）判据写空了**："
     "这台仪器的逐样本行只有闸门后的长度、也不跑 `grounding_report`，那两条**算不出来** ⇒ 记「未测」，"
     "既不算安全也不算有害。新规矩再进一格：**判据必须绑定这台仪器真会打印的字段**，"
     "g98 之前补两列（开火样本的 前置长度 / 接地率）。"
     "顺带：`bad_axes` 1/50→1/50 是这批唯一没变好的，而旧结论行把它印成了「全部闸门都在减少违规」——"
     "结论行已改成区分「没变多」与「已修好」（只改工作副本，钉住的 g 代字节没动）。"
     "旧一轮：23:3x，🆕 **轮 116 只动量具、产品代码零改动**："),
]


def main() -> int:
    old_b = LOG.read_bytes()
    old = old_b.decode("utf-8")
    assert "\r\r\n" not in old and old.count("\r") == old.count("\n"), "日志换行不齐"
    body = (old.rstrip("\r\n") + "\r\n" + LOG_SECTION.replace("\n", "\r\n"))
    assert body.startswith(old.rstrip("\r\n")) and "\r\r\n" not in body
    assert body.count("\r") == body.count("\n")
    LOG.write_bytes(body.encode("utf-8"))
    print(f"实测段纯 append：{len(old_b)} → {len(body.encode('utf-8'))} 字节，"
          f"行数 {old.count(chr(10))} → {body.count(chr(10))}")

    sb = STATE.read_bytes()
    s = sb.decode("utf-8")
    assert "\r\r\n" not in s
    for find, repl in STATE_PAIRS:
        n = s.count(find)
        assert n == 1, f"RUNTIME_STATE 锚点命中 {n} 次（要恰好 1）：{find[:36]}…"
        s = s.replace(find, repl, 1)
    out = s.replace("\r\n", "\n").replace("\n", "\r\n")
    assert out.count("\r") == out.count("\n") and "\r\r\n" not in out
    STATE.write_bytes(out.encode("utf-8"))
    print(f"RUNTIME_STATE 已改：{len(sb)} → {len(out.encode('utf-8'))} 字节，锚点命中恰 1 次")
    return 0


if __name__ == "__main__":
    sys.exit(main())

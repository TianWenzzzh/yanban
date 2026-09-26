"""轮 106 P1 落笔：证据搬运 + 日志追加（字节级，不碰行尾）。"""
import shutil
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
TMP = Path(r"C:\Users\天问\AppData\Local\Temp")
LOG = REPO / "docs" / "ITERATION_LOG.md"

COPIES = [("g71_critique.txt", "g72_critique_depth_after_p0_n3.txt"),
          ("g72_supply.txt", "g72_counter_supply.txt"),
          ("g73_mut_p1.txt", "g73_negative_selfcheck_p1.txt")]
for src, dst in COPIES:
    shutil.copyfile(TMP / src, REPO / "docs" / "evidence" / dst)
    print(f"证据 {dst}（{(REPO / 'docs' / 'evidence' / dst).stat().st_size} 字节）")

ADD = """

## 轮 106 · P1 — 反证注入闸门：先量出「料是有的、尺子量不到」，再决定怎么做

**部署后基线（`g72_critique_depth_after_p0_n3.txt`，P0 那版线上跑的，3 情景 3 份报告）**：
带角标的节 **12/19 = 63%**（g68 是 7/13=54%，但分母从 13 节变 19 节——情景 3 从「0 篇没报告」
变成有报告，**两数不可直接同比**）；角标句 48；分节接地率中位 1.00、接地为 0 的节 0/7；
**相反证据率 0/13 = 0%**（g68 那个 11% 里的 1 落在自动生成的「引用论文」节，正文仍是 0）。

**归因拆分（P0 欠的那笔，`sections_cited` 逐情景打印）**：三份报告里闸门补引用的节共
1 + 2 + 1 = **4 节 / 19 节**。也就是说 63% 中约 21pp 是闸门补的，其余是摘要供给 + 提示词抬起来的；
`g68` 那个「合并效果」到此才算拆开一角。⚠ 单份报告耗时 156—208s（改造前 121—206s），
闸门每题最多 2 次调用这笔账照记。

**为什么不能按文档原写法做**：`probe_counter_supply.py`（`g72_counter_supply.txt`）实测——
三个主题的池子里分别有 **2/8、1/8、4/8 篇**带 "However, … remain unresolved / major challenge"
这类**作者自写的局限原文**，可 `evidence.survey(节首句)` 对每一节都返回 `checked=0 / against=0`。
机制在 `_tokens`：中文按三元组切、英文按词切，**中文论断与英文原文词面永不相交**，
重合词元凑不满 `MIN_TOKENS`。所以「拿 survey 的 against 找料」这条路是死的，
而 `相反证据率` 这把尺在中文报告上**天生测不到东西**——这是度量缺陷，不是内容缺陷。
**没有改这把尺**（改了 g65/g66/g68/g72 就全不可比），改的是写法要求：
注入的第一句必须**照抄原文术语**（如 nonstationarity、protracted cloud transients），
这样读者与尺子才都核对得回原文——这两件事是同一个动作，但要把话说明白。

**落地（`report.py` +114 行，`evidence.survey` 的 hits 加 `idx`）**：
`_limitation_hits` 只在**这一节已经引到的那几篇**里找带否定/局限标记的原文句（语言无关，
且不引入池外内容）；`_counter_evidence` 按接地率从弱到试第一节，把原句连编号递进提示词，
要求写进第一句、挂 [编号]、不得新增数字；**改完用同一把尺复算**
（`survey(新首句)["against"]>=1` 且 `checked>=2` 且接地率不降且编号真挂上），任一不满足整节退回。
一次报告最多 1 次额外模型调用。MOCK 与空池（<2 篇带 ≥80 字摘要）下整个闸门闭嘴，
与补引用闸门共用 `_pool_has_text`。

**本地验证**：`tests2/test_counter_evidence.py` 4 条走 `build_report` 产品路径——
① 原文与编号必须进提示词、改后首句带上 `nonstationarity` + `[1]`、`sections_counterev` 如实上报；
② 🔴 模型只换说法不挂编号 → **必须整节退回**，被拒的文本不许留在正文里；
③ 池子里没有局限原文 → 一次调用都不许发起；④ 首句切分本身。
**负向自检三条变异全红**（`g73_negative_selfcheck_p1.txt`）：退回判定形同虚设 → 1 failed；
找料不看否定标记 → 2 failed；递给模型的不给原文 → 1 failed；全部还原后 4 passed。
G1 **242 passed / 5 deselected / RC=0**（238 基线 + 新增 4）。

**仍未证明**：线上相反证据率会不会真的动起来，要等这一版部署后重跑 `probe_critique_depth`
（基线就是上面的 0/13）。**没有线上读数之前，本节不许被当成「批判深度已改善」引用**。
另有一条已知副作用要认：报告里出现了「工作相关分类」这种模型自造的小节名（情景 3 同时出现
「相关工作分类」与「工作相关分类」两节），说明 `normalize_sections` 的标题纠偏还漏一种写法。
"""

data = LOG.read_bytes()
LOG.write_bytes(data + ADD.encode("utf-8"))
print(f"日志：{len(data)} → {LOG.stat().st_size} 字节")

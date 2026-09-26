"""轮 106 抽查记录：读正文读出来的两个缺陷（分数看不见的那些）。"""
import shutil
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
TMP = Path(r"C:\Users\天问\AppData\Local\Temp")
LOG = REPO / "docs" / "ITERATION_LOG.md"
SRC = TMP / "g74b_reports.txt"
DST = REPO / "docs" / "evidence" / "g74b_read_reports.txt"
DST.write_bytes(SRC.read_bytes())
print(f"证据 {DST.name}（{DST.stat().st_size} 字节）")

ADD = """

### 抽查 2 份线上报告正文（`g74b_read_reports.txt`）——读出两个只看分数看不见的缺陷

**先纠一个口径**：我的抽查探针印的「引用句 5」是正文里 `[n]` 标记的**个数**，
`probe_critique_depth` 印的「引用句 1」是 `grounding_report` 里**带引用且 ≥8 字的句子数**。
两个数不是一回事，别拿来互相印证（这次差点把「5 vs 1」当成读数矛盾）。

1. 🔴 **报告里有占位句**。光伏那份（项目 `575a874bb8eb`）的「相关工作分类」一节正文是
   `（这一节没写出来，需要补）`——模型没产出这一节，`normalize_sections` 补了个**中文占位括号**，
   然后就照着它渲染进知识库、渲染给用户。同一个项目里还并存「工作相关分类」（12 处角标，写得很实）
   与「相关工作分类」（占位）两节——**用户翻到那一节会看到一句模板话**。
   这是产品可见的缺陷，不是度量问题。下一轮该修：缺节要么删掉标题，要么写明「本节暂无可核对内容」，
   不许留占位句冒充正文。
2. **P1 的注入在线上这一版还没落地到正文**。两份报告**每一节的首句都没有拉丁术语**
   （`含拉丁术语 []`），也就是说没有一节的开头是「照抄原文术语的局限句」。
   这份报告（`0f1d1eeddef4`）确实是部署 `d8289e9` 之后生成的，闸门在跑，
   但要么它没找到料、要么改写没通过 `survey` 复算被退回——`probe_critique_depth` 那一版还不会打印
   `sections_counterev`，**光凭这次抽查分不清是哪一种**。
   已把该字段与「每节首句」加进探针，下一跑（`g75`）就能分开：没料 / 被自己退回 / 落地但尺子量不到。
   在那之前，**不许说 P1 有效果，也不许说它没效果**。

**顺带记一条正向读数**：光伏那份「工作相关分类」6 句引用、5 句站得住、1 句挂错篇、真缺 0——
`misnumbered` 与 `true_gap` 分得开之后，这一节的产物确实能对上原文。
"""

data = LOG.read_bytes()
LOG.write_bytes(data + ADD.encode("utf-8"))
print(f"日志：{len(data)} → {LOG.stat().st_size} 字节")

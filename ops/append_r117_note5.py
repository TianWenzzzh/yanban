"""轮 117 补记五：闸门与计数尺是两把**不同口径**的尺——读代码读出来的，不是从读数推的。"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """### 轮 117 补记五：`no_citation` 与 `grounding_report` 是两把尺，Q3 的前提必须换成"两把尺都说 0"

g98 跑到第 42 条时逐样本行出现这个形状：`[42] 长度 591（前置 591）｜卡 8｜闸门前 无｜接地 0/0`。
**手里 8 张卡、计数尺读到 0 句带角标、闸门却没开火** —— 直觉结论是"闸门坏了"。先去读代码（轮 100 的规矩：
归因分不清就回到产品自己那份实现，不要在探针里猜）：

- 闸门用的痕迹正则：`companion/conversation/mentor.py:802`
  `_CITE_TRACE = re.compile(r"\\[\\d{1,2}\\]|【\\d{1,2}】|《")`，
  开火条件是 `mentor.py:839` `thin_citation(text, papers) and not thin`（`no_substance` 为真时**故意不开火**）。
- 我这台计数尺：`companion/literature/evidence.py` 的 `grounding_report`，
  逐句扫，且要求该句 **≥8 字**、只看 `[n]` 与 `《`，**不认 `【n】`**。

⇒ 两边都没错，但**口径不同**：一条只用 `【1】【2】` 挂来源（或引用痕迹落在 <8 字的短句里）的回复，
在闸门眼里"已经挂了"，在计数尺眼里"0 句"。轮 115 那批测试里就有一条明写"`[n]`／`【n】`／`《》` 三种形态都算挂上"，
所以这是**设计如此**，不是缺陷。

**它咬到的是判据本身**：Q3 的原文是"该档开火率 >50% **且**汇总显示『带角标句 0 条』 ⇒ 判闸门在这档没有可治对象 ⇒ 收窄到 ≥200 字"。
如果那个"0 条"是计数尺的 0 而不是闸门的 0，这条判据就会**收窄错方向**——把闸门从"该开火没开火"的池子上撤走。
所以判分器加了一行前提核对，并让它有权否决收窄：
`口径核对：卡>0、计数尺读到 0 句、闸门却没开火 ⇒ N/M 条`，N>0 时 Q3 印「**不判**（两把尺口径不一致）」，
只有 N=0 才允许拿"带角标句 0 条"当证据。配套两条**方向相反**的用例（同批行、闸门确实开过火 ⇒ 收窄照常判出），
`test_judge_g98_offline.py` 现 **13/13 过**。

🔴 这轮又给"两把尺"加了一条笔记：**同一份产物里，判据引用的数字必须与被抓的那个量同一口径**。
轮 90 那次是"改长度"与"数长度"两把尺；这次是"闸门认不认这条有来源"与"我数到几句带角标"两把尺。
下次写"某计数为 0 ⇒ 某结论"之前，先去 grep 被判对象自己那行正则，把两个口径并排写出来看一遍。

**下一步（欠账，别忘）**：让两台尺同口径——要么计数尺也认 `【n】`（改产品 `grounding_report` 会动历史读数的语义，不轻），
要么探针逐样本多印一列「痕 有/无」（直接用产品的 `_CITE_TRACE`，不另写一份正则）。g98 这一跑先按现状判，
Q3 若被否决就照实写「未决・尺子口径不一致」，不硬判收窄。
"""


def main() -> int:
    old = PATH.read_bytes().decode("utf-8")
    assert "轮 117 补记五" not in old, "补记五已写过，别重复 append"
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"补记五已 append → {PATH.name}：CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

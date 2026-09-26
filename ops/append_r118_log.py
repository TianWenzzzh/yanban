"""轮 118 落日志：两把尺的口径差在线上历史报告里量到 0 个对象（数字全来自刚跑的读数）。"""
import pathlib
import sys

LOG = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
HEAD = "## 轮 118 · 两把尺的口径差：线上 258 节里 0 个对象 ⇒ #23 结为「不改」（两次纠正都是仪器自己抓的）"

SECTION = """

## 轮 118 · 两把尺的口径差：线上 258 节里 0 个对象 ⇒ #23 结为「不改」（两次纠正都是仪器自己抓的）

补记六留的欠账是 #23：**先量"痕迹有、计数为 0"的节占比，再决定是否统一两把尺**。
这一轮只做这件事，产品代码零改动。新仪器 `probe_trace_vs_count.py`（快照 `measure-20260924j`），
零模型调用——关键前提不是读代码读出来的：`--selfcheck` 里 F/G/H 三项拿同一句分别喂"空池"与"两篇假论文"，
断言 `cited_sentences` 相等 ⇒ 这个计数只由文本决定，所以量口径差不需要论文料。

### 纠正一：第一次跑扫错了库（仪器拒判，没印任何率）

按轮 116 的经验扫 `messages` 里 `kind=deliver` 的行 ⇒ 线上 459 条里 **447 条一个 `## ` 都没有**，
分母 0、带角标句 0 ⇒ `判读：T3 负控制红…这台仪器此刻判不了任何占比，这个 0 不是「没有口径差」`，RC=2。
真因：**报告正文不落 `messages`**，它由 `knowledge.upsert_note` 写成 `data/knowledge/{project_id}/*.md`
（`companion/knowledge.py:3,29-38`）。改扫 vault 之后才有下面这份读数。
🔴 记这条不是因为改对了，是因为**"扫哪张表"这件事我按上一轮的经验猜了一次**——
被自家负控制挡下来才没写出假结论。负控制（"计数器必须数得到东西"）在这里等于第二双眼睛。

### 纠正二：归因分类有歧义，自检当场把它判红

第一版按"文本里有没有 `[n]`/`《`"分两类，夹具 `细节见【1】。` **同时满足两类**（只有【n】、
且那句还短于 8 字）⇒ `[自检 J]` 红。改成机械判据：把 `【1】` 换成 `[1]` 再数一遍——
数得到 ⇒ **形态差**（对齐 `_CITE_TRACE` 或让计数尺认【n】，两种改法都咬）；
数不到 ⇒ **分句门槛**（只有整节级 `_CITE_TRACE` 咬得到，认【n】不咬）。
两类互斥、且直接对应"哪种改法有用"。判据层（率、退出码、三态）另补 M—S 七项夹具，
现在 **19/19 过**，并配 `mutate_trace_selfcheck.py`：**7 条变异全部被抓到、且红在该抓的那一项**。

### 实测读数（g99，线上 `/app/data/knowledge`，零模型调用；`docs/evidence/g99_trace_vs_count_n258.txt`）

- T0 输入自证：笔记 **53 份**，其中 **1 份没有 `## `**（对话结论类，不是报告）⇒ 进入统计 **52 份**。
- 分母：**258 节**（有标题、不在 `LOCKED_SECTIONS`、正文非空）≫ 预登记的 MIN_SECTIONS=20 ⇒ 率可判。
- T3 负控制：带角标句合计 **596 条** > 0 ⇒ 计数器确实在数，不是恒 0。
- **T1 主读数：`痕有 && 计数 0 ⇒ 0/258 = 0%`｜报告级 `0/52` 份**。
- 机器判读原话：`分母够而 gap=0 ⇒ 线上这条路径**没有对象**，两把尺不用对齐（#23 结为「不改」）`。

⇒ **结论：不改。** `_cite_missing_sections` 那条"用计数尺的 0 挑节"的路径，在线上 52 份历史报告里
一次都没有为 `【n】` 白烧过重写、也没有因此整节退回。轮 117 补记六那个"会白烧"是**机制上成立、
真实数据里没发作**——按轮 113 的规矩，这种就不能记成缺陷，也不能顺手去"修"。

### 已知限制（这条 0 不覆盖什么）

1. 样本是**历史存量 52 份报告**，跨多个 build；它否证的是"过去白烧过"，不是"永远不会出现"。
   ⇒ 守这条的正确形态是把 `probe_trace_vs_count.py` 当**只读巡检**（部署后跑一次，gap>0 再谈改判据），
   而不是把它结论化。
2. g98 里那条"两把尺口径不一致 1/76"**不被这个 0 推翻，也不推翻它**：那台量的是**对话回复**
   （`deliver` 行，整条），这台量的是**报告节**（`## ` 切出来的节）。不同对象、不同分母。
3. 归因只回答"该用哪种改法"，不回答"改了有没有收益"——gap=0 时后一句没有对象。

G1 记数见 `docs/RUNTIME_STATE.md` 顶部 `G1 pytest=` 行；判据 T0—T4 写在仪器文件头（跑前写死）。
"""


def main() -> int:
    text = LOG.read_bytes().decode("utf-8")
    if HEAD in text:
        print("轮 118 一节已在文件里，不重复追加")
        return 2
    before = text.count("\n")
    new = text + SECTION.replace("\n", "\r\n")
    LOG.write_bytes(new.encode("utf-8"))
    chk = LOG.read_bytes().decode("utf-8")
    n = SECTION.count("\n")
    ok = (chk.count("\r") == chk.count("\n") and "\r\r\n" not in chk
          and chk.count("\n") == before + n and chk.startswith(text))
    print(f"append {'OK' if ok else 'FAIL'}｜行 {before} → {chk.count(chr(10))}（+{n}）｜"
          f"CR {chk.count(chr(13))} LF {chk.count(chr(10))}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

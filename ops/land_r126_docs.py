"""轮 126 落文档：RUNTIME_STATE 三处 + ITERATION_LOG 追加一节。

为什么用脚本而不是手改：这三处都是"人维护的那一层"，手改最容易只改一处就以为改完
（`G1 pytest=` 那行从轮 117 起就没人跟，已经漂了 25 条测试）。脚本对每个锚点断言
「恰好命中一次」，改完再断言换行风格没被翻（这仓的 .md 是纯 LF）。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban")
STATE = ROOT / "docs" / "RUNTIME_STATE.md"
LOG = ROOT / "docs" / "ITERATION_LOG.md"

CLOCK_OLD = "clock: 轮 1-125（2026-09-24 07:4x，🆕 **交付物形态补上了"
CLOCK_NEW = (
    "clock: 轮 1-126（2026-09-24 09:1x，🆕 **产物自己报「可核对性」，并把参考文献编号钉回报告那一份清单**："
    "① `report.citable_papers`（先剔无标题、再截 MAX_PAPERS）成为唯一选单表达式，两条生成路径与产物端点共用 —— "
    "产物原先直接 `papers[:6]`，库里只要有一条无标题记录，ref-N 与报告的 [n] 就错位；对账测试拿 "
    "`mentor.papers_block` 逐号比标题。🔴 **本地实测 111 条论文记录 0 条无标题 ⇒ 这条修复在本地池上没咬到**，"
    "只算防漂移，不许写成「线上缺陷已修」。② 产物顶部新增「可核对性」块：`grounding_report` 逐句回连论文原文（零模型调用），"
    "报「接地 x/y + 百分比」并把查无依据的句子原样列出；三态诚实：没有报告笔记 ⇒ 整块不出现，有报告但零句带出处 ⇒ 写「未测」、"
    "正则断言全文不出现 `\\d+%`。③ 综述笔记按 tags 排到最前（不猜标题前缀），端点新增一条走 HTTP 入口的活性测试（漏传 tags 会静默丢整块）。"
    "🔴 **看图当场抓出两处测试全绿的缺陷**：判据名字写错（分母含《篇名》句却标「带角标的句子」，线上「角标 6 处 / 分母 21 句」露馅）"
    "、摘录把 `**粗体**` 露成字面量 ⇒ 改走同一套内联渲染并把死锚点规则管到块内。"
    "验收：G1 **285 passed / 5 deselected**、部署 RC=0、drift RC=0、"
    "`probe_artifact_online.py` 线上 12 个样本 **12/12 走到计数分支**（C6 正对照）+ C7 未测不印百分比，"
    "证据 `g109_artifact_checkability_online.txt`、图 `g108_check_block.png`。旧一轮 07:4x，🆕 **交付物形态补上了")

G1_OLD = "G1 pytest=260 passed"
G1_NEW = "G1 pytest=285 passed"

BUILD_OLD = "线上 build：**轮 115 已部署**（`329ff71`；"
BUILD_NEW = ("线上 build：**轮 126 已部署**（`f2ca781`；sync_cloud RC=0、探活 200、项目数 754→754、"
             "drift RC=0、验收探针 RC=0。再往前一次是轮 115 的 `329ff71`；")

LOG_ENTRY = """
## 轮 126（交付物：让产物自己说得出「哪几句没依据」）
- 维度：诚实性 + 一致性。改动：① `companion/conversation/report.py` 抽出 `citable_papers()`，
  两条生成路径（`rewrite_section` / `stream_report`）与产物端点共用同一份选单表达式；
  ② `companion/artifact.py` 顶部新增「可核对性」块（`evidence.grounding_report`，零模型调用），
  并把综述笔记按 `tags` 排到最前；③ `router.py` 端点把 `tags` 透给渲染层。
- 度量（线上真数据，`g109_artifact_checkability_online.txt`）：12 个「正文带角标」的项目
  **12/12 走到计数分支**；选定样本 a3e3f3dbe496：带出处标记句 21、接地 18（86%）、挂错编号 1、整池查无依据 2。
  其余 11 个样本从 1/3 到 18/18 都有 ⇒ 这块不是恒真装饰。
- 🔴 两条"改了没咬到 / 看图才看得见"，分开记：
  ① 编号同源的修复在本地池上**没有对象**（111 条论文记录里无标题 0 条、前 6 条含无标题的项目 0 个）
     ⇒ 它是防漂移，不是线上缺陷已修；
  ② 测试 15→21 条全绿，但**截图里**判据名字与实际分母不符（标签写"带角标"，实为"[n] 或《篇名》"）、
     摘录露出字面 `**` ⇒ 两处都在"亲眼看图"这一步被抓，改完重新部署再截图确认（`g108_check_block.png`）。
- 验证：G1 285 passed / 5 deselected（+10 条，含走 HTTP 入口的 tags 活性测试与"未测不印百分比"的负测）；
  部署 RC=0 → `check_cloud_drift` RC=0 → 探针 RC=0。
- 已知限制：接地率是**词面**回连（同轮 112 那把尺的口径），它说"这句能在被引论文自己的文字里找到字面依据"，
  不说"这篇论文支持这个论断"；文案里就按这个说法写，不越界。
"""


def patch(path: pathlib.Path, pairs: list[tuple[str, str]], append: str = "") -> None:
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    cr, lf = text.count("\r"), text.count("\n")
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            print(f"锚点命中 {n} 次（要 1 次）：{path.name} :: {old[:40]}… ⇒ 不落盘")
            sys.exit(2)
        text = text.replace(old, new)
    if append:
        if not text.endswith("\n"):
            text += "\n"
        text += append
    out = text.encode("utf-8")
    if cr != out.decode("utf-8").count("\r") or lf > out.decode("utf-8").count("\n"):
        print(f"换行风格被动了（CR {cr} / LF {lf}）⇒ 不落盘")
        sys.exit(2)
    path.write_bytes(out)
    print(f"已写 {path.name}：{len(raw)} → {len(out)} 字节")


patch(STATE, [(CLOCK_OLD, CLOCK_NEW), (G1_OLD, G1_NEW), (BUILD_OLD, BUILD_NEW)])
patch(LOG, [], LOG_ENTRY)

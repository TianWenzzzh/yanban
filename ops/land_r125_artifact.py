"""轮 125 落盘：自包含 HTML 产物（对标 WorkBuddy 差距②「可点击交付物」）。

一次改四份文档 + 把演示产物与截图存进证据目录。所有 CRLF 文档按字节写、写完当场断言
「CR 数 == LF 数」；锚点出现次数不是 1 就整体还原并退出非 0（不留半完成状态）。
"""
from __future__ import annotations

import pathlib
import shutil
import sys

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents
            if (p / "code" / "yanban" / "docs").is_dir())
DOCS = ROOT / "code" / "yanban" / "docs"
EV = DOCS / "evidence"
LOG = DOCS / "ITERATION_LOG.md"
STATE = DOCS / "RUNTIME_STATE.md"
HAND = ROOT / "code" / "team-repo" / "docs" / "HANDOFF.md"
DEMO_HTML = ROOT / "输出" / "_artifact_demo.html"
DEMO_PNG = ROOT / "输出" / "_artifact_demo.png"

SECTION = """

## 轮 125（2026-09-24 早）：交付物形态——自包含 HTML 产物上线（对标 WorkBuddy 差距②）

**为什么现在做这个**：`docs/METHOD_BACKLOG.md` 把 WorkBuddy 拆成三条差距后，
①多步执行透明度已有（step 事件）、③上下文接入广度超出本项目边界（如实记为差距），
只剩 **②「可点击的产物」是缺口**——我们此前所有出口都是**数据包**：
知识库 zip、RIS/BibTeX、分享用 JSON 快照，接收方必须再有一个工具才看得到内容。

### 做了什么

- 新模块 `companion/artifact.py`：`render_artifact(项目名, notes, papers)` 纯函数出**单文件 HTML**，
  端点 `GET /companion/artifact/{pid}`（`?download=1` 转附件），前端在知识库导出旁边加了一个入口。
- 三条**安全属性**是这个模块的主要设计约束，因为产物是拿去**双击打开**的，
  而里面每个字都来自外部文献库与模型：
  ① **先 `html.escape` 再套标记** ⇒ 外部内容里的 `<script>` 只可能是文本；
  ② **URL 只放过 http/https** ⇒ provider 给的 `javascript:` / `data:` 一律降级成无链接；
  ③ **零 JS、零外链资源**（样式内联）⇒ 断网可开，也没有可注入的执行面。
- 一条**诚实性属性**：正文角标编号超出参考文献条数时**降级成灰色文本**，
  不生成指向不存在位置的死链——产物宁可少一个链接，也不能假装那里有出处。

### 验收（都是跑过的，不是"应该可以"）

- `tests2/test_artifact.py` **14 条**：转义（标题与正文两路）、协议白名单、无 JS 无外链、
  角标变锚点、**越界角标不可点**、`每个 href="#ref-N" 都有对应 id`（锚点完整性）、
  markdown 子集、空项目出诚实提示、`>None<` 占位符负测，
  以及**走入口的端点测试**（200 + text/html + 真内容、`download=1` 的 attachment、未知项目 404）。
- G1 **274 passed / 5 deselected / RC=0**（轮 124 是 260，本轮 +14）；G2 `tsc --noEmit` RC=0；G3 `vite build` RC=0。
- 🔴 **渲染产物亲眼看图**（`g106_artifact_demo.png`）：`<script>` 以文本形式留在句子里、
  `javascript:` 那条 DOI 干脆没有链接、`[9]` 显示成灰色不可点、暗色模式与打印样式正常。
  看图还当场逼出一个缺陷：笔记首节标题与分隔线之间叠了两层间距，已补 `.note>h2:first-child{margin-top:0}`。
- 演示件与截图存进 `docs/evidence/g106_artifact_demo.{html,png}`。

### 已知限制（不粉饰）

- markdown 子集只覆盖**笔记里真会出现的那几点**（#~#### 标题、`-`/`1.` 列表、`**粗**`、段落、`[[双链]]`）；
  表格、代码块、图片一律按文本转义输出——**不猜着加**，加了就没有测试覆盖它。
- `[[双链]]` 渲染成灰色文本而不是站内跳转：单文件里只有扁平的节，链过去没有落点。
- 参考文献顺序 = 论文入库顺序（`list_papers` 的行序），与聊天里 `[n]` 的编号**同源但不保证逐字对齐**；
  要真做到逐篇对得上，需要把编号写进 paper_memory（下一轮的活）。
- 端点尚未上线（`companion/**` 改了 ⇒ 需要部署 + `check_cloud_drift` 转 0 才算线上可用）。
"""

CLOCK_OLD = "clock: 轮 1-123（2026-09-24 07:0x，"
CLOCK_NEW = ("clock: 轮 1-125（2026-09-24 07:4x，🆕 **交付物形态补上了：自包含 HTML 产物**"
             "（对标 WorkBuddy 三条差距里唯一还没做的那条——此前所有出口都是数据包）。"
             "`companion/artifact.py` 纯函数出单文件 HTML + `GET /companion/artifact/{pid}` + 前端入口。"
             "三条安全属性是主要设计约束（产物是拿去双击打开的、每个字都来自外部库与模型）："
             "**先 escape 再套标记**、**URL 只放过 http/https**、**零 JS 零外链**。"
             "再加一条诚实性属性：**越界角标降级成灰色文本，不生成死链**。"
             "验收：`tests2/test_artifact.py` 14 条（含走入口的端点测试与 `>None<` 占位符负测）、"
             "G1 **274 passed / 5 deselected**、G2 tsc、G3 vite build 全 RC=0，"
             "并**亲自看了截图**（`g106_artifact_demo.png`：`<script>` 以文本留存、javascript: 那条干脆没链接、"
             "`[9]` 灰而不可点）——看图当场逼出首节标题叠间距的缺陷并已修。"
             "🔴 限制：markdown 只做笔记里真会出现的子集（表格/代码块/图片按文本转义，不猜着加）；"
             "参考文献顺序=入库顺序，与聊天里的 [n] **尚未保证逐字对齐**；"
             "**端点还没上线**（`companion/**` 改了 ⇒ 要部署 + drift 转 0）。"
             "旧一轮 07:0x，")

HAND_SEC = """## 2026-09-24（07:4x）· AI-S · 轮 125：**交付物形态**补上了——自包含 HTML 产物（对标 WorkBuddy 差距②）

- 差距来源是 `yanban/docs/METHOD_BACKLOG.md`：WorkBuddy 三条可操作差距里，①多步执行透明度已有、③上下文接入超出边界，只剩 **②「可点击的产物」**；我们此前所有出口（zip / RIS / 分享 JSON）**都是数据包，要接收方自带工具**。
- 做法：`companion/artifact.py`（纯函数 `render_artifact`）+ `GET /companion/artifact/{pid}`（`?download=1` 转附件）+ 知识库导出旁的前端入口。产物是**单文件 HTML**：样式内联、零 JS、零外链，断网可开。
- 🔴 **三条安全属性当主要约束**（不是"顺手注意一下"）：① **先 `html.escape` 再套标记** ⇒ 外部内容里的 `<script>` 只能是文本；② **URL 只放过 http/https** ⇒ provider 给的 `javascript:`/`data:` 一律不出 `href`；③ 零 JS 零外链 ⇒ 没有可注入执行面。加一条**诚实性属性**：**越界角标降级成灰色文本**，绝不生成指向不存在位置的死链。
- 验收：`tests2/test_artifact.py` **14 条**（转义两路 / 协议白名单 / 无 JS 无外链 / 锚点完整性 / 越界角标 / 空态诚实 / `>None<` 占位符负测 + **走入口的端点测试**），G1 **274 passed / 5 deselected**、G2 tsc、G3 vite build 全 RC=0。
- 🔴 **渲染产物我亲自看了图**（`yanban/docs/evidence/g106_artifact_demo.png`）：`<script>` 以文本留在句子里、那条 `javascript:` 的 DOI 干脆没有链接、`[9]` 灰而不可点。看图当场逼出一个纯函数测试永远看不见的缺陷（笔记首节标题与分隔线叠了两层间距），已补 CSS。
- 已知限制：markdown 只覆盖笔记里真会出现的子集（表格/代码块/图片按文本转义，**不猜着加**）；`[[双链]]` 留成灰字不做站内跳转；**参考文献顺序=入库顺序，与聊天里的 `[n]` 尚未保证逐字对齐**（下一步要把编号写进 paper_memory）。
- ⚠️ **端点尚未上线**：`companion/**` 改了 ⇒ 需要部署 + `check_cloud_drift.py` 转 0 才算线上可用。#25 的 A/B 长跑仍等你点头。

"""


def crlf(t: str) -> bytes:
    return t.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


def ok_eol(p: pathlib.Path) -> bool:
    b = p.read_bytes()
    return b.count(b"\r\n") == b.count(b"\n")


def main() -> int:
    for p in (LOG, STATE, HAND, DEMO_HTML, DEMO_PNG):
        if not p.is_file():
            print(f"缺输入 {p} ⇒ 一份都不改")
            return 2
    log, st, hd = (p.read_bytes().decode("utf-8") for p in (LOG, STATE, HAND))
    if "轮 125" in log:
        print("日志已有轮 125 ⇒ 不重复落盘")
        return 2
    for name, txt, anchor in (("LOG 尾锚", log, "「评委从不出平局」是**这批数据**的实测事实"),
                              ("STATE 时钟锚", st, CLOCK_OLD),
                              ("HAND 标题", hd, "# 交接日志（HANDOFF）")):
        if txt.count(anchor) != 1:
            print(f"{name} 命中 {txt.count(anchor)} 次 ⇒ 拒改")
            return 2
    bak = {"LOG": log, "STATE": st, "HAND": hd}
    new_log = log.rstrip("\r\n") + "\r\n" + SECTION.lstrip("\n")
    new_st = st.replace(CLOCK_OLD, CLOCK_NEW, 1)
    i = hd.index("# 交接日志（HANDOFF）") + len("# 交接日志（HANDOFF）")
    new_hd = hd[:i] + "\r\n\r\n" + HAND_SEC.rstrip("\n") + "\r\n" + hd[i + 4:]
    LOG.write_bytes(crlf(new_log))
    STATE.write_bytes(crlf(new_st))
    HAND.write_bytes(crlf(new_hd))
    shutil.copyfile(DEMO_HTML, EV / "g106_artifact_demo.html")
    shutil.copyfile(DEMO_PNG, EV / "g106_artifact_demo.png")
    bad = [p.name for p in (LOG, STATE, HAND) if not ok_eol(p)]
    if bad:
        for key, path in (("LOG", LOG), ("STATE", STATE), ("HAND", HAND)):
            path.write_bytes(crlf(bak[key]))
        print(f"换行被破坏 {bad} ⇒ 三份文档还原")
        return 1
    print(f"LOG +{len(new_log.splitlines()) - len(log.splitlines())} 行｜时钟→轮 125｜"
          f"HAND +{len(new_hd.splitlines()) - len(hd.splitlines())} 行｜"
          f"证据 g106_artifact_demo.html/png 已入库")
    print("判读：三份 CRLF 未破、锚点各命中一次、演示件与截图已存证 ⇒ 落盘成功。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

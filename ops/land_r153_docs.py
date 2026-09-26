"""轮 153 落档：改 RUNTIME_STATE 的 clock 行与线上 build 行、追加 ITERATION_LOG。

三个 CRLF 文件一律 read_bytes/write_bytes（read_text 会把 CRLF 折成 LF、write_text 会把整份翻行尾），
每处锚点必须恰好命中 1 次，任一不满足就整批不写；改完断言「新文本在且旧锚点不在」并核对 CR 数。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
STATE = ROOT / "docs" / "RUNTIME_STATE.md"
LOG = ROOT / "docs" / "ITERATION_LOG.md"

CLOCK_OLD = "clock: 轮 152（2026-09-25 16:2x–16:5x，"
CLOCK_NEW = (
    "clock: 轮 153（2026-09-25 17:5x–18:2x，🔴 **右栏四个面板「点开全是空的」按实测改成分层空态**："
    "根因不是没做图形化，是四个 tab 的渲染条件全是 `projectId && 有数据`，而 `projectId` 要等第一条助手回复才落地"
    "（`Companion.tsx:190`）⇒ 开口前四连灰字，开口后追问阶段论文 tab 仍灰字；翻译工具（`/companion/translate` 不需要 "
    "projectId）也被 `map` tab 那道闸门一起挡死。改法：`meta` 事件多带三个**派生**字段"
    "（`ready_threshold` 取 `ready_for_search` 的参数默认值、阶段未知按 `STAGE_UNKNOWN_PENALTY` 抬档；"
    "`gap_labels` 取 `CHIP_OPTIONS`/`FIELD_QUESTIONS`；`stage_labels` 取 `RESEARCH_STAGES`），"
    "前端一张 `ProgressCard` 显示理解度＋那条线＋缺项＋八步位，四面板各按自己的空态垫这张卡，"
    "记忆 tab 去掉 `projectId` 闸门改列本轮 `used_memory`，tab 头挂真实计数（0＝读到且为空、无数字＝还没读到）。"
    "本机无障碍树读数（改前→改后）：开口前四面板各 1 行灰字 → 进度卡八步＋「还没开始」；"
    "开口后「阶段：unknown」→「阶段：还没定」，新增「理解度 55%｜到 57% 就去查｜还差 3 项"
    "（你现在在哪一步、想看多新的文献、深度学习什么水平）」，`论文` → `论文 0`。"
    "后端把 `0.52`/`0.05` 从函数体抽成 `SEARCH_THRESHOLD`/`STAGE_UNKNOWN_PENALTY` 并新增 `search_threshold()`"
    "（逐分支行为等价，由 `test_threshold_override_flows_through_both_doors` 钉住），新测试 "
    "`tests2/test_progress_meta.py` 11 条。🔴 两处当场抓到的账：① 负控脚本的正对照**首跑什么都没测**——"
    "`0.52→0.47` 字节同长，`.pyc` 校验键是（源文件 mtime 秒, 长度），同一秒内植入与还原都不足以失效，"
    "运行时读到 0.47 而文件写着 0.52，连本机 SSE 读数都被带偏成「0.546 已放行、2 篇论文」（真实线 0.57，那句不放行）"
    "⇒ 植入/还原后删 `companion/**/*.pyc`，且正对照先自证运行时读到的就是被改过的值；"
    "② 🔴 `webui` 的 `tsc -b` 在本轮之前就是红的（`Intent` 缺 `extra`、`absorb` 缺 `search_error`，"
    "两行原样在 HEAD 的 :184/:195）⇒ 补全类型而不是绕过，并记下「前端构建门长期没人跑」这条事实。"
    "副产品事实：`user_goal` 占置信度权重 2.0 且算 `enough_facts` 一项，却不在 `FIELD_QUESTIONS` 里 ⇒ 反问永远不问它。"
    "G1 389 passed / 2 xfailed / 5 deselected（采集 391，计数门第十一次判红「文档 380／采集 391」）；"
    "证据 `g152_meta_progress_ui.txt`，仪器冻 `measure-20260925r`。本轮动 `companion/**` ⇒ **已部署 + 线上复量**"
    "（sync_cloud RC=0 项目数 755→755、drift RC=0 且 45 个 .py 逐文件一致 + 前端产物逐份核对、"
    "`probe_deployed_meta.py` 线上 13 条判定全过・零模型调用・DB mtime/size 逐位未变、`--plant-net` 红在 Z 且 RC=2）。"
    "🔴 **未达成项（不许读成已验收）**：像素级目视没做成——内置浏览器 `visibilityState=hidden`/`viewport=0x0`，"
    "headless Edge 被在跑的实例挡回（连 `--version` 都不打印），本机 dist 又因 Windows `mimetypes` 把 `.js` 报成 "
    "`text/plain` 而无法直读（改走 vite 8090 才跑起来）⇒ 上面那些数来自**无障碍树与 SSE 契约，不是看图**，"
    "视觉验收待浏览器窗口回前台后补。旧一轮 ")
CLOCK_NEW_TAIL = "轮 152（2026-09-25 16:2x–16:5x，"

BUILD_OLD = "线上 build：**轮 152 已部署**"
BUILD_NEW = ("线上 build：**轮 153 已部署**（sync_cloud RC=0、项目数 755→755、drift **RC=0**（45 个 .py 逐文件一致 "
             "+ 前端产物逐份核对），线上行为复量 `probe_deployed_meta.py` 13 条判定全过・零模型调用・DB 未变、"
             "`--plant-net` 那场红在 Z 且 RC=2；证据 `g152_meta_progress_ui.txt`、仪器冻 `measure-20260925r`；"
             "🔴 像素目视未做，见 clock 行「未达成项」）旧一轮 **轮 152 已部署**")

LOG_ENTRY = """

## 轮 153（2026-09-25 17:5x–18:2x）：右栏四个面板为什么全空——是闸门不是没做图，改成分层空态并把显示值钉回产品自己算的那个数

**用户视角的问题**：`论文 / 知识库 / 记忆 / 导图·工具` 点开都是空的，希望"多点图形化"。

**先量现状再动手**（不凭"面板没做"这句话改代码）：四个 tab 的渲染条件都是 `projectId && 有数据`，
`projectId` 只在第一条助手回复回来时才落地（`Companion.tsx:190`）；有料时面板本身是满的
（筛选条 + 论文卡 + 跨论文对比表 + 综述报告 + Mermaid 导图 + 翻译/检索）。
⇒ 空的是**开口之前**与**追问阶段**这两段，不是面板没实现。翻译工具不需要 projectId，却被 `map` 那道闸门连带挡死。

**改法（分层给，全部用已在飞的字段）**：`meta_event` 多带三个**派生**字段——
`ready_threshold`（`SEARCH_THRESHOLD`，阶段未知再抬 `STAGE_UNKNOWN_PENALTY` 一档）、
`gap_labels`（`CHIP_OPTIONS` 短文案优先，退回 `FIELD_QUESTIONS` 问句）、
`stage_labels`（`RESEARCH_STAGES` 逐键）。前端新增 `components/ProgressCard.tsx`：
理解度条 + 那条线的刻度 + 缺项中文清单 + 八步漏斗位；四面板各自垫它；
记忆 tab 去掉 `projectId` 闸门先列本轮 `used_memory`；tab 头计数区分「读到且为 0」与「还没读到」；
知识库/记忆读失败不再长成"还没有笔记"的样子（`onCount(null)` + 换文案）。

**实测前后数**（本机无障碍树，同一入口 `?page=companion`）：

| 面 | 改前 | 改后 |
| --- | --- | --- |
| 开口前四面板 | 各 1 行灰字 | 进度卡：八步漏斗 +「还没开始」 |
| 表头阶段 | `阶段：unknown` | `阶段：还没定` |
| 论文 tab（追问阶段） | 1 行灰字 | 理解度 55%｜到 57% 就去查｜还差 3 项（你现在在哪一步 / 想看多新的文献 / 深度学习什么水平）｜目前听到的主题：多模态钓鱼网站检测 |
| tab 计数 | 只有论文带数 | `论文 0`（0＝读到且为空；无数字＝还没读到） |

**放行线为什么值得单独抽**：`0.52` 原来直接写在 `ready_for_search` 的签名默认值里，
`threshold + 0.05` 写在函数体里。卡片要显示这条线，前端抄一份字面量就是下一次"文档说 0.52、代码是别的数"。
现在 `SEARCH_THRESHOLD` / `STAGE_UNKNOWN_PENALTY` 是唯一定义处，`search_threshold()` 是三档判定的唯一实现，
`ready_for_search` 反过来用它 ⇒ 逐分支行为不变（`test_threshold_override_flows_through_both_doors` 用 4 个 base 值
双向对账两扇门）。

**闸门会不会咬人（本机负控，`输出/scripts/negctl_progress_meta.py`）**：
P1「把放行线抄第二遍」（函数体里硬编码 0.52/0.05）⇒ 红在 `test_threshold_override_flows_through_both_doors`；
P2「meta 的线钉成字面量」⇒ 红在 `test_meta_event_carries_line_and_labels`；
C1 正对照「只改常量 0.52→0.47」⇒ 全绿（证明测试取的是签名/常量，不是字面量）。三场后逐字节还原核对为 True。

🔴 **首跑那次正对照什么都没测（同长度植入骗过字节码缓存）**：`.pyc` 的校验键是（源文件 mtime 秒, 字节长度），
`0.52→0.47` 长度一样、同一秒内植入+还原，Python 继续吃被植入过的缓存。症状不是测试红，而是**运行时读到的常量与文件不符**
（文件 0.52、`cl.SEARCH_THRESHOLD` 读出 0.47），并把本机 SSE 读数带偏成「conf 0.546 已放行、给出 2 篇」——
真实线上放行线是 0.57，那句根本不该放行。修法：植入/还原后删 `companion/**/*.pyc`，
并在正对照里先断言"运行时读到的就是被改过的值"（L1 里那行 `运行时读到的常量: 0.47`）。
P1/P2 是多行替换、长度变了，所以那两场从头到尾是真的。

🔴 **顺带发现：前端构建门长期没人跑**。`webui` 的 `tsc -b` 在本轮之前就是红的——
`Intent` 接口没有 `extra`（而 `Companion.tsx:184` 一直在读 `intent?.extra`）、
`absorb` 的参数类型没有 `search_error`（:195 一直在读）。两行原样存在于 HEAD。
本轮补全类型（后端 `model_dump` 本来就带这些键），不绕过。

**部署与线上复量**（动了 `companion/**` ⇒ 红线全套）：sync_cloud RC=0（项目数 755→755）、
drift RC=0（45 个 .py 逐文件一致 + 前端产物逐份核对）、
`probe_deployed_meta.py` 在容器里先比三个改动文件的 sha 再**直接调线上那份 `meta_event`**：
13 条判定全过（阶段已知线==参数默认值、阶段未知==默认值+抬档、未知那条确实更高、
标签条数与 gaps 对齐、每条含汉字、表外字段的标签必须没有汉字以自证判据会咬、放行场标签为空、
`stage_labels` 与 `RESEARCH_STAGES` 逐键相同、零模型调用、DB mtime/size 逐位未变），
`--plant-net` 那场红在 Z 且 RC=2。证据 `g152_meta_progress_ui.txt`，仪器冻 `measure-20260925r`。

🔴 **未达成项（写清楚，不当已验收）**：像素级目视没做成。内置浏览器 `visibilityState=hidden`→`viewport=0x0`，
headless Edge 被在跑的实例挡回（连 `--version` 都不打印、不出文件、RC 还是 0），
本机 `webui/dist` 直读又被 Windows `mimetypes` 把 `.js` 报成 `text/plain` 卡住（浏览器按规范拒绝执行 module，
线上 Linux 返回 `text/javascript` 所以没这问题）⇒ 改走 vite 8090 才跑起来。
本轮所有"看到"的读数都来自**无障碍树与 SSE 契约**，不是看图；视觉验收待浏览器窗口回前台后补。

**代价与账**：零模型调用（本机 `LLM_MOCK=1`、线上仪器装雷计数 0）；G1 389 passed / 2 xfailed / 5 deselected
（采集 391，计数门第十一次判红「文档 380／采集 391」，成因 (a) 加了测试没改文档）；
新测试 11 条、新快照 1 个、新证据 1 份。
"""


def crlf(s: str) -> bytes:
    return s.replace("\n", "\r\n").encode("utf-8")


def sub(path: pathlib.Path, pairs: list[tuple[bytes, bytes]]) -> int:
    raw = path.read_bytes()
    cr0 = raw.count(b"\r\n")
    out = raw
    for old, new in pairs:
        if out.count(old) != 1:
            print(f"判读：{path.name} 锚点命中 {out.count(old)} 次（要恰好 1 次）⇒ 整文件不写（RC=2）")
            return 2
        out = out.replace(old, new)
    cr1 = out.count(b"\r\n")
    if cr1 != cr0:
        print(f"判读：{path.name} CR 数从 {cr0} 变成 {cr1} ⇒ 行尾被动过，不写（RC=2）")
        return 2
    path.write_bytes(out)
    for old, new in pairs:
        ok_new = new in out
        ok_old = (old in new) or (old not in out)   # 旧锚点要么被并进了新文本，要么已经不在了
        print(f"  {path.name}：新文本在={ok_new} 旧锚点已让位={ok_old}")
        if not (ok_new and ok_old):
            print(f"判读：{path.name} 改后断言失败 ⇒ 回滚由 git 负责，本轮停在这里（RC=2）")
            return 2
    print(f"  {path.name}：{len(pairs)} 处已改｜CR 前 {cr0} 后 {cr1}｜字节差 {len(out) - len(raw)}")
    return 0


def main() -> int:
    rc = sub(STATE, [
        (crlf(CLOCK_OLD), crlf(CLOCK_NEW + CLOCK_NEW_TAIL)),
        (crlf(BUILD_OLD), crlf(BUILD_NEW)),
    ])
    if rc:
        return rc
    log_raw = LOG.read_bytes()
    cr0 = log_raw.count(b"\r\n")
    add = crlf(LOG_ENTRY)
    LOG.write_bytes(log_raw + add)
    after = LOG.read_bytes()
    cr1 = after.count(b"\r\n")
    want = cr0 + LOG_ENTRY.count("\n")
    print(f"  ITERATION_LOG.md：追加 {len(add)} 字节｜CR 前 {cr0} 后 {cr1}（应为 {want}）｜"
          f"新标题在={crlf('## 轮 153（') in after}")
    if cr1 != want or crlf("## 轮 153（") not in after:
        print("判读：追加后 CR 数与预期不符 ⇒ 行尾被动过（RC=2）")
        return 2
    print("判读：clock / 线上 build / ITERATION_LOG 三处落档完成（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

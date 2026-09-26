"""轮 144 补记落档：日志追加一节 + 时钟换头 + 部署记录换行。

三处都字节级、锚点断言恰好一次，且**可重跑**：已经落过的步骤跳过并在最后统一核对
"本轮锚文本恰好出现一次"，防止重跑把同一节抄第二遍（这个坑本轮已经踩过一次形状）。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
CRLF = bytes([13, 10])
LOG = YB / "docs" / "ITERATION_LOG.md"
RT = YB / "docs" / "RUNTIME_STATE.md"

SECTION = '''

## 轮 144 补记（2026-09-25 06:5x–07:2x）：#25 第三次未测，成因换了类别；顺带抓出部署链不搬仓根模块

**体检跑完了，它和长跑互相打脸。** 容器内只读体检（`measure-20260925d`，零模型调用）判：
控制查询首尾各 8 篇且没掉、**单臂带卡 69/70**、卡数由 crossref 438 + openalex 45 撑起 ⇒ 供给上界够。
而刚收尾的 A/B 是 140 条回复**零条带卡**。同一天、同一容器、同一份池子、同一个
`search_for_intent(limit=8)` 入口——两边都真，差别只在中间那段产品代码。

**不猜，读产品自己落库的诊断。** 新仪器 `probe_card_drop.py`（`measure-20260925e`）以 `mode=ro`
打开沙箱库，按 `projects.created_at` 的小时分桶（沙箱库被多轮长跑复用，不分时间就会把上一轮混进来），
三条互斥判读跑前写死。结果 **D1**：本轮两个时段共 140 条 intent（正好等于 140 条回复）
**全部** `skipped=clarifying`，且抽取后的 topic 是空串；更早时段的行里能看到 `returned=8`
⇒ 检索路径本身是通的。证据 `g136_card_drop_attribution.txt`。

⇒ **#25 的天花板重定**：拦路的既不是规划层、也不是 provider、也不是"提问不够多"，
而是 A/B 的驱动方式——每条提问都作为**新项目的首问**送进去，而「反问轮不检索」是轮 40 用 n=36
盲评立下的设计。所以下一次起跑的硬前置是"把会话推进到检索轮"（两回合：先回答那句反问），
不是再堆提问。**「真实用户是否都以首问结束」这件事没测**（线上没有真实用户），不许把 D1
读成产品缺陷，也不许读成产品没问题。

🔴 **部署链的 P0：`sync_cloud.py` 从来不搬仓根的 `leader.py` / `orchestrator.py`。**
轮 142 的端点修复改的正是这两个文件，而它上线时报的是"sync RC=0、drift 逐文件一致"——
drift 的比对清单是**从 sync 自己的 `tf.add` 行现读**的，清单里没有的文件它永远看不见，
于是两份闸门互相印证了一份没被部署的修复。抓到它的不是任何测试，是**部署后重拍设置页
的 sha 与部署前逐字节相同**（91388/`bf2969749ccd` 两张完全一致）。这与轮 103 的
`sources.py` 漏在清单外是同一类事故，第二次。

修法与验证：sync 的打包与注入清单加上这两个模块（drift 由同一份清单派生，自动跟着扩）；
重新部署 RC=0、探活 200、项目数 754→754、drift RC=0；`/identity` 现在报
`endpoint=http://localhost:8031/rpc` 与 `compose_endpoint=http://literature:8031/rpc`；
**看图确认**六行两列已不同（`g138_settings_light.png`／`_dark.png`，前态 `g133_*`、
中间态 `g137_*`）。数据概览的同心弧也在线上看到了（`g137_data_light.png`，中心 7.6、
图下「合计 38.0 / 50」）。

顺带把批量截图固化成 `输出/scripts/shot_pages.py`（URL 由参数拼、每张独立 profile、
跑完先比对两两 sha）。🔴 它首跑就抓到自己一个新坑：**相对路径的 `--screenshot` Edge 不出文件
且 RC=0**——四张全没落盘，判读行如实判"这批图作废"；改成 `resolve()` 绝对路径后 4/4 出图。
本轮零测试用例改动（只往 `PINNED` 加条目），G1 计数以本文件下方那行为准。
'''

CLOCK_OLD = "clock: 轮 144（"
CLOCK_NEW = ('''clock: 轮 144 补记（2026-09-25 06:5x–07:2x，🔴 **#25 第三次未测，但成因换了类别：不是供给薄，是根本没走到检索轮**'''
             '''——容器内体检判 单臂带卡 69/70、控制查询首尾各 8 篇没掉，而 A/B 的 140 条回复零条带卡；'''
             '''新仪器 `probe_card_drop.py` 读产品自己落库的检索诊断（`mode=ro`、按 `created_at` 小时分桶，'''
             '''因为沙箱库被多轮长跑复用），三条互斥判读里命中 **D1**：140/140 全是 `skipped=clarifying` 且'''
             '''抽取后的 topic 为空串 ⇒ 每条提问都作为新项目**首问**进去，而「反问轮不检索」是轮 40 用 n=36 盲评立下的设计。'''
             '''⇒ #25 的硬前置从"更多提问"改成"把会话推进到检索轮（两回合）"；「真实用户是否都以首问结束」**没测**，'''
             '''这条既不许读成产品缺陷也不许读成产品没问题。🔴 **同轮抓出部署链的 P0**：`sync_cloud.py` 的打包清单里没有'''
             '''仓根的 `leader.py`/`orchestrator.py`，而 drift 的比对清单是**从这份 `tf.add` 现读**的——轮 142 的端点修复'''
             '''因此"部署 RC=0 + drift 逐文件一致"却仍留在旧版，两份闸门互相印证了一件没发生的事（轮 103 的 `sources.py` 同类第二次）。'''
             '''抓到它的不是测试，是**部署后重拍设置页的 sha 与部署前逐字节相同**；修清单→重部署→`/identity` 两列现在不同'''
             '''（localhost vs literature）→**看图确认**（`g138_settings_*`，前态 `g133_*`、中间态 `g137_*`），'''
             '''数据概览的同心弧也在线上看到了。批量截图固化成 `shot_pages.py`，🔴 首跑抓到**相对路径的 `--screenshot`'''
             '''Edge 不出文件且 RC=0**（四张全没落盘，判读行如实判作废），改 `resolve()` 后 4/4。'''
             '''仪器按容器字节冻进 `measure-20260925{d,e}` 并钉 sha256；本轮零测试用例改动 ⇒ G1 计数不动。）旧一轮 '''
             + CLOCK_OLD)

BUILD_OLD = "线上 build：**轮 131 已部署**（`721d278`；"
BUILD_NEW = ("线上 build：**轮 144 已部署**（`b9b4b01`；sync_cloud RC=0、探活 200、项目数 754→754、"
             "drift **RC=0**（清单已含仓根的 `leader.py`/`orchestrator.py`——正是这两个文件此前不在清单内，"
             "轮 142 的修复才「部署了个寂寞」）、线上前后对比看图 `g138_settings_*`（两列已不同）与 "
             "`g137_data_*`（同心弧）。再往前一次是轮 131 的部署（`721d278`；")


def swap(path: pathlib.Path, old: bytes, new: bytes, d_lines: int) -> None:
    raw = path.read_bytes()
    assert raw.count(old) == 1, f"{path.name}：锚点出现 {raw.count(old)} 次，不是恰好 1 次"
    out = raw.replace(old, new)
    path.write_bytes(out)
    crlf = bytes([13, 10])
    assert out.count(crlf) == out.count(b"\n"), f"{path.name}：行尾被翻了"
    assert out.count(crlf) - raw.count(crlf) == d_lines, f"{path.name}：行数差不符"
    print(f"{path.name}: 锚点替换完成｜CRLF {raw.count(crlf)}→{out.count(crlf)}｜字节 {len(raw)}→{len(out)}")


def main() -> int:
    heading = "## 轮 144 补记".encode("utf-8")
    before = LOG.read_bytes()
    if heading in before:
        print("ITERATION_LOG 已有补记节 ⇒ 跳过")
    else:
        LOG.write_bytes(before + CRLF + SECTION.replace("\n", "\r\n").encode("utf-8"))
        after = LOG.read_bytes()
        print(f"Iteration log: +{after.count(CRLF) - before.count(CRLF)} 行")
        assert after.count(heading) == 1, "补记标题不是恰好一次"
    if "clock: 轮 144 补记（".encode("utf-8") in RT.read_bytes():
        print("时钟已换头 ⇒ 跳过")
    else:
        swap(RT, CLOCK_OLD.encode("utf-8"), CLOCK_NEW.encode("utf-8"), 0)
    if "轮 144 已部署".encode("utf-8") in RT.read_bytes():
        print("部署记录已换行 ⇒ 跳过")
    else:
        swap(RT, BUILD_OLD.encode("utf-8"), BUILD_NEW.encode("utf-8"), 0)
    rt = RT.read_bytes()
    for key in ("clock: 轮 144 补记（".encode("utf-8"), "轮 144 已部署".encode("utf-8")):
        n = rt.count(key)
        print(f"核对 {key[:18].decode('utf-8', 'replace')}…：{n} 次")
        assert n == 1, "锚文本重复 ⇒ 本次落档不自洽"
    assert LOG.read_bytes().count(heading) == 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

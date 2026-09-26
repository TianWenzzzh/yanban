"""轮 145 落档第 2 步：PINNED 登记 + ITERATION_LOG 新段 + RUNTIME_STATE clock。

三处都是**字节级**替换（read_bytes/write_bytes）：`docs/RUNTIME_STATE.md` 是 CRLF，
用 read_text/write_text 会把整份文件翻行尾。锚点逐个断言「恰好出现 1 次」，
每处改完再断言「新文本在且旧断言不在」；重复执行有幂等守卫（已落 ⇒ 跳过）。
sha 从快照 README 的表格里**抠**出来，不手抄第二遍。
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
TEST = ROOT / "tests2" / "test_measure_snapshot.py"
LOG = ROOT / "docs" / "ITERATION_LOG.md"
RT = ROOT / "docs" / "RUNTIME_STATE.md"
README = ROOT / "tools" / "snapshots" / "measure-20260925f" / "README.md"

PIN_ANCHOR = '''    "measure-20260925e": {
        "probe_card_drop.py":
            "b83fd1f1acccb64c69c35e039229fea1789f8030cdbbad0f5a23e23f8e4fed3b",
    },
}
'''
PIN_NEW = '''    "measure-20260925e": {
        "probe_card_drop.py":
            "b83fd1f1acccb64c69c35e039229fea1789f8030cdbbad0f5a23e23f8e4fed3b",
    },
    # 25f = 轮 145 的前置量具（外部池 206 条里首问能进检索轮的条数）。这台是**本机**跑的仪器，
    # 没有容器份可比，所以「这份字节真产出过这个读数」由 land_r145_freeze.py 当场跑三场
    # （自检 / 正常 / 植入负控制）并逐场核对退出码来保证，证据正文是当场捕获的 stdout。
    "measure-20260925f": {
        "probe_wants_results.py":
            "%s",
    },
}
'''

LOG_NEW = '''## 轮 145（2026-09-25 07:5x–08:0x）：外部提问池「首问就进检索轮」的条数量成 0；而更该记的是——「零模型调用」那句话本身是假的

**为什么不盲跑第四场。** 轮 144 把 #25 的硬前置改成「把会话推进到检索轮」，那句话当时是从
140 条 intent 的 `skipped=clarifying` **反推**的。这一轮先零成本量一件前提性的事：这批不是我写的
提问里，有多少条**自己的措辞**就能进检索轮（新仪器 `probe_wants_results.py`，判定逐字复刻
`dialogue_manager.prepare_context` 的 `compose_interview_reply(intent) is not None and not wants_results(user_text)`，
并走同一条 `extract_update` 抽取通道）。

**读数**（`g139_wants_results_local.txt`，本机，RC=3）：去重后 206 条，**W1 首问直接进检索 0 条**、
**W1c 规则通道抽出非空 topic 0 条**；两条控制都开着（正对照 = g98 里轮 139 真拿到卡的中文情景 →
直接进检索 True；负对照 = 英语求助句 → 被反问 True）。0 < `POOL_MIN=46`（阈值从 `probe_plan_ab.py`
源码现读，不抄）⇒ 外部池上「带料的 A/B」凑不出分母。这条与线上 D1「140/140 抽取后 topic 空串」
**同轴**（一个在提问池上量规则通道，一个在线上真实流量里量产品自己落的诊断），两条独立证据指向同一件事。

🔴 **v1 的「零模型调用、零网络」是假的，而且当场没被发现。** 文件头那句只是我写的断言，
没有任何东西盯着它。实测（`diag_llm_topic_local.py`）：`extractor.py:227` 是
`capture_topic(text) or llm_topic(text)`，而 `llm_topic` 只在 `LLM_MOCK=1` 时才不联网——
本机没设 ⇒ 每条提问都走进网络分支，**单次 1.32s**（`llm.API_KEY` 为空，请求发不出去，
`except Exception` 把它吞成空串）。v1 那一场因此实际发了约 208 次失败请求，单场耗时从
应有的 0.46s 变成分钟级。发现方式很不利落：我是在**准备冻结这台仪器、复跑一遍核对 stdout** 时
被超时撞出来的，不是在读数当时。⇒ 数没错（0/206 就是「规则通道单独放行几条」），
但**口径写错了**：它不是「产品真实路径会怎么判」——线上 `llm_topic` 是可用的。

**v2 把那句话换成机制**：W0 断言 `llm.LLM_MOCK` 为真（否则 RC=2）；W0b 要求「进入兜底通道的次数
= 规则通道漏掉的条数」（实测 206 = 206）；`--selftest` 植入一次调用必须数到 1；
`PROBE_PLANT_UNWIRE=1` 把计数桩摘掉，**必须红在 W0b**（实得 RC=2）。
🔴 顺带又抓到 v2 自己第一版的坑：W0 那行**印在循环之前** ⇒ 计数恒为 0，一条看着像在自证的门
其实什么都没看。是 W0b（两个读数锁在一起）把这个假 0 照出来的——先有对账判据，才看得见接线错。

**新发现 C（产品侧，本轮只登记不改）**：主题抽取的兜底通道**失败不留痕**——`extractor.py:170-171`
的 `except Exception: return ""` 把「模型没配 / 网络断 / 返回被校验判掉」三种成因压成同一个空串，
线上一条提问为什么没有主题只能从 `research_intents` 的 topic 空串反推（轮 144 的 D1 就是这么读的）。
我的 v1 之所以能自欺五分钟，根因正是这条：被吞掉的异常在仪器侧和产品侧是同一个形状。
改法（分三种计数、把失败原因落进 `_diagnose`）属 `companion/**`，需要单独一轮 + 部署，未动。

**边界（没测的三件事，写清楚）**：① **中文**外部提问里有多少条首问能进检索——本地没有中文真人语料
（#26 仍缺）；② 线上真实路径（`llm_topic` 可用）下这批英语提问有几条能进检索——**没测**，本轮只在
mock 口径下量；③ 两回合（回答反问之后）能进检索的比例——要量的是「驱动器推不推得到检索轮」，
**不是**「真实用户会不会这么说话」，把后者读进这条数就又犯 #26 的错。

**下一步（写死）**：#25 第四次起跑前，先做 ②——把这台仪器原样搬进容器（那里 `llm_topic` 可用）
跑同样的 W0/W0b/W1/W1c/W2，用真路径复量一次；只有那个口径过 `POOL_MIN` 才起 A/B，
不过就把「外部单轮池」这条彻底关掉、按预登记改测「两回合驱动能不能推到检索轮」并如实标成人代写。

本轮零产品代码改动、零测试用例增减（只往 `PINNED` 加一条），G1 计数以本文件下方那行为准；
仪器按本机跑的那份字节冻进 `tools/snapshots/measure-20260925f/`。
'''

CLOCK_NEW = (
    "轮 145（2026-09-25 07:5x–08:0x，🔴 **量具自己被抓：v1 文件头那句「零模型调用、零网络」是假的**"
    "——`extractor.py:227` 的 `capture_topic(text) or llm_topic(text)` 只在 `LLM_MOCK=1` 时才不联网，"
    "本机没设 ⇒ 206 条提问每条都走进网络分支（单次实测 1.32s，`llm.API_KEY` 为空所以全失败、"
    "`except` 吞成空串），v1 那一场实际发了约 208 次失败请求。发现方式是**冻结前复跑核对 stdout 时超时**，"
    "不是读数当时。⇒ 数没错、口径错了：v1 的 0/206 是「规则通道单独放行几条」，不是「产品真实路径会怎么判」。"
    "v2 把断言换成机制：W0 断言 `llm.LLM_MOCK` 为真 + W0b「进入兜底通道的次数 = 规则通道漏掉的条数」"
    "（实测 206=206）+ `--selftest` 植入必须数到 1 + `PROBE_PLANT_UNWIRE=1` 摘桩必须红在 W0b（RC=2）；"
    "🔴 而 v2 第一版又把 W0 那行**印在循环之前** ⇒ 计数恒 0（一条看着自证的门什么都没看），"
    "是 W0b 把这个假 0 照出来的。读数（`g139_wants_results_local.txt`，RC=3）：外部池 206 条去重，"
    "**W1 首问直接进检索 0 条｜W1c 规则通道抽出非空 topic 0 条**，正/负对照都开着，0 < POOL_MIN=46 ⇒ "
    "「带料的 A/B」在外部单轮池上凑不出分母（与线上 D1「140/140 topic 空串」同轴）。"
    "🆕 新发现 C（只登记不改）：`extractor.py:170-171` 的 `except Exception: return ''` 把"
    "「没配 key／网络断／返回被校验判掉」压成同一个空串 ⇒ 线上「为什么没主题」只能反推；"
    "我这次能自欺五分钟，根因就是被吞的异常在仪器侧与产品侧同形。没测的三条：中文外部提问的比例、"
    "线上真路径下这批英语提问的比例、两回合能进检索的比例。下一步先把这台仪器搬进容器按真路径复量，"
    "过 POOL_MIN 才起第四次 A/B。零产品代码改动、零用例增减，仪器冻进 `measure-20260925f`）"
)


def sub_once(path: pathlib.Path, anchor: bytes, new: bytes, tag: str) -> bool:
    raw = path.read_bytes()
    if new in raw:
        print(f"{tag}：已落盘，跳过")
        return False
    n = raw.count(anchor)
    if n != 1:
        raise SystemExit(f"判读：{tag} 的锚点出现 {n} 次（要求恰好 1 次）⇒ 停手，不猜位置（RC=2）")
    path.write_bytes(raw.replace(anchor, new, 1))
    after = path.read_bytes()
    if new not in after or after.count(anchor) != 0:
        raise SystemExit(f"判读：{tag} 改完自检不过 ⇒ 停手（RC=2）")
    print(f"{tag}：已落盘")
    return True


def crlf_ify(path: pathlib.Path, text: str) -> bytes:
    """按目标文件自己的行尾写回：LF 文件保持 LF，CRLF 文件把锚点/正文一起翻译。"""
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def main() -> int:
    m = re.search(r"\| `probe_wants_results\.py` \| `([0-9a-f]{64})` \|",
                  README.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("判读：快照 README 里抠不到 sha ⇒ 先确认冻结步（RC=2）")
    digest = m.group(1)
    if hashlib.sha256((ROOT / "tools/snapshots/measure-20260925f/probe_wants_results.py").read_bytes()).hexdigest() != digest:
        raise SystemExit("判读：README 里的 sha 与快照字节不符 ⇒ 不登记（RC=2）")

    sub_once(TEST, crlf_ify(TEST, PIN_ANCHOR), crlf_ify(TEST, PIN_NEW % digest), "PINNED 登记")

    log_old_last = "本轮零测试用例改动（只往 `PINNED` 加条目），G1 计数以本文件下方那行为准。\n"
    raw = LOG.read_bytes()
    if "## 轮 145" not in raw.decode("utf-8"):
        nl = "\r\n" if b"\r\n" in raw else "\n"
        if raw.count(log_old_last.replace("\n", nl).encode("utf-8")) != 1:
            raise SystemExit("判读：ITERATION_LOG 的尾部锚点不是恰好 1 次 ⇒ 停手（RC=2）")
        LOG.write_bytes(raw + crlf_ify(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：轮 145 段已追加")
    else:
        print("ITERATION_LOG：已有轮 145 段，跳过")

    rt_anchor = RT.read_bytes()
    key = "clock: 轮 144 补记".encode("utf-8")
    if "clock: 轮 145" not in rt_anchor.decode("utf-8"):
        if rt_anchor.count(key) != 1:
            raise SystemExit(f"判读：RUNTIME_STATE 的 clock 锚点出现 {rt_anchor.count(key)} 次 ⇒ 停手（RC=2）")
        RT.write_bytes(rt_anchor.replace(key, ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 144 补记").encode("utf-8"), 1))
        print("RUNTIME_STATE：clock 已推进到轮 145")
    else:
        print("RUNTIME_STATE：clock 已是轮 145，跳过")
    return 0


if __name__ == "__main__":
    sys.exit(main())

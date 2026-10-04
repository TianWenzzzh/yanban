# -*- coding: utf-8 -*-
"""轮 287 S1：clarify 轮那句带角标的回复，到底在哪一步失去角标（零模型调用、零配额、不碰库）。

为什么要这一跑（未决 56③ 的下一格，也是**改自己上一轮的成因**）：
轮 286 落档写的是「`LLM_MOCK=1` 时反问轮走 `dialogue_manager._template_fallback`，不调 `mentor.chat_stream`」，
把夹具失败归到"桩错了通道"。读码后这条**不完整**：`dialogue_manager.py:525—527` 实际是

    streamed = mentor.clean("".join(pieces))
    reply = mentor.repair(streamed, plan=…, **_mentor_kwargs(…)) or _template_fallback(turn)

也就是说：① 正文先过 `mentor.clean`；② 再过 `mentor.repair`（硬闸门链，§0.6 不许绕过的那条）；
③ **只有 repair 返回空**时才落到 `_template_fallback`。于是"屏上没有角标"至少有三种成因，
而轮 286 的读数（handoff 里 `badges: []`）分不开它们——把三种分开正是本探针要做的一件事。

预登记判读（跑之前写死；红了只许改测量、判据实质不放宽）
  Q1 纯函数对照：同一段带 `[1]` 的文本，分别喂 `papers=[]`（反问轮形状）与 `papers=[1 篇]`（交付轮形状），
     各报 clean 前/clean 后/repair 后的**角标多重集**（`_NUM` 现读自 mentor 不另造尺）。
  Q2 分步归因：逐步打印步名与字数变化，**指出是哪一步把 `[1]` 拿掉的**（clean / repair 里的哪条 violations 键）。
     violations 键名取自产品自己的返回，不写死字符串。
  Q3 repair 是否**整段清空**（决定 `_template_fallback` 那一支会不会被触发）：`bool(reply)` 与
     `reply != streamed` 同时打印，两者一起才说明"屏上其实是模板句"。
  Q4 对照轮 285 的机制结论：那轮量到「`mentor.thin_citation` 首条 `bool(papers)` ⇒ 反问轮对它结构性失明」。
     本轮只看 `papers=[]` 这一支有没有别的键开火；**不据此判产品对不对**（本探针不产 RC=1）。

RC 语义：0＝三态读数齐（分步数拿到了）／2＝仪器或 import 坏了（不产产品结论）／3＝两形状逐字相同＝这把尺没分辨力
（此时"没删"读不出任何结论）。
天花板（写死）：① 本机纯函数档，不是线上那一轮的真回复；② `LLM_MOCK=1` 下 repair 内部若调模型走的是确定性 mock，
不产真模型读数；③ 不碰 `data/yanban.db`（本探针不建任何连接）；④ 只回答"角标在哪一步没的"，
不回答"屏上印什么"——后者仍等夹具按本轮结论重造。
"""
import re
import sys

sys.path.insert(0, r"E:\AIC智能体迁移包\code\yanban")
import os
os.environ.setdefault("LLM_MOCK", "1")
sys.stdout.reconfigure(encoding="utf-8")


def die(m, rc=2):
    print("🔴 " + m + " ⇒ RC=%d" % rc)
    sys.exit(rc)


try:
    from companion.conversation import mentor
except Exception as exc:                                  # noqa: BLE001
    die("认路哨兵：import mentor 失败（%r）⇒ 测不了不是产品的错" % (exc,))

for name in ("clean", "repair", "violations", "chat_stream"):
    if not hasattr(mentor, name):
        die("产品函数缺键 %r ⇒ 仪器对不上现状，不猜" % name)

# 角标多重集：用 mentor 自己的正则口径（它怎么数我就怎么数），拿不到才退回字面式
NUM = getattr(mentor, "_CITE_RE", None) or getattr(mentor, "CITE_RE", None)
if NUM is None:
    NUM = re.compile(r"\[(\d{1,2})\]")
    print("  ⚠️ 没找到 mentor 的角标正则常量，退回字面式 `\\[(\\d{1,2})\\]`（已申报，不改判据）")
else:
    print("  角标尺现读自 mentor：%s" % getattr(NUM, "pattern", NUM))


def multiset(t):
    return sorted(NUM.findall(t or ""))


CLARIFY_TEXT = ("先别急着查文献——「图异常检测」这个题目太大了，我暂时没法确定该给你哪一类东西[1]。"
                "你先告诉我两件事：打算投哪个会议或期刊，以及手上有没有已标注的数据集。"
                "有这两条我就能把范围收到能跑的那一小片。")
PAPER = {"id": "p-1", "title": "Spectral outlier scoring for unlabeled graphs",
         "abstract": "We propose spectral outlier scoring that flags anomalous nodes without labels.",
         "citation_count": 45, "year": 2024, "open_access": False}

print("\n=== Q1/Q2 分步：同一段 [1]，两形状对照 ===", flush=True)
rows = {}
for label, papers in (("clarify(papers=[])", []), ("deliver(papers=[1 篇])", [PAPER])):
    try:
        cleaned = mentor.clean(CLARIFY_TEXT)
        repaired = mentor.repair(cleaned, plan=None, papers=papers, gaps=[],
                                 user_text="在吗，我有件事想请教", intent=None)
    except TypeError as exc:                              # 签名不对 ⇒ 按产品签名重调，不猜参数
        print("  （repair 签名不接受这批关键字：%s ⇒ 退到最简调用）" % str(exc)[:120], flush=True)
        cleaned = mentor.clean(CLARIFY_TEXT)
        repaired = mentor.repair(cleaned)
    except Exception as exc:                              # noqa: BLE001
        die("repair/clean 抛了（%r）⇒ 仪器够不着，不产产品结论" % (exc,))
    rows[label] = (cleaned, repaired)
    print("  %-22s 角标 原文=%s clean后=%s repair后=%s｜字数 %d→%d→%d｜repair 返回非空=%s｜repair后==clean? %s"
          % (label, multiset(CLARIFY_TEXT), multiset(cleaned), multiset(repaired),
             len(CLARIFY_TEXT), len(cleaned), len(repaired), bool(repaired), repaired == cleaned), flush=True)

print("\n=== Q2b 逐步点名：repair 尾巴上是哪一步把 [1] 拿掉的（函数名从 mentor 现读，不硬写）===", flush=True)
names = [n for n in dir(mentor)
         if any(t in n for t in ("strip", "thin", "citation", "citations")) and callable(getattr(mentor, n))]
print("  候选步名（现读）=%s" % names, flush=True)
cur = mentor.clean(CLARIFY_TEXT)
for n in names:
    fn = getattr(mentor, n)
    for how, kwargs in (("papers=[]", {"papers": []}), ("papers=[1篇]", {"papers": [PAPER]})):
        try:
            try:
                out = fn(cur, intent=None, user_text="在吗，我有件事想请教", history=None,
                         memory_ctx="", gaps=[], plan=None, followup_ctx="", profile_ctx="", **kwargs)
            except TypeError:
                out = fn(cur, **kwargs)
        except Exception as exc:                          # noqa: BLE001
            print("  %-34s %-12s 调不动（%s）⇒ 只申报，不当结论" % (n, how, type(exc).__name__), flush=True)
            continue
        after = multiset(out if isinstance(out, str) else "")
        print("  %-34s %-12s 角标 %s → %s｜字数 %d→%d" % (n, how, multiset(cur), after,
                                                          len(cur), len(out or "")), flush=True)

print("\n=== Q3 violations：这条文本在 products 眼里开了哪些键 ===", flush=True)
for label, papers in (("clarify(papers=[])", []), ("deliver(papers=[1 篇])", [PAPER])):
    try:
        v = mentor.violations(CLARIFY_TEXT, papers=papers)
    except TypeError as exc:
        print("  （violations 签名不接受 papers=：%s ⇒ 只报它认得的调用）" % str(exc)[:120], flush=True)
        v = None
    except Exception as exc:                              # noqa: BLE001
        die("violations 抛了（%r）⇒ 仪器够不着" % (exc,))
    if v is not None:
        keys = sorted([k for k, val in (v.items() if isinstance(v, dict) else []) if val]) \
            if isinstance(v, dict) else v
        print("  %-22s 开火的键=%s" % (label, keys), flush=True)

a = multiset(rows["clarify(papers=[])"][1])
b = multiset(rows["deliver(papers=[1 篇])"][1])
print("\n=== 判读 ===", flush=True)
if a == b and rows["clarify(papers=[])"][1] == rows["deliver(papers=[1 篇])"][1]:
    print("判读：两形状逐字相同 ⇒ 这把尺没分辨力（本探针读不出『删／不删』）⇒ RC=3")
    sys.exit(3)
print("两形状不同（clarify repair 后角标=%s／deliver=%s）⇒ 分步数拿到了 ⇒ RC=0" % (a, b), flush=True)
sys.exit(0)

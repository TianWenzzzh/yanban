"""轮 235：把「重采样预算耗尽后交付的那一版从没过量尺」从读码推断做成零配额本地实测。

起因（线上实测）：r235 四个屏面红样本里，样本3/4 的台账是 `rounds=2` 但 `over_shape` 只开火 1 次
（另一次是 no_echo／false_memory），而屏上正文分别是 9 句 571 字、7 句 275 字。若"最后一版也过尺"，
这种组合不该出现。`mentor.repair()`（companion/conversation/mentor.py:1126）的结构是
「先量、违规才重采样」，循环体最多 `REPAIR_ROUNDS` 次 ⇒ 预算耗尽时交回的那一版没有被量过。

判据（跑前写死，全部本地、不联网、不碰线上库）：
  G1 桩：`mentor.chat` 每次交回一个"形状仍超标"的**互不相同**的候选；初始版也超标。
  G2 尺：包一层 `violations` 间谍，记录 (调用方函数名, 文本, 这一版判红与否)，
       所以"谁量的、量的哪一版、量出什么"逐条可查。
  G3 缺陷成立 ⇔ repair 返回的那一版，从未作为 `repair` 这一层的入参进过量尺。
  G4 分辨力对照（必须同时成立）：把桩改成"第一次重采样就交回守形状的版本" ⇒ 返回的那一版**必须**
       被 repair 量过。少了这条，G3 的"没量过"可能只是间谍没接上。
  G5 附带读数：对交付版现场再算一次 `over_shape` ⇒ 说明"补这一次量尺会不会判红"（不是产品行为，
       是给修法提供界）。

退出码：RC=0 缺陷实测成立（G3+G4 都判对）；RC=3 缺陷不成立（G3 红）；RC=2 尺子没装好
        （G4 红或任何异常）⇒ 一切结论作废，不读成「闸门没问题」。

追加读数模式（G6，在 G1–G5 判读落定之后加的，不动上面五条的界）：
  `--rounds N` 把 `mentor.REPAIR_ROUNDS` 临时改成 N，再跑同一条 G3。
  问的是预登记那格处置（「只给形状违约单开一轮重采样」）到底补不补得上"最后那一量"——
  读数单独落到 `r235_final_gap_rN.log`，G1–G5 那份日志不被它覆盖。
"""
import os
import sys

os.environ["LLM_MOCK"] = "1"

from pathlib import Path

ROOT = Path.cwd()
if not (ROOT / "companion").is_dir():
    print(f"必须从仓根 code/yanban 起（当前 {ROOT} 下没有 companion/）⇒ 仪器没连上")
    sys.exit(2)
sys.path.insert(0, str(ROOT))

from companion.conversation import mentor            # noqa: E402
from companion.intent import extractor               # noqa: E402
from companion.intent.model import ResearchIntent    # noqa: E402

ROUNDS = None
for _a in sys.argv[1:]:
    if _a.startswith("--rounds="):
        ROUNDS = int(_a.split("=", 1)[1])

USER = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。"
HISTORY = [{"role": "user", "content": "我之前说想做异常检测"}]
SUFFIX = f"_r{ROUNDS}" if ROUNDS else ""
LOG = ROOT.parent.parent / "输出" / "_logs" / f"r235_final_gap{SUFFIX}.log"

# 线上真实形态（r235 样本8 交付版 68 字）：整篇是编号列表、句数=1 ⇒ 命中 over_shape 的列表那一半
BAD = ["1. KDD Cup 99 \n2. CIC IDS 2012 \n3. NSL-KDD \n4. KDD Cup 2012",
       "1. Cora\n2. CiteSeer\n3. PubMed",
       "1. Enron Corpus\n2. WADI",
       "1. Mendeley\n2. Figshare"]
GOOD = "图神经网络在异常检测里最常用的公开数据集是 KDD Cup 99。"

ORIG_VIOLATIONS = mentor.violations
ORIG_CHAT = mentor.chat
ORIG_ROUNDS_VALUE = mentor.REPAIR_ROUNDS


def intent():
    it = ResearchIntent(project_id="t-gap", topic="图神经网络异常检测")
    it.apply_update(extractor.extract_update("深度学习学过一点", it))
    return it


def run(cands):
    """跑一次 repair：初始版取 cands[0]，第 k 次重采样取 cands[k]。返回 (交付文本, 量尺记录)。"""
    calls, out = [], []

    def spy(text, **kw):
        v = ORIG_VIOLATIONS(text, **kw)
        out.append((sys._getframe(1).f_code.co_name, text, any(v.values())))
        return v

    async def fake_chat(prompt, **kw):
        calls.append(1)
        return cands[min(len(calls), len(cands) - 1)]

    mentor.violations = spy
    mentor.chat = fake_chat
    if ROUNDS:
        mentor.REPAIR_ROUNDS = ROUNDS
    try:
        delivered = mentor.repair(cands[0], user_text=USER, intent=intent(),
                                  history=HISTORY, papers=[])
    finally:
        mentor.violations = ORIG_VIOLATIONS
        mentor.chat = ORIG_CHAT
        mentor.REPAIR_ROUNDS = ORIG_ROUNDS_VALUE
    return delivered, out


lines = []
rc = 2
try:
    delivered, seen = run(BAD)
    by_repair = [t for (who, t, _) in seen if who == "repair"]
    g3 = delivered not in by_repair

    d2, seen2 = run([BAD[0], GOOD])
    g4 = d2 in [t for (who, t, _) in seen2 if who == "repair"]

    g5 = mentor.over_shape(delivered, USER)

    lines.append(f"模式：REPAIR_ROUNDS 临时={ROUNDS if ROUNDS else f'产品值 {ORIG_ROUNDS_VALUE}'}"
                 f"｜G6 只在 --rounds 模式下才有意义")
    lines.append(f"G1 桩候选 {BAD[1:]}｜repair 返回的交付版={delivered!r}")
    lines.append(f"G2 量尺调用共 {len(seen)} 次｜调用方 "
                 f"{ {w: sum(1 for x, _, _ in seen if x == w) for w, _, _ in seen} }")
    for i, (who, t, hit) in enumerate(seen):
        lines.append(f"   第{i + 1}次 caller={who} 判红={hit} 过尺文本={t!r}")
    lines.append(f"G3 交付版从未被 repair 这一过量尺（缺陷成立）：{g3}")
    lines.append(f"G4 分辨力对照：第二次就守形状时，交付版确实被 repair 量过：{g4}"
                 f"（该次量尺 {len(seen2)} 次，交付版={d2!r}）")
    lines.append(f"G5 交付版若补一次量尺会不会判红 over_shape={g5}")
    if not g4:
        lines.append("判读：G4 红 ⇒ 间谍没接上或 repair 结构与我读到的不同，本轮一切结论作废 ⇒ RC=2")
        rc = 2
    elif g3:
        lines.append("判读：G3+G4 同时成立 ⇒ 「交付的那一版没过量尺」是实测，不是读码推断 ⇒ RC=0")
        rc = 0
    else:
        lines.append("判读：G3 不成立 ⇒ 交付版确被量过，这条推断作废 ⇒ RC=3")
        rc = 3
except Exception as exc:            # 尺子坏了单独一档，不混进产品结论
    lines.append(f"仪器异常：{type(exc).__name__}: {exc}")
    lines.append("判读：尺子没装好 ⇒ RC=2（不读成「闸门没问题」）")
    rc = 2

text = "\n".join(lines) + "\n"
LOG.parent.mkdir(parents=True, exist_ok=True)
LOG.write_text(text, encoding="utf-8")
print(text, end="")
print(f"读数文件：{LOG}")
sys.exit(rc)

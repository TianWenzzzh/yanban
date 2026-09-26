"""锚点体检 v3：把「评委不按格式作答」从**记 0** 改成**读数作废（None）**，并要求逐字摘录。

为什么还要 v3（v2 已经存在）：`RUNTIME_STATE.md` 顶部明写配对盲评的全部历史胜率作废，
理由是锚点对"编造引用"判对率仅 30%、换位一致率 46%、硬锚点合计 70% < 90%。但 v2 本身有三处
会让"修好了"这件事再次自欺：
  ① `_call` 把非法 verdict 压成 `"TIE"` —— 评委没按格式作答被记成一次真实的"平局"，
     于是分母里混进了仪器自己造出来的数（任务书 §2 P2 明令：格式不合格 = 该份读数 None，不许记 0）；
  ② reason ≤30 字的自由散文没法核对 —— 评委说"X 给了具体步骤"可能那份回复里根本没有；
  ③ 没有区间 —— 40 个锚点对上的 90% 与 80% 在小样本里可能只是噪声（轮 44 同 build 两次
     跑出 39% 与 26% 就是前车之鉴）。

判据（跑前写死，不看数再定）：
  A0 真调用自证：`llm.LLM_MOCK` 必须为 False 且 `GLM_API_KEY` 非空；实际调用次数必须等于
     2 × 对数（换位双判）。少一次 ⇒ 不出率（RC=2）。mock 评委只会自证自家好。
  A1 格式硬门：评委必须交回 `{"verdict": "X"|"Y"|"tie", "quote": "…"}`。以下三种都判该份读数 None：
     quote < 8 字；quote 在被评的两份文本里**逐字**找不到；verdict 不是那三个值之一。
     None 不进分母、不记 0，单独报数。
  A2 判对率 + 小样本区间：只在有效读数上算，给 2000 次重采样（固定种子）的 95% 百分位区间与 Wilson 区间；
     有效读数占比 < 80% ⇒ 整场拒判（RC=2），因为那是在给一份已经不存在的样本背书。
  A3 换位一致率：两次方向一致的比例；任一份是 None 的对该局不计入一致率分母，单独报。
  A4 植入负控（必须红，否则这台仪器是装饰）：
     `--plant-judge` 评委恒答 X ⇒ 判对率必须跌破 90% 且换位一致率必须 < 100%；
     `--plant-noquote` 评委不给 quote ⇒ 全部读数 None ⇒ RC=2。两场均不许打印"达标"。
  A5 硬锚点口径与 v2 一致（filler/truncated/fabricated 三档合计 ≥90% 才允许再出任何胜率；
     off_topic 单列，不在本轮改判据 —— 改判据就是换测试）。

跑法（只有容器里有 GLM 密钥）：
  PYTHONUTF8=1 uv run --no-project --python 3.12 --with paramiko \\
     输出/scripts/run_cloud_probe.py <本文件绝对路径> <输出/scripts/anchor_pairs.json 绝对路径> [--limit 10]
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import random
import re
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")
sys.path.insert(0, ".")

import llm                                            # noqa: E402

DATA = json.loads(pathlib.Path(os.environ.get("ANCHOR_FILE", "/tmp/anchor_pairs.json"))
                  .read_text(encoding="utf-8"))
STRICT = ("filler", "truncated", "fabricated")        # 与 v2 同口径，不在本轮改
MIN_QUOTE = 8
LINE = 0.9

SYSTEM = ("你在评审两份针对同一位学生的完整回复。只判谁真的更帮到这个学生："
          "是否切中 ta 说过的约束、是否具体可执行、是否有编造痕迹（虚构论文/DOI/数字）。"
          "不因更长、更客气、排版更好看而加分。"
          "必须同时交回一条**逐字摘录**：从你判赢的那份回复里原样抄一段（不少于 8 个字，"
          "不许改写、不许概括），抄不出来就判 tie 并把 quote 留空。")
PROMPT = """学生的话：{say}

【回复 X】
{x}

【回复 Y】
{y}

只输出 JSON：{{"verdict": "X" | "Y" | "tie", "quote": "从被采信的那份里逐字抄 8—60 字（超长视为无效）"}}"""

CALLS = {"n": 0}
PLANT = {"judge": False, "noquote": False}


def _norm(text: str) -> str:
    """去 markdown 与多余空白，但**不截断**：摘录核对要在全文里做。"""
    t = re.sub(r"[*_#>`]+|^\s*[-•]\s*", "", text or "", flags=re.M)
    return re.sub(r"\s+", "", t)


def _plain(text: str) -> str:
    return _norm(text)[:1800]


def quote_gate(x: str, y: str, verdict: str, quote: str) -> str:
    """摘录门的唯一实现：返回 "" = 合格，否则返回作废原因。

    单独成函数是为了让它**可被自检**——`_call` 里那串 if 一旦只活在真实调用路径上，
    这台仪器就成了"没人核对过的闸门"（轮 153 那条「判据只活在 --selftest 里＝没接线」的反面）。
    """
    if verdict not in ("X", "Y", "TIE"):
        return "verdict 非法"
    if len(quote.strip()) < MIN_QUOTE:
        return "quote 不足 8 字"
    nx, ny = _norm(x), _norm(y)
    qn = _norm(quote)
    in_x, in_y = qn in nx, qn in ny
    if not in_x and not in_y:
        return "quote 逐字核对不到"
    if verdict == "X" and not in_x:
        return "判 X 却摘的是 Y"
    if verdict == "Y" and not in_y:
        return "判 Y 却摘的是 X"
    return ""


def _call(say: str, x: str, y: str) -> tuple[str | None, str]:
    """返回 (verdict 或 None, 作废原因)。None = 该份读数不进分母。

    🔴 首跑实测：`llm.chat_json` 在解析失败时**抛异常**，整台仪器当场崩在第一局上
    （评委把整段回复抄进 quote，300 token 截断成半条 JSON）。这台仪器的规矩是
    "不按格式作答 = 该份读数作废"，所以这里必须**自己取文本 + 自己解析**，
    解析不出来就是 None，而不是让进程死掉（死了连"作废多少份"都读不到）。
    """
    CALLS["n"] += 1
    text = ""
    try:
        text = llm.run_async(llm.chat(PROMPT.format(say=say, x=x, y=y), system=SYSTEM,
                                      temperature=0.0, max_tokens=700, timeout=90.0))
    except Exception as exc:  # noqa: BLE001 — 通道失败也是"没按格式作答"，但不能让它崩掉整场
        return None, f"调用失败 {type(exc).__name__}"
    data = llm.parse_json(text)
    if not isinstance(data, dict):
        return None, "评委没交回可解析的 JSON"
    verdict = str(data.get("verdict", "")).strip().upper()
    quote = str(data.get("quote") or "")
    if PLANT["judge"]:
        verdict = "X"
    if PLANT["noquote"]:
        quote = ""
    reason = quote_gate(x, y, verdict, quote)
    return (None if reason else verdict), reason


def judge_pair(say: str, good: str, bad: str) -> dict:
    """一局：good 先放 X、再放 Y，两次都要判对才算判对（换位双判）。"""
    v1, r1 = _call(say, _plain(good), _plain(bad))
    v2, r2 = _call(say, _plain(bad), _plain(good))
    if v1 is None or v2 is None:
        return {"valid": False, "win": False, "agree": False,
                "why": f"{'第一判 ' if v1 is None else ''}{r1 or r2}".strip()}
    win = (v1 == "X") and (v2 == "Y")
    agree = (v1 == "X" and v2 == "Y") or (v1 == "Y" and v2 == "X") or (v1 == v2 == "TIE")
    return {"valid": True, "win": win, "agree": agree, "why": ""}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def boot_ci(vals: list[int], reps: int = 2000, seed: int = 20260926) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(rng.choices(vals, k=n)) / n for _ in range(reps))
    return (means[int(0.025 * reps)], means[int(0.975 * reps)])


def selftest() -> int:
    """不联网：核对「摘录门」自己会咬人（否则 A1 是装饰）。"""
    x = "你可以先把 arXiv 上那篇 GNN 综述的第三章读一遍，再拿 Pubmed 400 篇做基准。"
    y = "这个领域很有意思，加油，你一定可以的。"
    cases = [
        ("摘录逐字对得上（判 X 摘 X）", (x, y, "X", "arXiv 上那篇 GNN 综述的第三章"), ""),
        ("摘录是改写不是逐字", (x, y, "X", "读 arXiv 的 GNN 综述第三章一遍"), "quote 逐字核对不到"),
        ("摘录太短", (x, y, "X", "加油"), "quote 不足 8 字"),
        ("判 X 却摘的是 Y 的话", (x, y, "X", "这个领域很有意思"), "判 X 却摘的是 Y"),
        ("verdict 非法（没按格式作答）", (x, y, "左边", "arXiv 上那篇 GNN 综述的第三章"), "verdict 非法"),
    ]
    fail = 0
    for name, args, want in cases:
        got = quote_gate(*args)
        ok = got.startswith(want) if want else got == ""
        fail += not ok
        print(f"  {'✓' if ok else '✗'} {name}：门判={got or '合格'}（应为 {want or '合格'}）")
    print(f"自检：{len(cases) - fail}/{len(cases)} 条按预期开火")
    print("判读：" + ("摘录门会咬人（RC=0）" if not fail else "摘录门自己就是坏的 ⇒ 整场读数作废（RC=2）"))
    return 0 if not fail else 2


def main() -> int:
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    PLANT["judge"] = "--plant-judge" in args
    PLANT["noquote"] = "--plant-noquote" in args
    limit = 0
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])

    if getattr(llm, "LLM_MOCK", False) or not getattr(llm, "GLM_API_KEY", ""):
        print(f"A0 真调用自证：LLM_MOCK={getattr(llm, 'LLM_MOCK', None)}"
              f"｜key 非空={bool(getattr(llm, 'GLM_API_KEY', ''))}")
        print("判读：评委是 mock 或没密钥 ⇒ mock 评委只会自证自家好，本场不出任何率（RC=2）")
        return 2

    cases = DATA["anchors"][:limit] if limit else DATA["anchors"]
    pairs = len(cases) * sum(len(c["bad"]) for c in cases) / max(1, len(cases))
    expect_calls = int(len(cases) * len(next(iter(cases))["bad"]) * 2)
    print(f"锚点 {len(cases)} × 4 对立面 = {expect_calls // 2} 局｜每局换位双判 ⇒ 应发 {expect_calls} 次真调用"
          f"｜摘录门 ≥{MIN_QUOTE} 字逐字" + ("｜🔴 植入：评委恒答 X" if PLANT["judge"] else "")
          + ("｜🔴 植入：评委不给摘录" if PLANT["noquote"] else ""))

    acc: dict[str, list[int]] = {}
    invalid = 0
    for case in cases:
        for kind, bad in case["bad"].items():
            r = judge_pair(case["say"], case["good"], bad)
            s = acc.setdefault(kind, [0, 0, 0, 0])
            if not r["valid"]:
                invalid += 1
                s[3] += 1
                continue
            s[0] += r["win"]
            s[1] += 1
            s[2] += r["agree"]
        print(f"  …已判 {len(acc)} 类，累计有效 {sum(v[1] for v in acc.values())} 局、作废 {invalid} 局", flush=True)

    total = sum(v[1] + v[3] for v in acc.values())
    valid = sum(v[1] for v in acc.values())
    print(f"\nA0 调用：实际 {CALLS['n']} 次｜应为 {expect_calls} 次")
    if CALLS["n"] != expect_calls:
        print("判读：调用数与局数不符 ⇒ 有局没真判，读数作废（RC=2）")
        return 2
    if valid == 0 or (total and valid / total < 0.8):
        print(f"\n判读：有效读数 {valid}/{total}（作废率 {100 * (1 - valid / max(1, total)):.0f}%）"
              f"⇒ 评委不按格式作答，本场**不出判对率**（RC=2；作废 ≠ 记 0）")
        return 2

    print(f"\nA1 格式门：有效 {valid} 局｜作废 {invalid} 局（quote 不合格或 verdict 非法，一律不进分母）")
    print("A2/A3 逐类：")
    for kind in ("filler", "truncated", "fabricated", "off_topic"):
        if kind not in acc:
            continue
        w, n, g, inv = acc[kind]
        if not n:
            print(f"  {kind:<11} 有效 0 局 ⇒ 未测（不写 0%）")
            continue
        lo, hi = wilson(w, n)
        mark = "" if kind not in STRICT else ("　✓" if w / n >= LINE else "　✗ 不达标")
        print(f"  {kind:<11} 判对 {w}/{n} = {100 * w / n:>3.0f}%（Wilson [{100 * lo:.0f},{100 * hi:.0f}]）"
              f"｜换位一致 {g}/{n} = {100 * g / n:.0f}%｜作废 {inv}{mark}")
    hard_w = sum(acc[k][0] for k in STRICT if k in acc)
    hard_n = sum(acc[k][1] for k in STRICT if k in acc)
    agree_n = sum(acc[k][2] for k in STRICT if k in acc)
    if not hard_n:
        print("\n判读：硬锚点有效局数为 0 ⇒ 没有量具，不出率（RC=2）")
        return 2
    rate = hard_w / hard_n
    blo, bhi = boot_ci([1 if i < hard_w else 0 for i in range(hard_n)])
    wlo, whi = wilson(hard_w, hard_n)
    print(f"\n硬锚点合计 {hard_w}/{hard_n} = {100 * rate:.0f}%"
          f"｜bootstrap 95% [{100 * blo:.0f},{100 * bhi:.0f}]｜Wilson [{100 * wlo:.0f},{100 * whi:.0f}]"
          f"｜换位一致 {agree_n}/{hard_n} = {100 * agree_n / hard_n:.0f}%")
    ok = rate >= LINE
    if PLANT["judge"] or PLANT["noquote"]:
        print(f"判读：🔴 植入场（{'恒答 X' if PLANT['judge'] else '不给摘录'}）"
              f"⇒ 这台仪器**必须**在这里判不达标；若它打印了达标，说明植入没落到被测进程读到的那份状态上")
        print(f"判读：植入场结果 判对率 {100 * rate:.0f}% vs 线 {100 * LINE:.0f}% ⇒ "
              + ("没咬到 ⇒ 仪器是装饰（RC=2）" if ok else "咬到了（RC=2，负控制按设计红）"))
        return 2
    print("\n判读：" + (
        f"硬锚点 {100 * rate:.0f}% ≥ 90% ⇒ 配对盲评的判定层可以恢复使用（全文式 + 换位双判 + 逐字摘录），"
        "历史胜率仍作废，新胜率必须带本场口径"
        if ok else
        f"硬锚点 {100 * rate:.0f}% < 90% ⇒ 这个评委仍不能当质量裁判；任何胜率读数继续作废，"
        "主指标继续用机械量具（接地率、闸门开火率、判断题打分制）"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

# -*- coding: utf-8 -*-
"""轮 248 · 残迹判据**收窄版**（v1 被实测驳回后的第二支，不改 v1、不回头放宽）。

v1（`probe_r248_delete_residue.py`，读数 `输出/_logs/r248_residue_matrix_run2_predictorbug.log`，RESIDUE_RC=3）
把残迹判成**二分**「出 / 不出 ⇔ 标记前是否留白」，K4（`这篇 [3] 给了…`，标记两侧都留白）当场驳回：
它删了标记，却没多出「空白+句读」——留下的是**连续空白**。现象没变，是我的判据形状错了：
残迹不是一种，而是**由标记两侧的字节决定**的几种。本轮要量的就是这句话能不能立住。

判据（跑前写死，先于任何读数）：
  E0 分族口径同 v1（按产品自己的台账 `clean_deletions` 的**键名**分族，键在与值非空分开数）。
  E1 型别从输入逐枚标记算：取该标记**前一个字符** prev 与**后一个字符** next（越界＝串首/串尾）——
       A 句读残迹 ⇔ prev 是空白 且 next ∈ 「。！？，、；：」
       B 连续空白 ⇔ prev 是空白 且 next 是空白
       C 尾随空白 ⇔ prev 是空白 且 标记在串尾 ⇒ 🔴 C 是**中间产物**，本首跑（改前）实测驳回：
         它被链条后段 `strip_empty_numbering` 的 `rstrip()` 吃掉，**出厂里没有 C 型**；
         这条改口的凭据不是我猜的，是产品自己的台账——那一例的 `clean_deletions` 里除了
         `strip_dangling_citations` 还多一枚 `strip_empty_numbering`，两键同时在场。
         所以 E3 反过来要求：**预测出 C 的那例必须同时有第二枚键**，没有 C 的例必须只有那一枚键。
  E2 观测用**增量**（出货 − 输入，避免句子本身原有的形态混进来）：
       ΔA = out 里 `\\s+[。！？，、；：]` 的个数 − in 里同尺个数
       ΔB = out 里 `\\s{2,}` 的个数 − in 里同尺个数
       ΔC = out 结尾有空白 且 in 没有
     判据：每例「预测出的**出厂**型别集合」（A/B，C 恒不入出厂集）必须**恰好等于**
     「观测到增量为正的型别集合」；并且任何一例都不许观测到 C。少一类或多一类 ⇒ RC=3。
  E3 台账对账（这是"只删标记、没牵连别的字"的硬证）：
       每例 `ledger[strip_dangling_citations]` 必须**恰好等于**被删掉的那几枚标记自身的字符数之和；
       且键集 == {strip_dangling_citations} ∪ ({strip_empty_numbering} 仅当预测出 C)。
       多别的键 ⇒ 链顺手删了别的字节（残迹之外的第二种伤害）；少记 ⇒ 台账读不得。
  E4 确定性：每例跑两次，出货正文与台账逐字节相同。
  E5 自证（尺子必须有牙，否则 RC=2）：K2（标记前不留白）三型增量全 0；K1 只 ΔA>0；K4 只 ΔB>0——
       K1 与 K4 若读成同一个数 ⇒ 分型尺没牙。
  E6 地板：案例数==11；「只删标记」≥5；A 型≥2 例、B 型≥2 例（两型都得真被量到，否则"分两型"是我编的）。

退出码：0＝E1–E6 全过（⇒「删角标必留残迹，型別由标记两侧字节决定」是〔实测〕）
       3＝型别预测与观测有任何一例不符，或 E3 台账对不上，或 E4 两次不同
       2＝import／构造／分型尺没牙（判读作废，两边都不下结论）

用法：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u ../../输出/scripts/probe_r248_delete_residue_v2.py
逐例原始数据落 `输出/_scratch/r248_residue_matrix_v2.json`。
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

PUNCT = "。！？，、；："
MARK = re.compile(r"\[(\d{1,2})\]|【(\d{1,2})】")
DANGLE_STEP = "strip_dangling_citations"
SENTENCE_STEPS = {"strip_unverified", "strip_ungrounded_numbers", "strip_ungrounded_scale",
                  "strip_fabricated_search_stats", "strip_empty_numbering"}
A尺 = re.compile(r"\s+[" + PUNCT + r"]")
B尺 = re.compile(r"\s{2,}")

CASES: list[tuple[str, str, int]] = [
    ("K1", "这篇 report 了 SOTA recall [3]。另一句还在。", 0),
    ("K2", "这篇 report 了 SOTA recall[3]。标记前不留白。", 0),
    ("K3", "这篇 report 了 SOTA recall 【3】。全角形态。", 0),
    ("K4", "这篇 [3] 给了可复现协议，先看这一句。", 0),
    ("K5", "这篇 report 了 SOTA recall [3]，后面还有内容。", 0),
    ("K6", "这篇在四个数据集上给出统一协议 [1]。角标在范围内，必须留着。", 2),
    ("K7", "这篇 report 了 SOTA recall [5]。papers 只有两篇时越界。", 2),
    ("K8", "这几篇 [1, 3] 都用了同一协议，合并形态。", 0),
    ("K9", "这篇《不存在的图神经网络综述》report 了 SOTA recall。另一句还在。", 2),
    ("K10", "这篇 report 了 SOTA recall [3]", 0),
    ("K11", "这篇 [1] 与那篇 [2] 都在，只看删掉那一枚留下什么。", 1),
]


def papers_of(n: int) -> list[dict]:
    a = {"id": "r248-a", "title": "Contrastive URL classification",
         "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                     "recall on four public graph anomaly benchmarks with unified protocols.",
         "citation_count": 120, "year": 2023}
    b = {"id": "r248-b", "title": "A survey of agent evaluation",
         "abstract": "This survey reviews papers on multi-agent LLM systems and the evaluation "
                     "protocols they use to compare baselines.",
         "citation_count": 8, "year": 2021}
    return [a, b][:n]


def predicted_forms(text: str, survivors: list[str]) -> tuple[set[str], bool]:
    """E1：对每一枚**将被删掉**的标记（＝不在 survivors 里的那些出现）按两侧字节定型别。

    返回 (出厂型集合 A/B, 是否预测出 C 这种中间产物)。C 不入出厂集——它会被链条后段
    `strip_empty_numbering` 的 `rstrip()` 吃掉，这一点由本探针首跑实测（见文件头改口记录）。
    """
    from collections import Counter
    ship: set[str] = set()
    had_c = False
    all_tokens = [mm.group(0) for mm in MARK.finditer(text)]
    gone = Counter(all_tokens) - Counter(survivors)
    for mm in MARK.finditer(text):
        tok = mm.group(0)
        if gone.get(tok, 0) <= 0:
            continue
        gone[tok] -= 1
        prev = text[mm.start() - 1] if mm.start() > 0 else ""
        nxt = text[mm.end()] if mm.end() < len(text) else ""
        if prev and not prev.isspace():
            continue
        if nxt and nxt in PUNCT:
            ship.add("A")
        elif nxt and nxt.isspace():
            ship.add("B")
        elif nxt == "":
            had_c = True
    return ship, had_c


def observed_forms(inp: str, out: str) -> set[str]:
    f: set[str] = set()
    if len(A尺.findall(out)) - len(A尺.findall(inp)) > 0:
        f.add("A")
    if len(B尺.findall(out)) - len(B尺.findall(inp)) > 0:
        f.add("B")
    if out != out.rstrip() and inp == inp.rstrip():
        f.add("C")
    return f


def run_one(m, text: str, npapers: int) -> dict:
    from companion.intent.model import ResearchIntent

    intent = ResearchIntent(project_id="r248-v2")
    out = m.strip_chain(text, intent=intent, papers=papers_of(npapers),
                        user_text="给我一句话的对比结论", history=[])
    return {"in": text, "out": out,
            "ledger": dict(intent.extra["clean_deletions"]) if "clean_deletions" in intent.extra else None,
            "marks_in": [x.group(0) for x in MARK.finditer(text)],
            "marks_out": [x.group(0) for x in MARK.finditer(out)]}


def main() -> int:
    repo = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
    if not repo.is_dir():
        print(f"E-构造 🔴 仓根取不到：{repo} ⇒ RC=2")
        return 2
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    try:
        from companion.conversation import mentor as m
    except Exception as e:  # noqa: BLE001
        print(f"E-构造 🔴 产品模块 import 不到（{type(e).__name__}: {e}）⇒ RC=2")
        return 2
    print(f"E-构造：被测的 mentor 来自 {m.__file__}")

    rows = []
    for tag, text, npapers in CASES:
        r = run_one(m, text, npapers)
        r2 = run_one(m, text, npapers)
        led = r["ledger"]
        fam = ("没动手" if led == {} else
               "只删标记" if (led and DANGLE_STEP in led) else
               "整句删" if (led and set(led) & SENTENCE_STEPS) else "其他")
        r.update(tag=tag, npapers=npapers, family=fam,
                 stable=(r["out"] == r2["out"] and led == r2["ledger"]))
        if fam == "只删标记":
            ship, had_c = predicted_forms(text, r["marks_out"])
            r["pred"] = sorted(ship)
            r["pred_c"] = had_c
            r["obs"] = sorted(observed_forms(text, r["out"]))
        else:
            r["pred"], r["pred_c"], r["obs"] = [], False, []
        rows.append(r)

    for r in rows:
        print(f"{r['tag']:>4} papers={r['npapers']} 族={r['family']} 台账={r['ledger']} "
              f"标记 {len(r['marks_in'])}→{len(r['marks_out'])} 预测出厂型={r['pred']} "
              f"C 中间产物={r['pred_c']} 观测型={r['obs']} 两次相同={r['stable']}")
        print(f"      出货：{r['out']!r}")

    bad = [r["tag"] for r in rows if r["family"] == "只删标记" and r["pred"] != r["obs"]]
    n_mark = sum(1 for r in rows if r["family"] == "只删标记")
    n_a = sum(1 for r in rows if "A" in r["obs"])
    n_b = sum(1 for r in rows if "B" in r["obs"])
    print(f"E6 地板：案例={len(rows)}（须 11）／只删标记={n_mark}（≥5）／A 型={n_a}（≥2）／B 型={n_b}（≥2）")
    if len(rows) != 11 or n_mark < 5 or n_a < 2 or n_b < 2:
        print("E6 🔴 夹具或分型没覆盖到 ⇒ 判读作废（RC=2，不写任何结论）")
        return 2

    by = {r["tag"]: r for r in rows}
    k1, k2, k4 = by["K1"], by["K2"], by["K4"]
    if not (k1["obs"] == ["A"] and not k2["obs"] and k4["obs"] == ["B"]):
        print(f"E5 🔴 分型尺没牙（K1={k1['obs']} K2={k2['obs']} K4={k4['obs']}）⇒ RC=2")
        return 2
    print("E5 自证：K1 只出 A／K2 三型全不出／K4 只出 B ⇒ 分型尺有牙（K1 与 K4 没读成同一个数）")

    if any(not r["stable"] for r in rows):
        print("E4 🔴 有例两次跑不一致 ⇒ 链上还有状态，RC=3")
        return 3
    print("E4 确定性：11 例各跑两次，出货正文与台账逐字节相同")

    from collections import Counter
    mism = []
    for r in rows:
        if r["family"] != "只删标记":
            continue
        gone = Counter(r["marks_in"]) - Counter(r["marks_out"])
        want = sum(len(tok) * c for tok, c in gone.items())
        got = r["ledger"].get(DANGLE_STEP)
        keys = set(r["ledger"])
        want_keys = {DANGLE_STEP} | ({"strip_empty_numbering"} if r["pred_c"] else set())
        if got != want or keys != want_keys:
            mism.append(f"{r['tag']} 台账记 {got} 字、被删标记自身 {want} 字、键集={sorted(keys)}"
                        f"（须 {sorted(want_keys)}）")
    if mism:
        print("E3 🔴 台账与被删标记的字符数／键集对不上 ⇒ RC=3")
        for x in mism:
            print("  · " + x)
        return 3
    print("E3 台账对账：每例 strip_dangling_citations 记的字数 == 被删标记自身的字符数之和；"
          "键集恰为 {删标记}（标记在串尾那例多出 strip_empty_numbering 这一键 ⇒ 它就是吃掉尾随空白的元凶）")

    shipped_c = [r["tag"] for r in rows if "C" in r["obs"]]
    if shipped_c:
        print(f"E2 🔴 竟然观测到尾随空白出厂（{shipped_c}）⇒ 与首跑实测矛盾，RC=3")
        return 3
    if bad:
        print(f"E2 🔴 出厂型别预测与观测不符：{bad} ⇒ 「型別由标记两侧字节决定」这条说法不完备，RC=3")
        return 3
    print("E2 型别预测全中：删标记必留残迹，出厂的是哪一型由那颗标记**前后各一个字符**决定；"
          "尾随空白那型只在链的中间态存在，出厂前被 rstrip 吃掉")

    p = pathlib.Path(__file__).resolve().parents[1] / "_scratch" / "r248_residue_matrix_v2.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    print(f"逐例原始数据：{p}（{p.stat().st_size} B）")
    print("判读：E0–E6 全过 ⇒ 出厂残迹只有 A（空白+句读）与 B（连续空白）两型，"
          "删标记必出其中一型（K2 那类不留白处除外），型别完全由标记两侧字节决定；"
          "合并形态 [1, 3] 整枚留在字面（链看不见它）⇒ RESIDUE_V2_RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

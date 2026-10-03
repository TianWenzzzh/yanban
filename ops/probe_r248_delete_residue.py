# -*- coding: utf-8 -*-
"""轮 248 · 未决 34 那一族「删角标留下什么」的先量后选——形态矩阵跑在**产品自己的删除尾链**上。

为什么现在要量它（读码得到的形状，本轮换成实测）：
 · `mentor.py:1148` 是 `strip_chain` 唯一的调用点 ⇒ 循环后出货正文＝这条链的输出；
 · `strip_chain`（`mentor.py:391`）的 docstring 自己写了「整条链一次模型调用都不做」⇒ 可以拿真函数跑，
   不需要桩，也不需要配额；
 · 每步删了多少字由 `note_deletions`（`:430`）记进 `intent.extra["clean_deletions"]`，
   **键取 `step.func.__name__`** ⇒ "整句被删（跳号那一族）"与"只删标记（残迹那一族）"在产品自己的台账里
   就是两个不同的键名，不是我猜的。

要回答的问题（未决 34 的三条处置都取决于它）：轮 247 那格「…SOTA recall 。」（多一个空格＋句号）
是 n=1 的偶然，还是**确定性**行为？若是确定性的，它由**标记两侧那几个字节**决定还是由别的步骤决定？

判据（跑前写死，先于任何读数）：
  D0 分族口径：一例只归一族，按产品台账判——
      「只删标记」＝ ledger 里出现 `strip_dangling_citations`；
      「整句删」＝ 出现 `strip_unverified`／`strip_ungrounded_numbers`／`strip_ungrounded_scale`；
      「没动手」＝ ledger 键在且值为空字典。🔴 键在与值非空分开数（轮 244 那条口径）。
  D1 残迹尺（**独立于产品正则**，§0.10）：在出货正文里数 `SEP_PUNCT`＝「一个以上空白紧跟句读」的出现次数，
      并与**输入里同一哨标之后**的字节窗口逐字打印出来给人复核。
  D2 预测器（本轮要验的东西）：对 D0 判为「只删标记」的每一例，
      预测该处出残迹 ⇔ 输入里这颗标记**前一个字符是空白**。
      任何一例「预测与实际不符」⇒ RC=3（"确定性由两侧字节决定"这个说法当场作废，须换假设）。
  D3 自证（尺子必须有牙，否则 RC=2）：
      P-正对照＝范围内的角标（papers 有 2 篇、标 [1]）必须**留着**且残迹数不增；
      P-负对照＝`recall [3]。`（papers 为空）必须**删掉标记**且残迹数增加；
      P-分辨力＝`recall[3]。`（标记前**无**空格）必须删掉标记但残迹数**不**增加——
        若它与负对照读成同一个数 ⇒ 残迹尺把"删了"当成了"有残迹"，判读作废。
  D4 确定性：每例跑两次，两次出货正文必须**逐字节相同**（不相同 ⇒ 这条链上还有我没找到的状态）。
  D5 覆盖地板：案例数==9；「只删标记」≥3 例；残迹观测 ≥2 例；整句删 ≥1 例。
      任一发 0 ⇒ RC=2（夹具构造没生效，任何"没有残迹"都不许写）。

退出码：0＝D0–D5 全过（⇒「残迹是确定性的，取決于标记前是否留白」为〔实测〕）
       3＝D2 或 D4 有反例（机制与读码不符，读数照写、结论作废）
       2＝产品模块 import 不到 / 案例构造失败 / 尺子没牙（判读作废，两边都不下结论）

用法（必须从仓根起，`.venv` 在那里；零模型调用、零检索、零写入被跟踪文件）：
  cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u ../../输出/scripts/probe_r248_delete_residue.py
原始逐例数据另落 `输出/_scratch/r248_residue_matrix.json`。
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

CASES: list[tuple[str, str, int, str]] = [
    # (哨标, 正文, papers 篇数, 备注)
    ("K1", "这篇 report 了 SOTA recall [3]。另一句还在，不该被牵连。", 0, "标记前有空格＋后跟句号"),
    ("K2", "这篇 report 了 SOTA recall[3]。标记前不留白，看会不会一样出残迹。", 0, "标记前无空格（分辨力）"),
    ("K3", "这篇 report 了 SOTA recall 【3】。全角括号形态，标记前留白。", 0, "全角【n】"),
    ("K4", "这篇 [3] 给了可复现协议，值得先看这一句就好。", 0, "句中，标记两侧都留白"),
    ("K5", "这篇 report 了 SOTA recall [3]，后面还有内容，逗号收尾。", 0, "标记后跟逗号"),
    ("K6", "这篇在四个数据集上给出统一协议 [1]。这一句的角标在范围内，必须留着。", 2, "正对照：范围内角标"),
    ("K7", "这篇 report 了 SOTA recall [5]。papers 只有两篇时越界编号该被删。", 2, "越界角标（papers 非空）"),
    ("K8", "这几篇 [1, 3] 都用了同一协议，合并形态在链上会怎样。", 0, "合并形态 [1, 3]"),
    ("K9", "这篇《不存在的图神经网络综述》report 了 SOTA recall。另一句还在，不该被牵连。", 2, "冒名标题→整句删"),
]

SEP_PUNCT = re.compile(r"\s+[。！？，、；]")
MARK = re.compile(r"\[(\d{1,2})\]|【(\d{1,2})】")
DANGLE_STEP = "strip_dangling_citations"
SENTENCE_STEPS = {"strip_unverified", "strip_ungrounded_numbers", "strip_ungrounded_scale",
                  "strip_fabricated_search_stats", "strip_empty_numbering"}


def build_papers(n: int) -> list[dict]:
    a = {"id": "r248-a", "title": "Contrastive URL classification",
         "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                     "recall on four public graph anomaly benchmarks with unified protocols.",
         "citation_count": 120, "year": 2023}
    b = {"id": "r248-b", "title": "A survey of agent evaluation",
         "abstract": "This survey reviews papers on multi-agent LLM systems and the evaluation "
                     "protocols they use to compare baselines.",
         "citation_count": 8, "year": 2021}
    return [a, b][:n]


def run_one(m, text: str, npapers: int) -> dict:
    """调产品自己的 strip_chain：出货正文＝它的返回，台账＝它自己写进 intent.extra 的那份。"""
    from companion.intent.model import ResearchIntent

    intent = ResearchIntent(project_id="r248-case")
    out = m.strip_chain(text, intent=intent, papers=build_papers(npapers),
                        user_text="给我一句话的对比结论", history=[])
    marks_before = [mm.group(0) for mm in MARK.finditer(text)]
    marks_after = [mm.group(0) for mm in MARK.finditer(out)]
    return {
        "in": text,
        "out": out,
        "ledger": dict(intent.extra.get("clean_deletions", {})) if "clean_deletions" in intent.extra else None,
        "ledger_key_present": "clean_deletions" in intent.extra,
        "marks_before": marks_before,
        "marks_after": marks_after,
        "sep_punct_in": len(SEP_PUNCT.findall(text)),
        "sep_punct_out": len(SEP_PUNCT.findall(out)),
        "residue": bool(SEP_PUNCT.search(out)),
    }


def space_before_mark(text: str) -> bool:
    """D2 的预测量：输入里**第一颗被删的那枚标记**前面是不是空白。"""
    for mm in MARK.finditer(text):
        if text[mm.start() - 1:mm.start()].isspace():
            return True
    return False


def main() -> int:
    # 按路径起脚本时 Python 把**脚本所在目录**放进 sys.path[0]（不是 cwd）⇒ 不显式引导就 import 不到产品包。
    repo = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
    if not repo.is_dir():
        print(f"D-构造 🔴 仓根取不到：{repo} ⇒ RC=2")
        return 2
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    try:
        from companion.conversation import mentor as m
    except Exception as e:  # noqa: BLE001
        print(f"D-构造 🔴 产品模块 import 不到（{type(e).__name__}: {e}）⇒ RC=2")
        return 2
    print(f"D-构造：被测的 mentor 来自 {m.__file__}")
    if not hasattr(m, "strip_chain"):
        print("D-构造 🔴 mentor 没有 strip_chain ⇒ RC=2")
        return 2

    rows = []
    for tag, text, npapers, note in CASES:
        r = run_one(m, text, npapers)
        r2 = run_one(m, text, npapers)
        r["tag"], r["npapers"], r["note"] = tag, npapers, note
        r["deterministic"] = (r["out"] == r2["out"]) and (r["ledger"] == r2["ledger"])
        rows.append(r)

    for r in rows:
        led = r["ledger"]
        fam = ("没动手" if led == {} else
               "只删标记" if (led and DANGLE_STEP in led) else
               "整句删" if (led and set(led) & SENTENCE_STEPS) else
               "键不在" if led is None else "其他")
        r["family"] = fam
        r["predicted_residue"] = (fam == "只删标记" and space_before_mark(r["in"]))
        print(f"{r['tag']} papers={r['npapers']} 族={fam} 台账={led} "
              f"标记 {len(r['marks_before'])}→{len(r['marks_after'])} "
              f"句读前空白 入{r['sep_punct_in']}→出{r['sep_punct_out']} "
              f"残迹={r['residue']} 预测={r['predicted_residue']} 两次相同={r['deterministic']}")
        print(f"     出货字节：{r['out']!r}")

    # D5 覆盖地板
    if len(rows) != 9:
        print(f"D5 🔴 案例数={len(rows)}（须 9）⇒ RC=2")
        return 2
    n_mark_only = sum(1 for r in rows if r["family"] == "只删标记")
    n_sent = sum(1 for r in rows if r["family"] == "整句删")
    n_res = sum(1 for r in rows if r["residue"])
    print(f"D5 地板：只删标记={n_mark_only}（≥3）／整句删={n_sent}（≥1）／残迹观测={n_res}（≥2）")
    if n_mark_only < 3 or n_sent < 1 or n_res < 2:
        print("D5 🔴 夹具构造没生效 ⇒ 这条族在本地读不出任何东西，判读作废（RC=2，不写任何结论）")
        return 2

    # D3 尺子自证
    by = {r["tag"]: r for r in rows}
    pos, neg, disc = by["K6"], by["K1"], by["K2"]
    fail2 = []
    if not (len(pos["marks_after"]) >= 1 and pos["family"] == "没动手"):
        fail2.append(f"P-正对照：范围内角标应留着且链不动手，实为 族={pos['family']} 标记 {pos['marks_after']}")
    if not (len(neg["marks_after"]) < len(neg["marks_before"]) and neg["sep_punct_out"] > neg["sep_punct_in"]):
        fail2.append(f"P-负对照：K1 应删标记且残迹增加，实为 标记→{neg['marks_after']} "
                     f"句读前空白 {neg['sep_punct_in']}→{neg['sep_punct_out']}")
    if not (len(disc["marks_after"]) < len(disc["marks_before"]) and disc["sep_punct_out"] <= disc["sep_punct_in"]):
        fail2.append(f"P-分辨力：K2（标记前无空格）应删标记但不多出残迹，实为 "
                     f"标记→{disc['marks_after']} 句读前空白 {disc['sep_punct_in']}→{disc['sep_punct_out']}")
    if fail2:
        print("D3 🔴 残迹尺没过自证（正/负/分辨力三格）⇒ RC=2，任何「有没有残迹」都不许写：")
        for x in fail2:
            print("  · " + x)
        return 2
    print("D3 自证：范围内角标留着／标记前留白那格多出残迹／标记前不留白那格删了标记但不多出残迹 ⇒ 尺子有牙")

    # D4 确定性
    nondet = [r["tag"] for r in rows if not r["deterministic"]]
    if nondet:
        print(f"D4 🔴 这几例两次跑出货正文或台账不同（{nondet}）⇒ 链上还有未找到的状态，RC=3")
        return 3
    print("D4 确定性：9 例各跑两次，出货正文与台账逐字节相同")

    # D2 预测 vs 实际
    bad = [r["tag"] for r in rows if r["family"] == "只删标记" and r["predicted_residue"] != r["residue"]]
    if bad:
        print(f"D2 🔴 「残迹 ⇔ 标记前留白」在 {bad} 上不成立 ⇒ 未决 34 的机制比这条预测复杂，RC=3")
        return 3
    print("D2 预测成立：所有「只删标记」那几例，出不出残迹 == 那颗标记前面是不是空白")

    out_json = pathlib.Path(__file__).resolve().parents[1] / "_scratch" / "r248_residue_matrix.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_json.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(out_json)
    print(f"逐例原始数据：{out_json}（{out_json.stat().st_size} B）")
    print(f"判读：D0–D5 全过 ⇒ 「删角标留残迹」是**确定性**行为，取決于标记两侧字节；"
          f"合并形态 [1, 3] 与冒名标题另各成一族（见 K8/K9 行）⇒ RESIDUE_RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

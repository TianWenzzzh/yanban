# -*- coding: utf-8 -*-
"""轮 249 起跑门：夹具要送进屏面的那句话，产品自己会不会把它路由到**检索轮**。

为什么要有它（首跑实测得来，`输出/_logs/r249_residue_visible.log` VIS_RC=2）：
  我原先那句「给我三格对照，用来量删掉越界角标之后屏上留下什么，不要反问。」被
  `dialogue_manager.py:190` 判成反问轮 ⇒ 检索一步没走（`papers=0`、库内 `kind=clarify`，
  见 `r249_fixture_check.log` FIXTURE_RC=2）⇒ 三颗标记全当越界删掉，"范围内 [1] 必须留着并可点"
  这一腿根本没有机会成立。**"不要反问"这四个字产品不认**——路由用的是
  `interview_agent.WANTS_RESULTS` 那串写死的选择疑问式短语。
所以这句话必须由**产品自己的函数**判，不是我读一遍正则觉得它像。零模型调用、不碰浏览器、不碰线上。

判据（跑之前写死，跑完不改口）
  G1 解析：从 `ui_verify_r249_residue_visible.mjs` 里取出 `const TEXT = "…";` 那一行，且**恰好命中 1 次**
     （命中 0 次＝ needle 漂了；≥2 次＝同名常量被抄了两遍，两份会互相打脸）。
  G2 正判：`interview_agent.wants_results(TEXT) is True` ⇒ 这一轮会走检索，`papers` 才有机会非空。
  G3 反判：`mentor.shape_requested(TEXT) is False` ⇒ 别让形状尺接管这一轮（本轮量的是清洗残迹的可见性，
     不是形状；两个轴混进一个数就分不清了）。
  G4 分辨力（负对照就用首跑那句**真失败的原句**，不是我编的哑句）：那句必须 `wants_results is False`。
     两句读成同一个值 ⇒ 这把尺没分辨力 ⇒ TEXTGATE_RC=2，屏面跑了也不许引用。
  G5 出厂形态自证（**现调产品自己的** `mentor.strip_chain`，两型输入各跑一次，再用与屏面同一把尺数形态）：
     G5b papers=[A,B]（检索轮）⇒ A 型 ≥1 且 B 型 ≥1、仍有角标活着、无 [3]/[4]；
     G5c papers=[]（首跑那型）⇒ A 型恰好 2 处、B 型恰好 1 处、一个角标都不剩。
     这两格就是屏面 V1 的**离线预测**——预测不出来，屏面那一步跑了也不许引用。
退出码：0＝G1–G5 全过（准起浏览器）／2＝任一条不过（读数作废，屏面那一步不该跑）
用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r249_text_gate.py
"""
from __future__ import annotations

import ast
import pathlib
import re
import sys

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))
ROOT = pathlib.Path(r"E:\AIC智能体迁移包")

MJS = ROOT / "输出" / "scripts" / "ui_verify_r249_residue_visible.mjs"
SERVER = ROOT / "输出" / "scripts" / "ui_residue_visible_server_r249.py"

# 首跑真失败的那句（负对照＝地面原事故，不是编的）
OLD_TEXT = "给我三格对照，用来量删掉越界角标之后屏上留下什么，不要反问。"

fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'✓' if ok else '🔴'} {name}{('｜' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


src = MJS.read_text(encoding="utf-8")
hits = re.findall(r'^const TEXT = "([^"]*)";$', src, re.M)
check("G1 从仪器文件里取出 TEXT 且恰好 1 处", len(hits) == 1, f"命中 {len(hits)} 处")
if len(hits) != 1:
    print("判读：G1 不过 ⇒ TEXTGATE_RC=2（needle 漂了，后面全是空判）")
    sys.exit(2)
TEXT = ast.literal_eval(f'"{hits[0]}"')
print(f"  现役 TEXT：{TEXT}")

from companion.conversation import interview_agent, mentor  # noqa: E402

w = interview_agent.wants_results(TEXT)
s = mentor.shape_requested(TEXT)
check("G2 产品函数判这句话＝要结果（会走检索轮）", w is True, f"wants_results={w}")
check("G3 产品函数判这句话＝不点形状（形状尺不接管本轮）", s is False, f"shape_requested={s}")
old_w = interview_agent.wants_results(OLD_TEXT)
check("G4 分辨力：首跑那句原事故必须仍判 False", old_w is False, f"wants_results(原句)={old_w}")

srv = SERVER.read_text(encoding="utf-8")
reply_src = re.search(r'REPLY = \(\n(.*?)\)\n', srv, re.S)
check("G5a 从夹具服务文件里取出 REPLY 且只有一处定义", bool(reply_src),
      f"命中={0 if not reply_src else 1} 处")
if reply_src:
    # REPLY 是 f-string 拼接；把字符串字面量取出来拼成整段（零执行、零模型调用）
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', reply_src.group(1))
    REPLY = "".join(parts).replace("{SENTINEL}", "SENT")
    # 🔴 出厂形态不由我猜：现调**产品自己的** `mentor.strip_chain`（整条链零模型调用，
    #    它的 docstring 就是这么写的），两型输入各跑一次，再用与屏面同一把尺（dbl/spa）数形态。
    from companion.intent.model import ResearchIntent

    A = {"id": "vis-a", "title": "A survey of agent evaluation",
         "abstract": "This survey reviews papers on multi-agent LLM systems.", "citation_count": 8, "year": 2021}
    B = {"id": "vis-b", "title": "Spectral outlier scoring",
         "abstract": "We propose spectral outlier scoring.", "citation_count": 45, "year": 2024}

    def forms(ship: str) -> tuple[int, int, list[str]]:
        return (len(re.findall(r"[ \t]{2,}", ship)),              # B 型：连续空白
                len(re.findall(r"[^ \t][ \t]+。", ship)),          # A 型：词 + 空格 + 句号
                re.findall(r"\[\d{1,2}\]", ship))

    live = mentor.strip_chain(REPLY, intent=ResearchIntent(project_id="r249gate"),
                              papers=[A, B], user_text=TEXT, history=[])
    b1, a1, m1 = forms(live)
    check("G5b 有依据（papers=2）出厂形态＝A 型 ≥1 且 B 型 ≥1 且有角标活着、无 [3]/[4]",
          a1 >= 1 and b1 >= 1 and len(m1) >= 1 and "[3]" not in m1 and "[4]" not in m1,
          f"A={a1} B={b1} 活着角标={m1}")
    dead = mentor.strip_chain(REPLY, intent=ResearchIntent(project_id="r249gate0"),
                              papers=[], user_text=TEXT, history=[])
    b0, a0, m0 = forms(dead)
    check("G5c 零依据（papers=0，首跑那型）出厂形态＝A 型 2 处、B 型 1 处、一个角标都不剩",
          a0 == 2 and b0 == 1 and m0 == [], f"A={a0} B={b0} 活着角标={m0}")

if fails:
    print(f"判读：{len(fails)} 条不过 ⇒ TEXTGATE_RC=2（屏面那一步不该跑；读数作废）：{'；'.join(fails)}")
    sys.exit(2)
print("判读：G1–G5 全过 ⇒ TEXTGATE_RC=0（这句话会被产品路由到检索轮，准起浏览器）")
sys.exit(0)

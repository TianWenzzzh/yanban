# -*- coding: utf-8 -*-
"""轮 250 呈现/可追溯：面板那句「研伴这轮参考了 N 条记录」里的每一条，**真的进了喂给模型的 prompt 吗**。

为什么量它（现读代码拿到的线索，不是猜的）：
  · 面板分子＝`dialogue_manager._used_memory(turn)`（`:378`），取 `turn["memory_items"]` 前 5 条，
    每条 text 截到 160 字；
  · 同一个 `memory_items` 在 `_mentor_kwargs`（`:342`）里拼成 `memory_ctx`（每条也截 160 字）；
  · 正文阶段 `build_prompt`（`mentor.py:308`）**整段**塞进 prompt；规划阶段 `plan_prompt`（`:504`）
    却写的是 `memory_ctx[:400]` ⇒ 5 条 × 160 字（最多 800+ 字）**在两个阶段的覆盖面不一样**，
    而界面上只有**一个** N。
  所以这不是恒等式，有两个可问的格子：①面板列的每条是否真在正文 prompt 里（能判红）；
  ②规划 prompt 带得动几条（申报，不判——它不是面板那句的主语）。

预登记判据（跑之前写死，跑完不改口）
  Z0 连得上：import 到产品模块并打印 `mentor.__file__` / `dialogue_manager.__file__`；
     🔴 库路径必须先改指临时目录（`_mentor_kwargs` 会调 `commitments.apply_student_report` **写库**），
     自证 `db.DB_PATH` 不在被跟踪的 `code/yanban/data/` 下，否则 RC=2。
  Z1 夹具接上：`turn["memory_items"]` 预置 5 条各 160 字 ⇒ `_mentor_kwargs` 出来的
     `memory_ctx` 以 "- [" 开头的行数 == 5 ∧ 非空。
  Z2 面板面：`_used_memory(turn)` 长度 == 5 ∧ 每条 text 非空 ∧ 每条都带 source/tag。
  Z3 主判据（单向）：面板列出的**每一条 text** 都出现在 `build_prompt(**kw)` 里。
     缺任一条 ⇒ USED_RC=3（产品红：面板说参考过，喂给模型的东西里没有）。
  Z4 尺子有牙（植入，不碰产品代码）：把第 3 条的 text 换成 prompt 里必然不存在的哨兵串，
     Z3 **必须**抓到那一条；抓不到 ⇒ USED_RC=2（这条判据恒真，本轮任何"都带上了"都不许写）。
     🔴 **轮 281 实测：这一枚结构上就没牙**——植入改的是 `memory_items[i]["summary"]`，而面板
     （`dialogue_manager.py:383-384`，`[:160]`）与喂进 prompt 的 `memory_ctx`（同文件 :343-344，也是 `[:160]`）
     **同源于同一份列表** ⇒ 改一处必然同时改两侧，"prompt 里必然不存在"这个前提不成立，Z3 永远抓不到 ⇒ USED_RC=2。
     本轮不修这台（修＝再抄一遍 v2 已做对的形状），而是登记为**已被 `probe_r250_used_memory_reach_v2.py` 取代**：
     v2 的 Z4a 改走单侧植入（把某一行 ctx 从喂给 prompt 的那份里抽掉），且它本轮仍实跑判绿
     （见 `输出/scripts/probe_r274_instrument_tiers.py` 的 T14 与轮 281 的 `r281_s2_tiers*.log`）。
     ⇒ 本台的 Z1–Z3/Z5 读数仍有效，Z4 只读成"已知失效"，别拿它的红当新缺陷。
  Z5 申报（不判）：`plan_prompt(**kw)` 里能找到的条数 K（预期 K < 5，因为 `[:400]`）。
  Z6 读数落 输出/_scratch/r250_used_memory_reach.json。
零模型调用、零真检索、零配额；退出码 0＝Z1–Z4 全过／3＝Z3 缺条／2＝夹具或尺子不过。
用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r250_used_memory_reach.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r250reach-"))

import companion.db as db_module                       # noqa: E402
db_module.DB_PATH = TMP / "reach.db"                  # 🔴 不碰被跟踪的 data/yanban.db
db_module._CONN = None

from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor                   # noqa: E402
from companion.intent.model import ResearchIntent           # noqa: E402

fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'✓' if ok else '🔴'} {name}{('｜' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def note(s: str) -> None:
    print(s)


# ---------- Z0 ----------
tracked = (REPO / "data").resolve()
check("Z0a 库路径已指到临时目录（不碰被跟踪的 db）",
      str((TMP / "reach.db").resolve()).lower().find(str(tracked).lower()) == -1,
      f"DB_PATH={db_module.DB_PATH}")
check("Z0b 产品函数取得到（import 的是仓内那一份）",
      hasattr(mentor, "build_prompt") and hasattr(dm, "_used_memory") and hasattr(dm, "_mentor_kwargs"),
      f"mentor={getattr(mentor, '__file__', '?')}")

USER = "我这阵子在弄图神经网络做异常检测，先按老规矩给我几篇。"
ROW = "R250ROW"   # 每条 text 里都带一个可定位的编号 + 160 字填充


def mk_items(n: int = 5) -> list[dict]:
    return [{"id": 900 + i, "kind": "event", "role": None,
             "summary": f"{ROW}{i} " + ("记" * 150)} for i in range(n)]


intent = ResearchIntent(project_id="r250reach")
intent.extra = {"memory_blocklist": []}
turn = {"project_id": "r250reach", "intent": intent, "papers": [],
        "history": [], "gaps": [], "plan": None, "memory_items": mk_items()}

kw = dm._mentor_kwargs(turn, USER)
mem_ctx = kw.get("memory_ctx") or ""
rows_in_ctx = [l for l in mem_ctx.split("\n") if l.startswith("- [")]
check("Z1 夹具接上：memory_ctx 有 5 行且非空", len(rows_in_ctx) == 5 and bool(mem_ctx),
      f"行数={len(rows_in_ctx)} 长度={len(mem_ctx)}")

panel = dm._used_memory(turn)
check("Z2 面板面：_used_memory 列 5 条、每条 text 非空且带 source/tag",
      len(panel) == 5 and all(p.get("text") and p.get("source") and p.get("tag") for p in panel),
      f"N={len(panel)} tags={[p.get('tag') for p in panel]}")

if fails:
    note("  诊断：memory_ctx 前 200 字 = " + json.dumps(mem_ctx[:200], ensure_ascii=False))
    print(f"判读：{len(fails)} 条前置不过 ⇒ USED_RC=2（仪器没连上，不写任何产品结论）")
    sys.exit(2)

prompt = mentor.build_prompt(**{k: v for k, v in kw.items() if k in
                                ("user_text", "intent", "history", "memory_ctx", "papers",
                                 "gaps", "plan", "followup_ctx", "profile_ctx")})
missing = [p["text"][:24] for p in panel if p["text"] not in prompt]
check("Z3 主判据：面板列出的每一条 text 都在正文 prompt 里（'参考了'⇔'确实喂进去了'）",
      not missing, f"prompt 长 {len(prompt)}，缺 {len(missing)} 条 {missing[:2]}")

# ---------- Z4 植入：把第 3 条换成 prompt 里必然没有的串，Z3 必须抓到它 ----------
plant_ok, plant_detail = False, ""
try:
    turn2 = dict(turn)
    it2 = mk_items()
    it2[2]["summary"] = "R250PLANTEDNEVERINTOPROMPT " + ("填" * 150)
    turn2["memory_items"] = it2
    kw2 = dm._mentor_kwargs(turn2, USER)
    prompt2 = mentor.build_prompt(**{k: v for k, v in kw2.items() if k in
                                     ("user_text", "intent", "history", "memory_ctx", "papers",
                                      "gaps", "plan", "followup_ctx", "profile_ctx")})
    panel2 = dm._used_memory(turn2)
    miss2 = [p["text"][:24] for p in panel2 if p["text"] not in prompt2]
    planted = panel2[2]["text"][:24]
    plant_ok = planted in miss2
    plant_detail = f"植入抓到 {len(miss2)} 条，植入那条在抓到之列={plant_ok}"
except Exception as e:  # noqa: BLE001
    plant_detail = f"植入跑崩：{type(e).__name__}: {e}"
check("Z4 尺子有牙：植入一条 prompt 里必然不存在的记录，Z3 必须抓到它", plant_ok, plant_detail)

# ---------- Z5 申报：规划阶段带得动几条 ----------
plan_prompt_text = ""
try:
    plan_prompt_text = mentor.plan_prompt(**{k: v for k, v in kw.items() if k in
                                             ("user_text", "intent", "history", "memory_ctx",
                                              "papers", "followup_ctx", "profile_ctx")})
except Exception as e:  # noqa: BLE001
    note(f"  plan_prompt 调用失败（只申报，不判）：{type(e).__name__}: {e}")
k_in_plan = sum(1 for p in panel if p["text"] in plan_prompt_text)
note(f"  申报（不判）：面板 N=5 条里，正文 prompt 带 {5 - len(missing)} 条、"
     f"规划 prompt 带 {k_in_plan} 条（`plan_prompt` 写的是 memory_ctx[:400]）")

path = REPO.parent.parent / "输出" / "_scratch" / "r250_used_memory_reach.json"
path.write_text(json.dumps({"mem_ctx_rows": len(rows_in_ctx), "panel": panel,
                            "prompt_len": len(prompt), "missing": missing,
                            "plan_rows_present": k_in_plan,
                            "plant_ok": plant_ok}, ensure_ascii=False, indent=2), "utf-8")
note(f"Z6 读数已落 {path}")

hard = [f for f in fails if not f.startswith("Z3")]
if hard:
    print(f"判读：{len(hard)} 条不过 ⇒ USED_RC=2（尺子或夹具坏了）：{'；'.join(hard)}")
    sys.exit(2)
if missing:
    print(f"判读：Z3 缺 {len(missing)} 条 ⇒ USED_RC=3（面板说参考过、正文 prompt 里没有，产品红，读数照写）")
    sys.exit(3)
print("判读：Z1–Z4 全过 ⇒ USED_RC=0（面板列的每条都真在正文 prompt 里；规划阶段覆盖面差异只申报）")
sys.exit(0)

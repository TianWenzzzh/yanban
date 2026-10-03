# -*- coding: utf-8 -*-
"""轮 250 可追溯/呈现 v2：面板「研伴这轮参考了 N 条记录」列出的每一条，**真的进了喂给模型的 prompt 吗**。

为什么量它（现读代码拿到的线索，不是猜的）：
  · 面板分子＝`dialogue_manager._used_memory(turn)`（`:378`），每条 `(summary or content).strip()[:160]`；
  · 同一个 `memory_items` 在 `_mentor_kwargs`（`:343-345`）拼成 `memory_ctx`，每条
    `(summary or content)[:160]` —— **少了那个 `.strip()`**；
  · 正文阶段 `build_prompt`（`mentor.py:308`）整段塞进 prompt，规划阶段 `plan_prompt`（`:504`）只带
    `memory_ctx[:400]` ⇒ 5 条最多 850 字，两阶段覆盖面不同，界面上却只有一个 N。

首跑（`probe_r250_used_memory_reach.py`，USED_RC=2，日志 `输出/_logs/r250_used_memory_reach.log`）
🔴 抓到的是**我这把尺没牙**：植入串走的是同一份 `memory_items`，面板与 ctx 同源，改列表必然同时改两边
⇒「植一条 prompt 里必然不存在的记录」根本不成立，Z4 恒不红。修正＝植入改走**输入形态**（前导空白 + 超长），
让两处分岔由产品自己的两次截断造出来。

预登记判据（跑之前写死，跑完不改口）
  Z0 连得上：import 到产品模块并打印文件路径；`db.DB_PATH` 已指临时目录（`_mentor_kwargs` 会
     调 `commitments.apply_student_report` **写库**），自证不在被跟踪的 `code/yanban/data/` 下。
  Z1 夹具接上：预置 5 条 ⇒ `memory_ctx` 以 "- [" 开头的行数 == 5。
  Z2 面板面：`_used_memory` 长度 == 5 ∧ 每条 text 非空 ∧ 带 source/tag。
     （🔴 非空这一格是 Z3 的前置：`"" in prompt` 恒真，text 全空时 Z3 会假绿。）
  Z3 主判据（单向、硬）：面板列出的**每一条 text** 都出现在 `build_prompt(**kw)` 里。
     缺任一条 ⇒ USED_RC=3（面板说参考过、喂给模型的东西里没有）。
  Z4 尺子有牙：
     Z4a 抽掉一行再拼 prompt（模拟产品只带 4 条）⇒ 判据必须**恰好**抓到被抽走的那一条；
         抓不到 ⇒ USED_RC=2（Z3 恒真，本轮"都带上了"三个字都不许写）。
     Z4b 等价对照：不抽 ⇒ 必须一条都不报（否则 Z4a 的红是噪声）。
  Z5 预测（申报，不判）：把第 3 条换成「2 个前导空格 + 200 字」，走产品两处截断 ⇒ 面板 text 会**不是**
     prompt 的子串（因为 ctx 少剥空白、尾部早切 2 字）。预测=会分岔。不分岔则撤回机制叙述。
  Z6 分母（真库只读，`mode=ro`，不写一行）：本地库里 ① `events.summary` ② `messages.content`
     两族行各数四格：总行数、length>160、首字符是空白、以及「length>155 ∧ 首字符空白」的候选里
     **按产品那两行原式**（面板 `raw.strip()[:160]` vs ctx `raw[:160]`）真分岔的条数。
     🔴 不用"长度阈值"近似：>160 只是必要条件，会多数。种群 0 ⇒ 只写"机制在、本地没机会发生"。
  Z7 申报（不判）：`plan_prompt` 里带得动几条（`[:400]`，预期 2/5）。
     🔴 "调用成功"必须自己占一格：v2 首跑这里打了"规划 prompt 带 0 条"，其实是 `TypeError:
     plan_prompt() got an unexpected keyword argument 'gaps'` 被 except 吞掉的**假读数**
     （调不通 ≠ 带 0 条，与「键在≠值非空」同族）。kwargs 改按 `inspect.signature` 筛。
  Z8 读数落 `输出/_scratch/r250_used_memory_reach_v2.json`。
零模型调用、零真检索、零配额；退出码 0＝Z1–Z4 全过／3＝Z3 缺条／2＝夹具或尺子不过。
用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r250_used_memory_reach_v2.py
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys
import tempfile

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r250reach2-"))

import companion.db as db_module                       # noqa: E402
db_module.DB_PATH = TMP / "reach.db"                   # 🔴 不碰被跟踪的 data/yanban.db
db_module._CONN = None

from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor                   # noqa: E402
from companion.intent.model import ResearchIntent           # noqa: E402

fails: list[str] = []
readings: dict[str, object] = {}


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("[ok] " if ok else "[RED] ") + name + (("｜" + detail) if detail else ""))
    if not ok:
        fails.append(name)


def note(s: str) -> None:
    print(s)


# ---------- Z0 ----------
tracked = (REPO / "data").resolve()
check("Z0a 库路径已指到临时目录（不碰被跟踪的 db）",
      str((TMP / "reach.db").resolve()).lower().find(str(tracked).lower()) == -1,
      "DB_PATH=" + str(db_module.DB_PATH))
check("Z0b 产品函数取得到（import 的是仓内那一份）",
      hasattr(mentor, "build_prompt") and hasattr(dm, "_used_memory") and hasattr(dm, "_mentor_kwargs"),
      "mentor=" + str(getattr(mentor, "__file__", "?")))

USER = "我这阵子在弄图神经网络做异常检测，先按老规矩给我几篇。"
ROW = "R250ROW"
KWKEYS = ("user_text", "intent", "history", "memory_ctx", "papers", "gaps", "plan",
          "followup_ctx", "profile_ctx")


def mk_items(n: int = 5, at: int | None = None, pad: int = 150) -> list[dict]:
    """at 那一行换成「2 前导空格 + 200 字」，其余是干净形态（Z5 的植入走产品自己的截断）。"""
    items = [{"id": 900 + i, "kind": "event", "role": None,
              "summary": f"{ROW}{i} " + ("记" * pad)} for i in range(n)]
    if at is not None:
        items[at] = {"id": 950 + at, "kind": "event", "role": None,
                     "summary": "  " + f"{ROW}X{at} " + ("空" * 200)}
    return items


def run(items: list[dict]):
    intent = ResearchIntent(project_id="r250reach")
    intent.extra = {"memory_blocklist": []}
    turn = {"project_id": "r250reach", "intent": intent, "papers": [],
            "history": [], "gaps": [], "plan": None, "memory_items": items}
    kw = dm._mentor_kwargs(turn, USER)
    prompt = mentor.build_prompt(**{k: v for k, v in kw.items() if k in KWKEYS})
    return turn, kw, prompt, dm._used_memory(turn)


turn, kw, prompt, panel = run(mk_items())
mem_ctx = kw.get("memory_ctx") or ""
rows_in_ctx = [l for l in mem_ctx.split("\n") if l.startswith("- [")]
check("Z1 夹具接上：memory_ctx 有 5 行", len(rows_in_ctx) == 5,
      f"行数={len(rows_in_ctx)} 长度={len(mem_ctx)}")
check("Z2 面板面：_used_memory 列 5 条、每条 text 非空且带 source/tag",
      len(panel) == 5 and all(p.get("text") and p.get("source") and p.get("tag") for p in panel),
      f"N={len(panel)} 最短={min([len(p['text']) for p in panel] or [0])}")

if fails:
    note("  诊断：memory_ctx 前 200 字 = " + json.dumps(mem_ctx[:200], ensure_ascii=False))
    print(f"判读：{len(fails)} 条前置不过 ⇒ USED_RC=2（仪器没连上，不写任何产品结论）")
    sys.exit(2)


def missing_of(panel_rows, pr):
    return [p["text"][:24] for p in panel_rows if p["text"] not in pr]


missing = missing_of(panel, prompt)
check("Z3 主判据：面板列出的每一条 text 都在正文 prompt 里（'参考了'⇔'确实喂进去了'）",
      not missing, f"prompt 长 {len(prompt)}，缺 {len(missing)} 条 {missing[:2]}")

# ---------- Z4a 植入：ctx 少一行（模拟产品只带 4 条），判据必须恰好抓到那一条 ----------
ctx4 = "\n".join([l for l in rows_in_ctx if f"{ROW}2" not in l])
prompt4 = mentor.build_prompt(**{**{k: v for k, v in kw.items() if k in KWKEYS},
                                 "memory_ctx": ctx4})
miss4 = missing_of(panel, prompt4)
check("Z4a 尺子有牙：抽掉第 3 条的记录再拼 prompt，判据必须抓到它",
      len(miss4) == 1 and miss4[0].startswith(f"{ROW}2"),
      f"抓到 {len(miss4)} 条 {miss4}")
# ---------- Z4b 等价对照：不抽就一条都不许报 ----------
prompt_eq = mentor.build_prompt(**{**{k: v for k, v in kw.items() if k in KWKEYS},
                                   "memory_ctx": "\n".join(rows_in_ctx)})
check("Z4b 等价对照：ctx 逐字等价重写（join 一遍）后一条都不报",
      not missing_of(panel, prompt_eq), str(missing_of(panel, prompt_eq)))

hard = [f for f in fails if not f.startswith("Z3")]
if hard:
    print("判读：" + "；".join(hard) + " ⇒ USED_RC=2（尺子坏了，Z3 的读数作废，不写任何产品结论）")
    sys.exit(2)

# ---------- Z5 预测：植入改走产品自己的两处截断 ----------
turn5, kw5, prompt5, panel5 = run(mk_items(at=2))
miss5 = missing_of(panel5, prompt5)
t3 = panel5[2]["text"]
ctx3 = [l for l in (kw5.get("memory_ctx") or "").split("\n") if l.startswith("- [")]
note("[申报] Z5 前导空白+超长那型：面板抓到缺 %d 条（预测=1，因为 ctx 少 .strip()、尾部早切）；"
     "面板 text 长 %d，ctx 行去前缀长 %d" % (len(miss5), len(t3), len(ctx3[2]) - 10))
readings["z5_predict_diverge"] = True
readings["z5_observed_missing"] = len(miss5)
readings["z5_planted_in_missing"] = t3[:24] in miss5

# ---------- Z6 分母：真库只读，Z5 那型在真实数据里有没有种群 ----------
# 🔴 判据用**产品那两行的原式**，不用长度阈值近似：面板 = raw.strip()[:160]，
#    ctx 行 = raw[:160] ⇒ 分岔条件＝"面板串不是 ctx 串的子串"，长度 >160 只是必要条件、会多数。
WS = (" ", "\t", "\n", "\r")


def diverges(raw: str) -> bool:
    return bool(raw) and raw.strip()[:160] not in raw[:160]


REAL = REPO / "data" / "yanban.db"
pop = {"reachable": False}
if REAL.is_file():
    con = sqlite3.connect("file:" + REAL.as_posix() + "?mode=ro", uri=True)
    pop = {"reachable": True}
    try:
        for label, table, col in (("events", "events", "summary"), ("messages", "messages", "content")):
            total = con.execute("SELECT count(*) FROM " + table).fetchone()[0] or 0
            gt160 = con.execute("SELECT count(*) FROM " + table + " WHERE length(" + col + ")>160").fetchone()[0] or 0
            lead = con.execute("SELECT count(*) FROM " + table + " WHERE " + col + " IS NOT NULL AND substr("
                               + col + ",1,1) IN (' ', char(9), char(10), char(13))").fetchone()[0] or 0
            cand = [r[0] for r in con.execute(
                "SELECT " + col + " FROM " + table + " WHERE " + col + " IS NOT NULL AND length(" + col +
                ")>155 AND substr(" + col + ",1,1) IN (' ', char(9), char(10), char(13))") if r[0]]
            ndiv = sum(1 for s in cand if diverges(s))
            pop[label] = {"rows": total, "gt160": gt160, "lead_ws": lead,
                          "candidates_gt155_and_lead_ws": len(cand), "diverging": ndiv}
            note("[申报] Z6 %s.%s：%d 行（>160 字 %d，首字符是空白 %d）；两者都够格当候选 %d 条，"
                 "其中按产品原式**真分岔** %d 条" % (table, col, total, gt160, lead, len(cand), ndiv))
    finally:
        con.close()
else:
    note("[申报] Z6 真库文件不在盘上 ⇒ 分母未测：" + str(REAL))
readings["z6_population"] = pop

# ---------- Z7 申报：规划阶段带得动几条 ----------
# 🔴 首跑（本轮 v2 第一次跑）这里打了"规划 prompt 带 0 条"，其实是 `plan_prompt() got an
#    unexpected keyword argument 'gaps'` 被 except 吞掉后的**假读数**（与 §「键在≠值非空」同族：
#    调不通 ≠ 带 0 条）。正解＝按函数自己的签名筛 kwargs，并把"调用成功"本身当一格里打出来。
import inspect                                        # noqa: E402
plan_kwargs = {k: v for k, v in kw.items() if k in inspect.signature(mentor.plan_prompt).parameters}
plan_text, plan_err = "", ""
try:
    plan_text = mentor.plan_prompt(**plan_kwargs)
except Exception as e:  # noqa: BLE001
    plan_err = type(e).__name__ + ": " + str(e)
k_in_plan = sum(1 for p in panel if p["text"] in plan_text)
note("[申报] Z7 面板 N=5 条：正文 prompt 带 %d 条、规划 prompt 带 %d 条（`plan_prompt` 写 memory_ctx[:400]；"
     "kwargs 按签名筛过 %s 个键；调用失败=%s）"
     % (5 - len(missing), k_in_plan if plan_text else -1, len(plan_kwargs), plan_err or "无"))
readings["z7_plan_ok"] = bool(plan_text) and not plan_err
readings["z7_plan_rows_present"] = k_in_plan if plan_text else None

path = REPO.parent.parent / "输出" / "_scratch" / "r250_used_memory_reach_v2.json"
path.write_text(json.dumps({"mem_ctx_rows": len(rows_in_ctx), "panel": panel,
                            "prompt_len": len(prompt), "missing": missing,
                            "plant_z4a_missing": miss4, "z5": {k: v for k, v in readings.items()
                                                               if k.startswith("z5")},
                            "z6_population": pop, "z7_plan_call_ok": readings["z7_plan_ok"],
                            "z7_plan_rows_present": readings["z7_plan_rows_present"]},
                           ensure_ascii=False, indent=2), "utf-8")
note("[ok] Z8 读数已落 " + str(path))

if missing:
    print("判读：Z3 缺 %d 条 ⇒ USED_RC=3（面板说参考过、正文 prompt 里没有，产品红，读数照写）" % len(missing))
    sys.exit(3)
print("判读：Z1–Z4 全过 ⇒ USED_RC=0（面板列的每条都真在正文 prompt 里，且这把尺会咬人；"
      "Z5/Z6/Z7 只是申报）")
sys.exit(0)

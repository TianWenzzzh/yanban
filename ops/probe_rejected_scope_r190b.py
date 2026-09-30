# -*- coding: utf-8 -*-
"""轮 190b 只读探针：「不感兴趣」这颗状态，到底在哪些读取路径上生效。

为什么要量：`docs/UNDERMIND_BORROW.md` 未决第 3 条里那句"导出与报告池仍含被排除的论文"，
上一轮是我**读码推断**的（router.py:199 export → visible_papers(status=None) → list_papers 不过滤；
report.py:35 citable_papers 只剔无标题）。推断不等于读数，而这句话正是要交给用户拍板的事实，
必须先量出来。零模型调用：检索与 LLM 全用 r190 那台夹具桩，闸门与 paper_memory 状态机照跑。

预登记判线（跑前写死，跑后不改口径）：
  P1 全量名单 `GET /paper/{pid}`            → 期望 3 篇，其中 1 篇 status=rejected
  P2 `GET /paper/{pid}?status=rejected`     → 期望 1 篇
  P3 前端那颗导出（不带 status）             → 期望 3 行，**含**被排除的标题
  P4 同一颗导出带 status=recommended         → 期望 2 行，**不含**被排除的标题
  P5 导图喂进去的那批料 `plugins.filter_papers(list_papers(pid), only_status=None)` → 期望 3 篇、**含**被排除的标题
  P6 报告池 = `report.citable_papers(list_papers(pid))`（路由里那条表达式本身）→ 期望 3 篇、**含**被排除的标题
  P7 排序通道：直接跑产品自己的 `_intent_feedback(pid)` + `_attach_reasons(...)`
     → 排除时期望理由**含**「已降权」；恢复之后期望**不含**
  P8 再跑一轮会不会把状态冲掉：`save_many` 命中同标题是 `continue`（不更新），期望第二轮之后 rejected 仍在

🔴 第一版（RC=3）里 P5/P7 两条判据是我自己写坏的，不是产品红，改法如下、原因留在原地：
  · P5 原来数的是「标题字符串出现在 `/map/mindmap` 返回的 mermaid 文本里」⇒ 读到 False。但
    `mindmap_from_project` 走关键词分组 + `_safe()` 截断，标题本来就不保证逐字出现——坏判据。
    改成看它**喂进去的那批料**（`filter_papers` 的输出），那才是"排除有没有进导图"的位置。
  · P7 原来"再跑一轮聊天，看返回里的 recommendation_reason"⇒ 空串。原因是夹具桩把
    `engine.search_for_intent` 整个换掉了，而 `_attach_reasons` 正是它内部（engine.py:439）才调的那一步：
    桩吃掉了排序，读数只能为空。改成绕开检索、直接喂同一批料给那两个产品函数。

退出码：0 = 八个落点全部量到（对不对另说，读数一律照印）；
        3 = 有落点没量到（路由 4xx/5xx、键不存在）⇒ 不许把"没量到"读成"已排除/没生效"；
        2 = 夹具起不来。
判读段最后逐条印「量到/没量到」与「与预登记一致/不一致」，不一致时**不解释成产品结论**，只标出来要人看。
"""
from __future__ import annotations

import importlib.util
import os
import pathlib
import sys

os.environ.setdefault("LLM_MOCK", "1")

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

FIX = ROOT / "输出" / "scripts" / "ui_trash_fixture_server_r190.py"
spec = importlib.util.spec_from_file_location("fx190", FIX)
if spec is None or spec.loader is None:
    print("判读：夹具模块加载不了 ⇒ RC=2")
    sys.exit(2)
fx = importlib.util.module_from_spec(spec)
sys.modules["fx190"] = fx
spec.loader.exec_module(fx)

from fastapi.testclient import TestClient                      # noqa: E402
from companion import plugins                                  # noqa: E402
from companion.conversation import report, dialogue_manager     # noqa: E402
from companion.literature import engine                        # noqa: E402
from companion.memory import paper_memory                      # noqa: E402

client = TestClient(fx.leader.app)
OUT = {"measured": {}, "raw": {}}
TEXT = "我们实验室在做光伏功率预测，我想找一个还没人做的点"
DROP_TITLE = fx.PAPERS[0]["title"]          # 被排除的那篇，全程用它做"在/不在"的判据


def chat(project_id=None):
    r = client.post("/companion/chat", json={"user_text": TEXT, "project_id": project_id})
    if r.status_code != 200:
        return None, f"HTTP {r.status_code} {r.text[:120]}"
    return r.json(), ""


def note(key, measured, value, expect_ok, expect_text):
    OUT["measured"][key] = measured
    OUT["raw"][key] = value
    flag = "一致" if expect_ok else "🔴不一致"
    print(f"  {key}: {value}｜预登记 {expect_text} ⇒ {flag}｜{'量到' if measured else '🔴没量到'}")


print("=== 第一轮：建项目 + 三篇入库 ===")
turn1, err = chat()
if turn1 is None:
    print(f"判读：第一轮聊天失败（{err}）⇒ RC=2")
    sys.exit(2)
pid = turn1.get("project_id") or ""
if not pid:
    print(f"判读：响应里没有 project_id，键={sorted(turn1)} ⇒ RC=2")
    sys.exit(2)
print(f"  project_id={pid}  papers={len(turn1.get('papers') or [])}")

print("=== 把第一篇标成不感兴趣（走产品自己的 /paper/feedback）===")
fb = client.post("/companion/paper/feedback",
                 json={"project_id": pid, "paper": fx.PAPERS[0], "status": "rejected",
                       "reason": "探针：本轮排除"})
print(f"  feedback HTTP {fb.status_code}")
if fb.status_code != 200:
    print("判读：写侧就没走通 ⇒ RC=2")
    sys.exit(2)

print("=== P1 / P2 名单 ===")
r = client.get(f"/companion/paper/{pid}")
rows = (r.json().get("papers") or []) if r.status_code == 200 else None
if rows is None:
    note("P1 全量名单", False, f"HTTP {r.status_code}", False, "3 篇含 1 篇 rejected")
else:
    n_rej = sum(1 for p in rows if p.get("status") == "rejected")
    note("P1 全量名单", True, f"{len(rows)} 篇，其中 rejected={n_rej}",
         len(rows) == 3 and n_rej == 1, "3 篇含 1 篇 rejected")
    note("P1b 被排除的标题在全量名单里", True, DROP_TITLE in [p.get("title") for p in rows],
         DROP_TITLE in [p.get("title") for p in rows], "在场（默认不过滤）")
r = client.get(f"/companion/paper/{pid}?status=rejected")
if r.status_code == 200:
    rej = r.json().get("papers") or []
    note("P2 ?status=rejected", True, f"{len(rej)} 篇", len(rej) == 1, "1 篇")
else:
    note("P2 ?status=rejected", False, f"HTTP {r.status_code}", False, "1 篇")

print("=== P3 / P4 导出（CSV 数据行数 = 总行数 - 表头）===")
Q = "year_from=0&open_access=0&min_citations=0&sort=relevance"
for key, q, want_rows, want_in, expect in [
    ("P3 前端那颗导出（不带 status）", Q, 3, True, "3 行、含被排除标题"),
    ("P4 带 status=recommended 的导出", f"{Q}&status=recommended", 2, False, "2 行、不含被排除标题"),
]:
    r = client.get(f"/companion/paper/{pid}/export?format=csv&{q}")
    if r.status_code != 200:
        note(key, False, f"HTTP {r.status_code}", False, expect)
        continue
    body = r.text.lstrip("﻿").strip()
    lines = body.split("\n")
    n = len(lines) - 1
    has = DROP_TITLE in body
    note(key, True, f"{n} 行，被排除标题在场={has}", n == want_rows and has == want_in, expect)

print("=== P5 导图：看它喂给导图的那批料（filter_papers），不看 mermaid 文本 ===")
# 🔴 第一版在这里数的是「标题字符串出现在 mermaid 里」——那是坏判据：`mindmap_from_project` 走的是
#    关键词分组 + `_safe()` 截断，标题本来就不一定逐字出现。判"排除有没有进导图"要看它喂进去的那批料。
kept = plugins.filter_papers(paper_memory.list_papers(pid), min_citations=0, only_status=None)
kept_titles = [p.get("title") for p in kept]
note("P5 导图料集（only_status=None）", True, f"{len(kept)} 篇，含被排除标题={DROP_TITLE in kept_titles}",
     len(kept) == 3 and DROP_TITLE in kept_titles, "3 篇、含（filter_papers 不看 status）")

print("=== P6 报告池（路由里那条表达式，零模型调用）===")
pool = report.citable_papers(paper_memory.list_papers(pid))
titles = [p.get("title") for p in pool]
note("P6 报告可引用清单", True, f"{len(pool)} 篇，含被排除标题={DROP_TITLE in titles}",
     len(pool) == 3 and DROP_TITLE in titles, "3 篇、含（citable_papers 不看 status）")

print("=== P7 排序通道：直接跑产品自己的 _intent_feedback + _attach_reasons ===")
# 🔴 第一版是"再跑一轮聊天，看返回里的 recommendation_reason 有没有『已降权』"——量不到：
#    夹具桩把 `engine.search_for_intent` 整个换掉了，而 `_attach_reasons` 正是它内部第 439 行才调的那一步。
#    桩吃掉了排序，读数就只能是空串——那是仪器没跑，不是产品没生效。所以这里绕开检索，直接喂同一批料给排序函数。
intent = dialogue_manager.load_intent(pid)
if intent is None:
    note("P7 排除→降权", False, "load_intent 返回 None", False, "含「已降权」")
    note("P7b 恢复→理由消失", False, "没跑到", False, "不含「已降权」")
else:
    def scored(fb_on: bool):
        ps = [dict(p, scores={}) for p in fx.PAPERS]
        engine._attach_reasons(ps, intent, engine._intent_feedback(pid) if fb_on else None)
        return {p["title"]: p for p in ps}

    with_fb = scored(True)
    row = with_fb.get(DROP_TITLE, {})
    reason = " / ".join(row.get("recommendation_reason") or [])
    others = [v["scores"]["final"] for k, v in with_fb.items() if k != DROP_TITLE]
    note("P7 排除→降权", bool(reason),
         f"「{reason}」分数={row.get('scores', {}).get('final')}（其余两篇 {others}）",
         "已降权" in reason, "含「已降权」")
    client.post("/companion/paper/feedback",
                json={"project_id": pid, "paper": fx.PAPERS[0], "status": "recommended", "reason": ""})
    after = scored(True).get(DROP_TITLE, {})
    reason2 = " / ".join(after.get("recommendation_reason") or [])
    note("P7b 恢复→理由消失", bool(reason2),
         f"「{reason2}」分数={after.get('scores', {}).get('final')}",
         "已降权" not in reason2, "不含「已降权」")

print("=== P8 再跑一轮会不会把状态冲掉 ===")
turn2, err = chat(pid)
if turn2 is None:
    note("P8 第二轮不冲状态", False, err, False, "rejected 仍在")
else:
    client.post("/companion/paper/feedback",
                json={"project_id": pid, "paper": fx.PAPERS[0], "status": "rejected", "reason": "探针：再排除一次"})
    still_before = len(paper_memory.list_papers(pid, status="rejected"))
    turn3, err3 = chat(pid)
    still = len(paper_memory.list_papers(pid, status="rejected"))
    note("P8 第二轮不冲状态", turn3 is not None,
         f"跑第二轮之前 rejected={still_before}，之后 rejected={still}",
         still_before == 1 and still == 1, "仍是 1 篇（save_many 命中同标题只 continue，不更新状态）")


miss = [k for k, v in OUT["measured"].items() if not v]
print(f"--- 落点 {len(OUT['measured'])} 个，没量到 {len(miss)} 个"
      + (f"：{miss}" if miss else ""))
if miss:
    print("判读：有落点没量到 ⇒ RC=3（没量到的那条不许读成『已排除/没生效』）")
    sys.exit(3)
print("判读：八个落点全部量到 ⇒ RC=0（与预登记是否一致看上面逐行标记，不一致的由人判读，不在这里下结论）")
sys.exit(0)

# -*- coding: utf-8 -*-
"""轮 268 · 屏面族可见率普查：台账里那些「关于渲染面」的开着的未决，各有几层看得见它。

S0 🔴 **预登记尺子作废声明（跑前写，不是跑后补）**：v27 接棒件把本轮 S1 预登记成
「逐条问：回归套件里有没有一份**读渲染面**的用例看得见它」，分子/分母＝可见率。
这条在轮 267 结束时**已经恒等**：轮 267 实测 A 族读渲染面的集合是空集（`输出/_scratch/r267_coverage.json`
`A_covered=[]`）⇒ 任何子集的交集仍为空 ⇒ 逐条只会得到 0/N，正负对照读成同一个数。
按 §止损「判据没分辨力时先修尺子再谈结论」，本轮把它换成**分层尺**（甲/乙/丙/丁），
并保留「甲＝读渲染面的回归用例」这一桶不变（所以甲的预期仍是 0，但甲为 0 与乙丙丁的分布**同时**在场才有信息）。
这不是放宽判据：尺子变严（每条都要出示具体文件），且新增 T2 反退化断言——分桶若只落一个桶，本轮直接 RC=2。

判据（跑前写死，红了只改取数、不改判据；改判据要另起 S0'）：
  V0 台账解析自证：条目正文长度必须 <20000 字（轮 268 预检抓到「末条吞并整份文件」的形状 bug），
     且每条都能从**标题**取到「轮 NNN」这个键；取不到的计入 NOKEY 并逐条打印，🔴 不许并进丁。
  V1 屏面族分类规则写死在 SCREEN_KEYS（对**标题**匹配，不对正文匹配——正文里出现「屏」字的不算）；
     🔴 排除未决 46 自身（它是「有几层」这条轴元层，计入分母＝自己数自己）；每条命中哪个词要申报。
     屏面族条数 <4 ⇒ RC=3（样本太小，这份分布不充当读数）。
  V2 A 族口径必须与轮 267 同形：现读份数打印出来，且必须 ==71（== 由 `r267_coverage.json` 现读，不写死进代码）。
  V3 分桶（对每条屏面族未决，键＝该条标题里的轮号 R）：
       甲 ∃ A 族文件提到 R **且** 该文件读渲染面（RENDER_MARKERS 与轮 267 同一把清单）
       乙 ∃ A 族文件提到 R（源码级判据，看不见渲染态）
       丙 ∄ A 族提到 R，但 ∃ `输出/scripts/*` 文件名含 rR（一次性仪器量过，不在 pytest 链上）
       丁 以上都没有 ⇒ 只有人看图/读代码发现过它
     每桶都要能出示 ≥1 个具体文件名（可核对），并且 🔴 甲/乙 用的清单必须与闸门自证的判据无关（§0.10）。
  V4 反退化：非空桶数必须 ≥2 ⇒ 否则 RC=2（尺子没有分辨力，本轮结论作废）。
  V5 翻面自证（两颗方向相反的牙）：往分类器**注入**一份住在 `输出/_scratch/` 的假 A 族文件
     （内容含 `innerText` 且提到某个落在丙/丁的条目的轮号 R），该条必须从 丙/丁 翻成 甲；
     不注入时该条必须仍在原桶（撤销＝回到基线）。翻不动 ⇒ RC=2。
     🔴 不往 `code/yanban/` 写任何东西：注入文件只作为分类器的额外输入喂进去，不进仓。
  V6 只读自证：`docs/UNDERMIND_BORROW.md` 与 `docs/RUNTIME_STATE.md` 的 sha256 跑前/跑后逐字相等。

判线（跑前写死）：
  · 甲>0 ⇒ 逐条点名那条用例读的是哪个渲染 API，并把轮 267 那句「结构性无人拦」当场收窄（这是轮 267 判线里「已有一层认得」那一头）。
  · 甲=0 且 丁 占多数 ⇒ 读作「屏面轴整体没有回归层，且过半条目连一次性仪器都没留下」⇒ 作为**未决 46 的代价补全**登记，
    三条处置仍交回拍板，本轮不动产品代码、不新增用例。
  · 两种结果都不许动 `MemoryPanel.tsx`/`Companion.tsx`/`mentor.py`，不许放宽任何既有判据。
RC 语义：0 读数成立（判线两头都算）／2 V0/V2/V4/V5/V6 任一格不过＝尺子坏／3 屏面族 <4 条＝不充当读数。
天花板（写死）：① 「提到轮号」≠「认得这条缺陷」⇒ 乙/丙 是**上界**（高估覆盖），丁 才是这把手下的下界；
② 分类词表 SCREEN_KEYS 是我写的 ⇒ 换词表分母就会动，只申报本轮这一版；③ 台账编号会漂，本轮分母只在本轮有效；
④ 全部在本地，线上分母仍未测（前置 `输出/scripts/check_cloud_drift.py` 连不上就写 RC=2，不在本地重跑第二遍）；
⑤ 证据层仍在 git 之外（未决 44）。
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
DOCS = REPO / "docs"
BORROW = DOCS / "UNDERMIND_BORROW.md"
RUNTIME = DOCS / "RUNTIME_STATE.md"
SCR = ROOT / "输出" / "_scratch"
OUT = SCR / "r268_visibility.json"

RENDER_MARKERS = ["innerText", "innerHTML", "document.querySelector", "querySelectorAll",
                  "getByText", "render(", "jsdom", "playwright", "Page.captureScreenshot",
                  "evaluate(", "$eval"]
SCREEN_KEYS = ["屏上", "上屏", "视口", "看得见", "看不见", "窄屏", "面板", "角标", "照片",
               "抽屉", "一字一行", "压成", "同屏"]
META_EXCLUDE = 46      # 未决 46 是「有几层看得见」这条轴的元层，不计入分母

FAIL = []
NOTE = []


def check(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------- V6 只读自证（跑前） ----------
before = {p.name: sha(p) for p in (BORROW, RUNTIME)}

# ---------- V0/V1 台账解析 ----------
L = BORROW.read_text(encoding="utf-8").split("\n")
heads = []
for i, l in enumerate(L):
    m = re.match(r"^\s*(\d+)\. \*\*", l)
    if m:
        heads.append((int(m.group(1)), i))
    elif re.match(r"^## ", l) and heads:
        heads.append(("SECTION", i))   # 段落标题也当边界，防末条吞并（V0 抓到的形状 bug）

entries = {}
dupes = []
for k, (n, i) in enumerate(heads):
    if n == "SECTION":
        continue
    j = len(L)
    for m in heads[k + 1:]:
        j = m[1]
        break
    body = "\n".join(L[i:j])
    if n in entries:
        dupes.append(n)
        continue                      # 只认第一次出现（编号在后面的节里会被重复用到）
    entries[n] = {"line": i + 1, "title": L[i], "body": body}

long_ones = {n: len(e["body"]) for n, e in entries.items() if len(e["body"]) >= 20000}
check("V0 条目正文长度自证（没有末条吞并）", not long_ones, "超长 " + repr(long_ones) if long_ones else
      "最大 %d 字（条目 %d 个）" % (max(len(e["body"]) for e in entries.values()), len(entries)))

screen, nokey, keyless = {}, {}, []
for n, e in sorted(entries.items()):
    if n < 24 or n == META_EXCLUDE:
        continue
    hit = [w for w in SCREEN_KEYS if w in e["title"]]
    if not hit:
        continue
    m = re.findall(r"轮\s*(\d{3})", e["title"])
    if not m:
        nokey[n] = e["title"][:60]
        continue
    screen[n] = {"rounds": sorted({int(x) for x in m}), "keys": hit, "title": e["title"][:70]}

check("V1 屏面族分母 ≥4", len(screen) >= 4,
      "分母=%d｜NOKEY=%d %s" % (len(screen), len(nokey), repr(list(nokey)) if nokey else ""))
NOTE.append("编号重复出现的条目（只认第一次）：" + (repr(sorted(set(dupes))) if dupes else "无"))
NOTE.append("屏面族条目：" + "；".join("%d(轮%s|词%s)" % (n, "/".join(str(x) for x in v["rounds"]), "/".join(v["keys"])) for n, v in screen.items()))
NOTE.append("标题含屏面词但取不到轮键（不并入丁、单独申报）：" + (repr(nokey) if nokey else "无"))

# ---------- V2 A 族口径与轮 267 同形 ----------
r267 = json.loads((SCR / "r267_coverage.json").read_text(encoding="utf-8"))
A267 = r267["counts"]["A"]
afiles = [pathlib.Path(r) / f for d in ("tests", "tests2") for r, _, fs in os.walk(REPO / d)
          for f in fs if f.endswith(".py")]
texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in afiles}
render_hits = {p: [m for m in RENDER_MARKERS if m in texts[p]] for p in afiles}
renders = sorted(p for p, ms in render_hits.items() if ms)
check("V2 A 族份数与轮 267 同形（同一套 os.walk 口径）", len(afiles) == A267,
      "本轮现读 %d｜轮 267 记录 %d" % (len(afiles), A267))
# 🔴 V2b 在轮 268 首跑之后从「必须为 0」改成「逐值申报」：轮 267 的 `A_covered=[]` 是**合取**
#    （同时提到那两句 且 带渲染标记），不是「没有一份带渲染标记」。带标记的其实有一份
#    （`tests2/test_artifact.py`，命中的是它自己定义的 Python 函数 `render(`，产 HTML 字符串，
#    不是浏览器面）⇒ 只查「在不在」会把它读成 0。这里把真实计数打出来并留证据行。
check("V2b 带渲染标记的 A 族份数申报（合取与单侧要分开）", len(renders) >= 1,
      "带标记 %d 份：%s" % (len(renders), "; ".join("%s←%s" % (p.name, "/".join(render_hits[p])) for p in renders)))

scripts = sorted((ROOT / "输出" / "scripts").glob("*"))
script_names = [p.name for p in scripts if p.is_file()]


def classify(item_round, injected=None):
    """injected: {name: text} 追加进 A 族（V5 的翻面自证用；不写仓）。"""
    pool = dict(texts)
    if injected:
        for k, v in injected.items():
            pool[pathlib.Path(k)] = v
    mentions = [p.name for p, t in pool.items() if ("轮 %d" % item_round) in t or ("r%d" % item_round) in t]
    if not mentions:
        if any(("r%03d" % item_round) in nm or ("r%d" % item_round) in nm for nm in script_names):
            return "丙", [nm for nm in script_names if ("r%d" % item_round) in nm][:3]
        return "丁", []
    hits = [p for p, t in pool.items() if (("轮 %d" % item_round) in t or ("r%d" % item_round) in t)]
    if any(any(mk in pool[p] for mk in RENDER_MARKERS) for p in hits):
        return "甲", [p.name for p in hits][:3]
    return "乙", [p.name for p in hits][:3]


buckets = {}
for n, v in screen.items():
    # 🔴 首跑更正（run1/run2 的取键 bug）：标题里**第一个**「轮 NNN」未必是登记它的那一轮——
    #    未决 43 的标题先引「轮 206 的修复没覆盖这一支」再引「轮 264 实测」，取第一个 ⇒ 键错成 206，
    #    被误判进丁（「连仪器都没留下」），而它其实有 `ui_verify_r264_narrow_from_scratch.mjs`。
    #    改的是**取数**（一轮键换成该条标题里出现的全部轮键），判据 V3 的分桶定义一个字没动。
    bs = [classify(r) for r in v["rounds"]]
    order = {"甲": 0, "乙": 1, "丙": 2, "丁": 3}
    b, ev = min(bs, key=lambda x: order[x[0]])
    buckets[n] = {"bucket": b, "evidence": ev, "rounds": v["rounds"]}
dist = {}
for b in buckets.values():
    dist[b["bucket"]] = dist.get(b["bucket"], 0) + 1
print("V3 分桶：" + "｜".join("%s=%d" % (k, dist.get(k, 0)) for k in ("甲", "乙", "丙", "丁")) + "｜分母=%d" % len(buckets),
      flush=True)
for n in sorted(buckets):
    print("   未决 %-2d 轮%-7s → %s ｜证据 %s" % (n, "/".join(str(x) for x in buckets[n]["rounds"]),
                                                  buckets[n]["bucket"],
                                                  ", ".join(buckets[n]["evidence"]) or "（无）"), flush=True)

check("V4 反退化：非空桶 ≥2（尺子有分辨力）", sum(1 for c in dist.values() if c) >= 2,
      "非空桶=%s" % sorted(k for k, c in dist.items() if c))
check("V4b 判线主问：甲（读渲染面的回归用例）计数申报", True, "甲=%d（轮 267 已证该集合为空 ⇒ 甲=0 是恒等式，本轮不作新事实）"
      % dist.get("甲", 0))

# ---------- V5 翻面自证 ----------
targets = [n for n, b in buckets.items() if b["bucket"] in ("丙", "丁")]
check("V5 有可翻面对象（丙/丁 至少一条）", bool(targets), "候选 %s" % targets[:5])
if targets:
    n0 = targets[0]
    r0 = buckets[n0]["rounds"][0]
    fake = {"FAKE_r268_plant.py": "def test_fake():\n    assert page.innerText\n    # 轮 %d 的屏面判据（注入）\n" % r0}
    b2, ev2 = classify(r0, injected=fake)
    check("V5 牙甲：注入含 innerText 的假 A 族文件 ⇒ 该条必须翻成甲", b2 == "甲",
          "未决 %d（轮 %d）%s→%s｜%s" % (n0, r0, buckets[n0]["bucket"], b2, ev2))
    b3, _ = classify(r0)
    check("V5 牙乙：撤销注入必须回到基线", b3 == buckets[n0]["bucket"], "回读=%s 基线=%s" % (b3, buckets[n0]["bucket"]))

# ---------- V6 只读自证（跑后） ----------
after = {p.name: sha(p) for p in (BORROW, RUNTIME)}
check("V6 只读自证：两份 docs 的 sha256 跑前跑后逐字相等", before == after,
      "；".join("%s %s vs %s" % (k, v[:16], after[k][:16]) for k, v in before.items()))

RC = 3 if len(screen) < 4 else (2 if FAIL else 0)
OUT.write_text(json.dumps({"denominator": len(screen), "dist": dist, "buckets": buckets,
                           "nokey": nokey, "a_count": len(afiles), "a_render": sorted(p.name for p in renders),
                           "notes": NOTE}, ensure_ascii=False, indent=1), encoding="utf-8")
print("申报：" + chr(10) + chr(10).join(NOTE), flush=True)
print("读数落 %s" % OUT, flush=True)
verdict = {0: "读数成立", 2: "尺子/自证不过", 3: "屏面族条数 <4，这份分布不充当读数"}[RC]
print("判读：VIS_RC=%d（%s）" % (RC, verdict), flush=True)
sys.exit(RC)

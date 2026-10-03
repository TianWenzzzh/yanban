# -*- coding: utf-8 -*-
# 轮 267 S1：只读普查——轮 266 量到的「同一帧同时画『这条不在当前清单里』与『还没有记忆』」
# 这道矛盾，**有没有任何一层（硬闸门／用例／产品自检）看得见它**。
#
# 预登记判据（跑之前写死；红了只能改测量并把理由追加在这里，判据实质不许放宽）
#   K0 尺子在场自证（三族各一枚正对照）：文案「还没有记忆」必须在
#      A=code/yanban/tests*、B=code/yanban/webui/src、C=输出/scripts/*.mjs 三族里**各 ≥1 命中**；
#      任一族 0 命中 ⇒ 扫描范围/编码错了 ⇒ RC=2（**不许**读成「那一族没覆盖」）。
#   K1 覆盖的定义（写死，不事后放宽）：一条判据算「看得见这道矛盾」，当且仅当它的**输入是渲染后的屏面**
#      （DOM/innerText/render 产物/浏览器读数），而不是源码字符串。渲染标记集见 RENDER_MARKERS，跑前定死。
#   K2 判据的分辨力（植入式自证，只在临时目录里做，不碰仓）：造一份「两条文案 + 一个渲染标记」的假文件
#      ⇒ 分类器必须判「覆盖」；把渲染标记换成源码字符串 ⇒ 必须判「不覆盖」。两向都不对 ⇒ RC=2。
#   K3 主读数（不判退出码）：A 族里同时点到两支文案/两个 testid 的文件逐条列 file:line，
#      并按 K1 分类；产品侧（B 族）与闸门（companion/conversation/mentor.py 的 violations 读什么）一并申报。
#   K4 本地这一型的出现读数：现读轮 266 两份 frames JSON 的命中帧/总帧，🔴 分母＝**仪器注入延迟下的采样帧**，
#      不是线上占比，也不许读成「学生会看多久」。
# 判线（跑前写死）：
#   A 族零覆盖 ⇒ 记为诚实性/呈现轴一条**未修**并登记新未决（「产品自己说两句矛盾的话而没有任何一层拦得住」），
#     「要不要加闸门」＝动产品代码＋配植入的代价，**交回拍板，不许当场静默实现**；
#   已有一层认得 ⇒ 公开收窄轮 266 那句呈现，并给那条闸门补一次「它真的会红」的植入证明（§0.7）。
# 退出码：0 读数成立／2 尺子（K0/K2）不过／3 分类器没跑起来。零产品代码、零模型调用、零配额。
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = r"E:/AIC智能体迁移包"
YB = os.path.join(ROOT, "code/yanban")
SCR = os.path.join(ROOT, "输出/_scratch")
MISS = "这条不在当前清单里"
EMPTY = "还没有记忆"
TIDS = ("memory-focus-missing", "memory-focus")
RENDER_MARKERS = ("innerText", "innerHTML", "document.querySelector", "querySelectorAll", "getByText",
                  "render(", "jsdom", "playwright", "Page.captureScreenshot", "evaluate(", "$eval")
FLOOR = {"A": 1, "B": 1, "C": 1}


def files_of(fam):
    out = []
    if fam == "A":
        for d in ("tests", "tests2"):
            base = os.path.join(YB, d)
            for r, _, fs in os.walk(base):
                out += [os.path.join(r, f) for f in fs if f.endswith(".py")]
    elif fam == "B":
        base = os.path.join(YB, "webui", "src")
        for r, dirs, fs in os.walk(base):
            if "node_modules" in r:
                continue
            out += [os.path.join(r, f) for f in fs if f.endswith((".tsx", ".ts"))]
    else:
        base = os.path.join(ROOT, "输出", "scripts")
        out = [os.path.join(base, f) for f in sorted(os.listdir(base)) if f.endswith(".mjs")]
    return [p for p in out if os.path.isfile(p)]


def read(p):
    try:
        return open(p, encoding="utf-8").read()
    except (UnicodeDecodeError, LookupError):
        return open(p, encoding="utf-8", errors="replace").read()


def hits(txt):
    return (MISS in txt or TIDS[0] in txt) and (EMPTY in txt or (TIDS[1] in txt and TIDS[0] in txt))


def rendered(txt):
    return [m for m in RENDER_MARKERS if m in txt]


BADS = []
print("== K0 尺子在场自证（三族各一枚正对照：%s）==" % EMPTY)
FAMS = {k: files_of(k) for k in "ABC"}
for k in "ABC":
    n = sum(1 for p in FAMS[k] if EMPTY in read(p))
    print("  %s 族 文件数=%d 含「%s」的文件数=%d（地板 %d）" % (k, len(FAMS[k]), EMPTY, n, FLOOR[k]))
    if n < FLOOR[k]:
        BADS.append("K0/%s：正对照 0 命中 ⇒ 扫描范围或编码错了，后面的「没有覆盖」全部作废" % k)
if BADS:
    print("判读：K0 不过 ⇒ RC=2（读数作废，**不许**读成「屏上没这句话／那族没覆盖」）")
    sys.exit(2)

print("== K2 分类器分辨力（植入式，只在临时目录，不碰仓）==")
tmp = tempfile.mkdtemp(prefix="r267k2_")
try:
    pos = os.path.join(tmp, "fake_covered.py")
    # 🔴 首跑更正（K2 那次 RC=2，留档 `输出/_logs/r267_s1_coverage.log`）：植入原本写的是 `page.querySelector(...)`，
    #    而 K1 的标记集里是 `document.querySelector`／`querySelectorAll` ⇒ **植入没带上任何声明过的标记**。
    #    红的是我的夹具，不是判据：这里改的是植入（换成标记集里真有的 `innerText`），RENDER_MARKERS 一个字没动。
    open(pos, "w", encoding="utf-8").write(
        "x = '%s'\ny = '%s'\nassert page.innerText('[data-testid=\"memory-focus\"]')\n" % (MISS, EMPTY))
    neg = os.path.join(tmp, "fake_static.py")
    open(neg, "w", encoding="utf-8").write("a = '%s'\nb = '%s'\nSRC = read('MemoryPanel.tsx')\n" % (MISS, EMPTY))
    a, b = hits(read(pos)), hits(read(neg))
    ra, rb = bool(rendered(read(pos))), bool(rendered(read(neg)))
    print("  植入正例：命中两型=%s 有渲染标记=%s（要 True/True）｜植入负例：命中=%s 渲染标记=%s（要 True/False）"
          % (a, ra, b, rb))
    if not (a and ra and b and not rb):
        BADS.append("K2：分类器在植入上没开火/误开火 ⇒ 它不是尺子")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
if BADS:
    print("判读：K2 不过 ⇒ RC=2（分类器没分辨力，K3 的「零覆盖」不成立）")
    sys.exit(2)

print("== K3 主读数：谁同时点到这两型，它读的是渲染面还是源码字符串 ==")
cov, near = [], []
for fam in "ABC":
    for p in FAMS[fam]:
        t = read(p)
        if not hits(t):
            continue
        rm = rendered(t)
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        lines = [i + 1 for i, l in enumerate(t.splitlines()) if MISS in l or EMPTY in l or TIDS[0] in l]
        (cov if rm else near).append((fam, rel, rm, lines[:8]))
for fam, rel, rm, ln in near:
    print("  [%s] %s 同时点到两型，但**没有**渲染标记（读的是源码字符串/常量）｜文案行 %s" % (fam, rel, ln))
for fam, rel, rm, ln in cov:
    print("  [%s] %s 同时点到两型**且**有渲染标记 %s ｜行 %s" % (fam, rel, rm[:3], ln))
A_COV = [x for x in cov if x[0] == "A"]

print("== K3b 硬闸门读的是什么（结构可见性，不是「没触发」）==")
mentor = read(os.path.join(YB, "companion/conversation/mentor.py"))
i = mentor.index("def violations")
seg = mentor[i:i + 2600]
rules = sorted(set(re.findall(r'"(no_source|over_claim|over_shape|[a-z_]{3,})"', seg)))
print("  violations 函数体长度=%d 字符｜出现过的规则名串样本=%s" % (len(seg), rules[:12]))
for kw in ("DOM", "innerText", "querySelector", "MemoryPanel", "html"):
    print("  闸门里是否含「%s」：%s" % (kw, kw in mentor))

print("== K4 本地这一型的出现读数（现读轮 266 两份 frames JSON）==")
rd = {}
for tag in ("r266m3", "r266n2"):
    j = json.loads(open(os.path.join(SCR, "%s_frames.json" % tag), encoding="utf-8").read())
    rd[tag] = {"hit": j["frameHitCount"], "frames": len(j["frames"]), "delayMs": j["delayMs"],
               "maxHold": j["maxHold"]}
    print("  %s：命中 %d/%d 帧｜注入延迟 %d ms（实测最长 %d ms）"
          % (tag, j["frameHitCount"], len(j["frames"]), j["delayMs"], j["maxHold"]))
out = {"A_covered": [x[1] for x in A_COV], "A_near": [x[1] for x in near if x[0] == "A"],
       "B_or_C_covered": [x[1] for x in cov if x[0] != "A"], "render_markers": list(RENDER_MARKERS),
       "counts": {k: len(v) for k, v in FAMS.items()}, "r266": rd}
open(os.path.join(SCR, "r267_coverage.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
print("  读数文件：输出/_scratch/r267_coverage.json")

verdict = ("A 族零覆盖：没有任何一条用例读的是渲染面 ⇒ 这道矛盾结构性无人拦"
           if not A_COV else "A 族有一层读渲染面 ⇒ 走判线另一头（收窄轮 266 措辞＋补植入证明）")
print("判读：%s" % verdict)
print("判读：COV_RC=%s（0 读数成立／3 有覆盖需回看）" % (0 if not A_COV else 3))
sys.exit(0 if not A_COV else 3)

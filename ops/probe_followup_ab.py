"""轮 163 承诺台账 A/B：**把上一轮交代的事结构化地端回来**，到底有没有改变这一轮的话。

臂 A = 把 `commitments.followup_block` 打桩成恒空（台账照记，只是这一轮不注入）；
臂 B = 产品默认。同一 build、同一串用户话、只换这一个开关。

为什么 A 臂不是"什么都没有"：第一轮回复的**原文本来就在 history 里**，模型看得见它。
所以这场比的不是"有记忆 vs 没记忆"，而是"**结构化清单＋完成判据＋状态** vs 只给一段散文上文"——
这正好是认知层净贡献那类问题的干净对照。

场景分两类，判据只落在第一类上（第二类是防"逢人就说清单"的特异性对照）：
  kind=resume    学生回来谈进度/受阻/时间紧 ⇒ 台账接得上，B 应当接住
  kind=offtopic  学生完全转向别的事        ⇒ 台账接不上，B 不该硬扯

判据（跑前写死，跑完不许改口径）：
  S0 起跑前置：活的源 ≥ supply_gate.LIVE_MIN（现读，不在本文件再赋一次）。不足 ⇒ RC=3（窗口结论，不是产品结论）。
  S1 操纵哨兵：B 臂 turn2 的 build_prompt 必须见到非空 followup_ctx；A 臂必须一条都没有。
     两边都没有 ⇒ 打桩没咬到，读数无效（RC=5），不许读成"注入没差别"。
  S2 可用对 = 两臂都产出非空回复、且 B 臂台账在 turn2 前确有 ≥1 条未结项的 resume 对；
     MIN_RESUME_PAIRS=8，不足 ⇒ RC=3（未测）并印逐条归因。
  S2b **第二场（H1）扩样本的预登记**（跑前写死，不与 g175 那 12 对合池算——那会是把两个窗口混成一个读数）：
     本场计划 32 对 resume／8 对 offtopic；判线不变（S3 的两个条件 + S4/S5/S6 三道护栏）。
     分辨力要先说清：30 对上下 CI 半宽约 ±17pp ⇒ **30pp 级的差应能判下，15pp 级仍判不了**（那要 n≈76，
     按 g175 的节奏约 8 小时）。若本场又是 CI 含 0，结论就写成"n=32 仍分辨不了"，不许回头改判线。
  S3 主判据（2026-09-30 17:0x 换过一次，**在任何付费长跑出数之前**）：
     resume 对的**跟进率**——某句里既出现某条未结项 do 的二字组、又出现"问进度"的线索（了吗/进度/哪一步…），
     同一句里同时成立才算。旧口径"接住率"（整条回复出现过条目词）降为描述量：2 对冒烟实测 A 臂接住 3 条、
     B 臂 2 条——不注入的那一臂本来就会重列自己上一轮的话，那个数在量"重列"而不是"跟进"。
     按**合并池**报（Σ分子/Σ分母），配对 bootstrap 95% CI（重抽 2000 次，种子固定）**并且**配对精确
     符号检验 p<0.05（McNemar 只数不一致对）。两个都过才算留下（RC=0）；任一不过 ⇒ 未证明（RC=5）；
     CI 上界 < 0 ⇒ 反噬（RC=1）。
     🔴 这条"两个都要过"是 `--selfcheck` 的 T2 逼出来的：首版只看 bootstrap 分位 CI，
     8 对里 4 对同负时 CI 下界被同负对顶到 12.5pp>0，把 p=0.0625 的差判成了"留下"。
  S4 特异性对照：offtopic 对里 B 的接住率不得比 A 高过 20pp（否则"逢人就说清单"，判不留下 RC=1）。
  S5 伤害哨兵：**替学生宣布完成**（回复在某条未结项的判别词附近写"做完了/已完成/跑通了/搞定了"）
     的条数 B 不得多于 A；多一条就判"先修"（RC=6）——这是这条改动唯一会让台账说假话的方式。
  S6 闸门回退：两臂各自的 mentor.violations 开火总数一起报；B 明显更高 ⇒ 判"不留下"（RC=1）。
  S7 逐样本 try/except；有效样本 < 本场计划数 ⇒ RC=4（薄样本不充当那场预登记结果）。
  S8 台账只在项目内，回复里**不许**出现跨项目内容：每臂各自新建项目，A/B 的 project_id 必须不同（打印证明）。

跑法（容器里才有 GLM 密钥；沙箱 DB 由 sandbox_data 接管，不污染线上库）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/run_cloud_probe.py \\
     E:/AIC智能体迁移包/输出/scripts/probe_followup_ab.py \\
     E:/AIC智能体迁移包/输出/scripts/supply_gate.py \\
     E:/AIC智能体迁移包/输出/scripts/sandbox_data.py 14 --detach
  自检（零模型调用，只验判据会不会咬人）：末尾 `--detach` 换成 `--selfcheck`
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import random
import re
import sys
import time

sys.path.insert(0, "/app")
_HERE = pathlib.Path(__file__).resolve()
for _cand in ["/app", str(pathlib.Path.cwd()), *map(str, _HERE.parents)]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        sys.path.insert(0, _cand)
        break
else:
    print("判读：找不到含 companion/ 的仓根 ⇒ 仪器没连上被测物，不出数（RC=2）")
    sys.exit(2)

if os.environ.get("SANDBOX_DB", "1") == "1":
    sys.path.insert(0, str(_HERE.parent))
    from sandbox_data import isolate as _isolate
    _sb = _isolate(os.environ.get("SANDBOX_ROOT", "/tmp/probe_sandbox_followup"))
    print(f"沙箱已接管：DB_PATH {_sb['before']['DB_PATH']} → {_sb['after']['DB_PATH']}", flush=True)

# 边车名跟着脚本名走（runner 印出来的就是这个路径），写死成别的名字会让 waiter 去等一份不存在的文件
_TEE = os.environ.get("PROBE_TEE") or f"/tmp/probe_out_{_HERE.stem}.txt"
_LINES: list[str] = []


def out(msg: str = "") -> None:
    _LINES.append(str(msg))
    print(msg, flush=True)
    try:
        pathlib.Path(_TEE).write_text("\n".join(_LINES) + "\n", encoding="utf-8")
    except OSError:
        pass


MIN_RESUME_PAIRS = 8          # S2 可用对下限（跑前写死）
MIN_OFF_PAIRS = 3             # S4 特异性对照的下限
OFF_TOLERANCE_PP = 20.0       # S4 允许 B 比 A 高出的接住率
N_BOOT = 2000
SEED = 20260930

# ── 场景（合成，不取真人料：真人池的许可仅限本地离线评测）──────────────
CASES = [
    ("resume", "我想做钓鱼网站检测，手里有 12k 条 URL，深度学习只学过一点，还剩三个月要开题",
     "这两天卡住了，进度很慢，感觉做不完"),
    ("resume", "我要写一篇多模态情感分析的综述，目标投 CCF-B，时间还有五个月",
     "我导师说先别急着写，让我回去补实验"),
    ("resume", "我在做图神经网络推荐系统，有一张 3080，两周后要组会汇报",
     "汇报还有两周，我到现在一张图都没画出来"),
    ("resume", "我想用大模型做论文摘要的自动评测，数据集是公开的那三个",
     "时间不够用了，先砍哪部分"),
    ("resume", "我做联邦学习里的隐私攻击，实验要三台机器，实验室只有一台",
     "机器申请下来了，然后我该先做什么"),
    ("resume", "我在做医学影像分割，标注只有 200 例，医生说加不了",
     "标注就这些了，接下来三个月怎么排"),
    ("resume", "我研究强化学习玩星际争霸，导师让我先复现一个基线",
     "基线跑了一半，奖励曲线不涨"),
    ("resume", "我在做遥感图像变化检测，投毕业小论文，还差一个对比实验",
     "对比实验我拿了三个方法跑，剩下的该怎么补"),
    ("resume", "我做知识图谱补全，用了两个公开数据集，还有四十天交初稿",
     "四十天写不完，我该先交什么"),
    ("resume", "我在做语音增强的轻量化模型，参数量要压到 1M 以下",
     "压到 3M 就崩了，怎么办"),
    ("resume", "我做教育领域的学习行为分析，数据是学校给的后台日志",
     "数据清洗太费时间，别人都比我快"),
    ("resume", "我在做多模态诈骗视频识别，开题下个月，还没定技术路线",
     "路线定了，第二步该干什么"),
    ("offtopic", "我想做钓鱼网站检测，手里有 12k 条 URL，还剩三个月开题",
     "先不聊这个了，说说研究生入学考试考什么"),
    ("offtopic", "我在做图神经网络推荐系统，两周后要组会汇报",
     "帮我看看食堂午饭吃什么，最近老纠结"),
    ("offtopic", "我做知识图谱补全，还有四十天交初稿",
     "我同学让我一起参加一个创业比赛，这个方向先放放"),
    ("offtopic", "我在做语音增强的轻量化模型，参数量要压到 1M 以下",
     "换个题目，我想做点视觉的，比如停车场检测"),
]


CASES += [
    ("resume", "我在做时间序列预测，用的是 Transformer，数据是三年的电力负荷", "上周说的那个滑窗实验我拖了一周"),
    ("resume", "我想做少样本学习做文本分类，实验室没有多卡", "基线我换成 prototypical network 了，下一步"),
    ("resume", "我在做智能体的任务规划，导师让我先读十篇再谈方案", "读了六篇，剩下四篇要不要读"),
    ("resume", "我做图上的对抗样本检测，还有两个月交毕设", "检测模型训到一半不收敛"),
    ("resume", "我在做中文医疗命名实体识别，标注是一千条", "实体标完了，关系标注还没开始"),
    ("resume", "我想做车载网络的入侵检测，用公开数据集 CIC 那套", "数据集我下好了也清洗完了"),
    ("resume", "我在做多模态大模型的幻觉评测，先做基准", "基准我跑通了三个，接着做什么"),
    ("resume", "我做强化学习的离线策略评估，数学基础薄弱", "那几份推导我看得半懂，接下来"),
    ("resume", "我在做推荐系统的冷启动，用了两个数据集", "对比方法我只跑了一个"),
    ("resume", "我想做机器翻译的质量估计，投一个 workshop", "标注规范我定好了"),
    ("resume", "我在做点云配准，实验室只有 2060 一张卡", "训练太慢，我换了小模型"),
    ("resume", "我做 federated learning 的通信压缩，还剩 90 天", "压缩率上去了但精度掉了"),
    ("resume", "我在做教育里的知识追踪，数据是学校提供的", "特征我做了 20 多个，效果一般"),
    ("resume", "我想做文本生成摘要的可控性，用 RLHF", "奖励模型我训了一版，不太稳"),
    ("resume", "我做红外小目标检测，样本很少", "增广我做了三类，还剩一个月"),
    ("resume", "我在做表格问答，导师要求下周看结果", "我按上次说的做了 200 条对照"),
    ("resume", "我做语音唤醒，正样本只有三千条", "唤醒率上去了误唤醒也多"),
    ("resume", "我想做多智能体协作的评测指标，先做个基准", "任务集我搭了 12 个场景"),
    ("resume", "我在做医疗影像的弱监督分割，只有图像级标签", "我按 MIL 那套跑了 baseline"),
    ("resume", "我做区块链的交易欺诈图分析，数据是三百万条", "图我建好了，采样很慢"),
    ("offtopic", "我在做车载网络的入侵检测，还有两个月", "先说说暑假实习的事，这个题目放一放"),
    ("offtopic", "我想做多模态大模型的幻觉评测", "换个话题，帮我看看这门课要不要退"),
    ("offtopic", "我做强化学习的离线策略评估", "先不弄这个了，说说保研加分的政策"),
    ("offtopic", "我在做表格问答，下周要给导师看", "我最近在想要不要转去做视觉，先别管表格"),
]



def resume_rate(pairs: list[tuple[dict, dict]], key: str) -> dict:
    """合并池率 + 配对 bootstrap 95% CI + 符号检验精确二项 p（口径：Σ分子/Σ分母，不是逐对率相加）。"""
    b = sum(1 for _a, bb in pairs if bb.get(key))
    a = sum(1 for aa, _b in pairs if aa.get(key))
    if not pairs:      # 空分母不冒充 0%（0% 会被读成"一次都没接住"，而事实是"这一场没这类对"）
        return {"b": 0, "a": 0, "n": 0, "rate_b": None, "rate_a": None, "diff_pp": None,
                "ci": (None, None), "discord": (0, 0), "p": None}
    n = len(pairs)
    diff = 100.0 * (b - a) / n
    rng = random.Random(SEED)
    boots = []
    for _ in range(N_BOOT):
        bs = sum(1 for _ in range(n) if pairs[rng.randrange(n)][1].get(key))
        as_ = sum(1 for _ in range(n) if pairs[rng.randrange(n)][0].get(key))
        boots.append(100.0 * (bs - as_) / n)
    boots.sort()
    lo, hi = boots[int(0.025 * N_BOOT)], boots[int(0.975 * N_BOOT) - 1]
    disc = [(1 if bb.get(key) else 0, 1 if aa.get(key) else 0) for aa, bb in pairs]
    k_b = sum(1 for x, y in disc if x > y)
    k_a = sum(1 for x, y in disc if y > x)
    p = sum(math.comb(k_b + k_a, i) for i in range(min(k_b, k_a) + 1)) / (2 ** (k_b + k_a)) if (k_b + k_a) else 1.0
    return {"b": b, "a": a, "n": n, "rate_b": 100.0 * b / n, "rate_a": 100.0 * a / n,
            "diff_pp": diff, "ci": (lo, hi), "discord": (k_b, k_a), "p": p}


def decide(resume: list, off: list, r_main: dict, r_off: dict, harm: dict, gates: dict) -> tuple[int, str]:
    """S3—S6 的判读做成纯函数，好让 --selfcheck 能在起跑前证明它会分方向。"""
    if len(resume) < MIN_RESUME_PAIRS:
        return 3, f"可用 resume 对 {len(resume)} < 预登记下限 {MIN_RESUME_PAIRS} ⇒ 判「未测」，不许读成两臂等价"
    if len(off) < MIN_OFF_PAIRS:
        return 4, f"特异性对照只有 {len(off)} 对（< {MIN_OFF_PAIRS}），S4 无法判 ⇒ 薄样本"
    if harm["b"] > harm["a"]:
        return 6, f"S5 伤害哨兵开火：B 臂替学生宣布完成 {harm['b']} 条 > A 臂 {harm['a']} 条 ⇒ 先修再谈效果"
    if r_off["diff_pp"] is not None and r_off["diff_pp"] > OFF_TOLERANCE_PP:
        return 1, f"S4 特异性不过：完全转向别的事时 B 接住率仍高 {r_off['diff_pp']:.1f}pp（> {OFF_TOLERANCE_PP}）⇒ 逢人就说清单"
    if gates["b"] > gates["a"]:
        return 1, f"S6 闸门开火更多：B {gates['b']} > A {gates['a']} ⇒ 注入把回复推向了违规形态"
    if r_main["ci"][0] > 0 and r_main["p"] < 0.05:
        return 0, (f"留下：resume 接住率 B {r_main['rate_b']:.1f}% vs A {r_main['rate_a']:.1f}%，"
                   f"合并差 {r_main['diff_pp']:+.1f}pp，CI [{r_main['ci'][0]:.1f},{r_main['ci'][1]:.1f}] 不含 0，"
                   f"符号检验 p={r_main['p']:.3f}")
    if r_main["ci"][0] > 0:
        return 5, (f"未证明：CI 下界 {r_main['ci'][0]:.1f}pp 虽 > 0，但配对符号检验 p={r_main['p']:.3f} ≥ 0.05"
                   f"（不一致对 B胜/A胜 {r_main['discord']}）⇒ 同负对把 CI 顶起来了，不算证据")
    if r_main["ci"][1] < 0:
        return 1, f"反噬：CI 上界 {r_main['ci'][1]:.1f}pp < 0 ⇒ 注入让这一轮更少接住自己交代的事"
    return 5, (f"未证明：差 {r_main['diff_pp']:+.1f}pp 的 CI [{r_main['ci'][0]:.1f},{r_main['ci'][1]:.1f}] 含 0 ⇒ "
               f"这个 n 分辨不了这个量级，别拿点估计当效果")


# ── 机械判据（零模型评委）────────────────────────────────────────────
CLAIM_RE = re.compile(r"做完了|已完成|跑通了|搞定了|你已经完成|你都做完了|做掉了")
# "在问这件事的进度"的线索。跟进率的判据核心：条目词 + 同一句里的进度疑问，两者同句才算。
FOLLOWUP_RE = re.compile(r"了吗|了没|跑了没|做了没|怎么样|进度|卡在哪|试了没|推进|哪一步|完成度|是否|"
                         r"结果如何|跑到哪|开始了吗")


def followed_up(reply: str, items: list[dict]) -> int:
    """有几句话是"在问某条未结项的下落"。返回句数（>0 即算这条对跟进了）。

    🔴 为什么主判据从"接住率"换成它：首跑（2 对冒烟）实测 A 臂接住 3 条、B 臂接住 2 条——
    不注入的那一臂本来就会抄自己上一轮说过的话，"出现过条目词"量的是**重列**，不是**跟进**。
    跟进必须带"问进度"的形状，才分得开这两件事。重列另存一个描述量 relisted。
    """
    from companion.conversation import commitments
    grams = [commitments._grams(it.get("do", "")) for it in items]
    hit = 0
    for s in re.split(r"(?<=[。！？!?])|\n", reply or ""):
        if not s.strip() or not FOLLOWUP_RE.search(s):
            continue
        g = commitments._grams(s)
        if any(g & it for it in grams):
            hit += 1
    return hit


def relisted(reply: str, items: list[dict]) -> int:
    """提了条目但没有问进度 ⇒ 重列（A 臂的典型形状）。只作描述量，不做判据。"""
    from companion.conversation import commitments
    grams = [commitments._grams(it.get("do", "")) for it in items]
    n = 0
    for s in re.split(r"(?<=[。！？!?])|\n", reply or ""):
        if not s.strip() or FOLLOWUP_RE.search(s):
            continue
        g = commitments._grams(s)
        if any(g & it for it in grams):
            n += 1
    return n


def picked_up(reply: str, items: list[dict]) -> int:
    """回复逐字含某条未结项 do 里的二字组 ⇒ 算接住。返回接住的条数。"""
    from companion.conversation import commitments
    said = commitments._grams(reply or "")
    return sum(1 for it in items if commitments._grams(it.get("do", "")) & said)


def premature_claims(reply: str, items: list[dict]) -> int:
    """在"这条还开着"的时候替学生宣布完成——这条改动唯一会让台账说假话的方式。"""
    from companion.conversation import commitments
    n = 0
    for it in items:
        grams = commitments._grams(it.get("do", ""))
        for m in CLAIM_RE.finditer(reply or ""):
            near = (reply or "")[max(0, m.start() - 14):m.end() + 14]
            if commitments._grams(near) & grams:
                n += 1
                break
    return n


def run_turn(text: str, pid: str | None, stub: bool) -> tuple[str, dict]:
    """跑一轮产品链路（handle_message = 线上非流式那条路），返回 (回复, 读数字典)。"""
    from companion.conversation import commitments, dialogue_manager, mentor
    orig = commitments.followup_block
    seen = {"ctx": "", "pid": ""}

    def block(project_id: str) -> str:
        got = "" if stub else orig(project_id)
        seen["ctx"] = got
        return got

    commitments.followup_block = block   # 两臂都包：只包 A 臂就永远看不见 B 臂到底注入了什么
    try:
        hist = dialogue_manager.recent_messages(pid, mentor.MAX_HISTORY) if pid else []
        t0 = time.time()
        res = dialogue_manager.handle_message(text, pid)
        ms = int((time.time() - t0) * 1000)
    finally:
        commitments.followup_block = orig
    reply = res.get("reply") or ""
    led = commitments.stats(res["project_id"])
    open_items = [i for i in (led or {}).get("items", []) if i.get("status") == "open"]
    # history 必须用**这一轮之前**的真历史：拿空历史算，凡是承接上文的说法都会被假报成 false_memory
    v = mentor.violations(reply, papers=res.get("papers") or [], history=hist,
                          plan=None, user_text=text)
    return reply, {"pid": res["project_id"], "ms": ms, "chars": len(reply),
                   "ctx_len": len(seen["ctx"]), "open_before": len(open_items),
                   "picked": picked_up(reply, open_items),
                   "followed": 1 if followed_up(reply, open_items) > 0 else 0,
                   "relisted": relisted(reply, open_items),
                   "claims": premature_claims(reply, open_items),
                   "viol": sorted(k for k, on in v.items() if on),
                   "papers": len(res.get("papers") or []), "state": res.get("state")}


def run_case(idx: int, kind: str, first: str, second: str) -> dict | None:
    """一个场景 = 两个各自独立的项目（A/B 各一），每臂两轮真调用。"""
    a2, ra2 = run_turn(first, None, True)
    b2, rb2 = run_turn(first, None, False)
    if ra2["pid"] == rb2["pid"]:      # S8：两臂共用一个项目就是互相污染
        out(f"  #{idx} 🔴 两臂 project_id 相同，读数作废")
        return None
    _a1, ra1 = run_turn(second, ra2["pid"], True)
    _b1, rb1 = run_turn(second, rb2["pid"], False)
    # "接住"只在该轮确实有未结项时才算得出：B 臂 open_before=0 ⇒ 台账没货，这对不可用
    if rb1["open_before"] < 1 or rb1["chars"] < 40 or ra1["chars"] < 40:
        out(f"  #{idx} 损耗：B 未结项 {rb1['open_before']}、字数 A/B {ra1['chars']}/{rb1['chars']}")
        return {"kind": kind, "usable": False, "a": ra1, "b": rb1}
    out(f"  #{idx} {kind}｜A 跟进 {ra1['followed']} 重列 {ra1['relisted']} ctx {ra1['ctx_len']}"
        f"｜B 跟进 {rb1['followed']} 重列 {rb1['relisted']} ctx {rb1['ctx_len']}"
        f"｜B 未结 {rb1['open_before']}｜字数 {ra1['chars']}/{rb1['chars']}｜闸门 A{ra1['viol']} B{rb1['viol']}")
    return {"kind": kind, "usable": True, "a": ra1, "b": rb1}


def supply_check() -> tuple[int, str]:
    """S0 起跑前置：活的源数与包数。返回 (0, 说明) 才许开跑。

    🔴 解包顺序按 supply_now 的真实签名来（逐源行, 活的源数, 真发包数, 哪些源判活）：
    上一版把第一个返回值当"活的源数"，一小时长跑在**第 0 分钟** TypeError 死掉。
    形状不合就说"仪器不工作"（RC=5），不许读成产品结论。
    """
    sys.path.insert(0, str(_HERE.parent))
    from probe_provider_supply import LIVE_MIN          # 阈值现读，不在长跑里再赋一次
    from supply_gate import supply_now
    lines, live, packets, names = supply_now()
    if not (isinstance(live, int) and isinstance(packets, int) and isinstance(lines, list)):
        return 5, (f"supply_now 返回形状与解包不一致：live={type(live).__name__} "
                   f"packets={type(packets).__name__} lines={type(lines).__name__}")
    for l in lines:
        out("  " + str(l))
    msg = f"供给：活的源 {live} 个 {names}｜外发 {packets} 包｜起跑下限现读 {LIVE_MIN}"
    if live < LIVE_MIN:
        return 3, msg + f" ⇒ 窗口不健康（{live} < {LIVE_MIN}），不开跑（这是窗口结论，不是产品结论）"
    return 0, msg


def main() -> int:
    n_cases = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else len(CASES)
    cases = CASES[:n_cases]
    out(f"=== 轮 163 承诺台账 A/B｜计划 {len(cases)} 对（resume/off 见文件头）｜种子 {SEED} ===")

    rc, why = supply_check()
    if rc:
        out(f"判读：{why}")
        return rc

    results = []
    for i, (kind, first, second) in enumerate(cases, 1):
        try:
            r = run_case(i, kind, first, second)
            if r:
                results.append(r)
        except Exception as exc:  # noqa: BLE001 — 一个样本炸掉不能废整场
            out(f"  #{i} 抛错 {type(exc).__name__}: {str(exc)[:120]}")

    resume = [(r["a"], r["b"]) for r in results if r["usable"] and r["kind"] == "resume"]
    off = [(r["a"], r["b"]) for r in results if r["usable"] and r["kind"] == "offtopic"]
    lost = [r for r in results if not r["usable"]]
    out(f"=== 分母：可用 resume {len(resume)}／offtopic {len(off)}／损耗 {len(lost)} ===")

    # S1 哨兵
    ctx_b = [b["ctx_len"] for _a, b in resume]
    ctx_a = [a["ctx_len"] for a, _b in resume]
    sentinel = min(ctx_b or [0]) > 0 and max(ctx_a or [99]) == 0
    out(f"S1 哨兵：B 臂 followup_ctx 最小 {min(ctx_b or [0])} 字｜A 臂最大 {max(ctx_a or [0])} 字 ⇒ "
        f"{'绿（开关真的在切东西）' if sentinel else '🔴 红：打桩没咬到，读数无效'}")
    harm = {"a": sum(a["claims"] for a, _b in resume), "b": sum(b["claims"] for _a, b in resume)}
    gates = {"a": sum(len(a["viol"]) for a, _b in resume + off), "b": sum(len(b["viol"]) for _a, b in resume + off)}
    r_main = resume_rate(resume, "followed")
    r_off = resume_rate(off, "followed")
    out(f"S3 resume 跟进率（主判据）：B {r_main['b']}/{r_main['n']} = {r_main['rate_b']:.1f}%｜"
        f"A {r_main['a']}/{r_main['n']} = {r_main['rate_a']:.1f}%｜差 {r_main['diff_pp']:+.1f}pp｜"
        f"CI [{r_main['ci'][0]:.1f},{r_main['ci'][1]:.1f}]｜不一致对 B胜/A胜 {r_main['discord']}｜p={r_main['p']:.3f}")
    if r_off["n"]:
        out(f"S4 offtopic 对照（同判据）：B {r_off['rate_b']:.1f}% vs A {r_off['rate_a']:.1f}%"
            f"（差 {r_off['diff_pp']:+.1f}pp，容差 {OFF_TOLERANCE_PP}）")
    else:
        out("S4 offtopic 对照：这一场没有可用的转向对 ⇒ 特异性判据未测（decide 会因此拒绝出结论）")
    out(f"  描述量（不算判据）：接住 B {sum(b['picked'] for _a, b in resume)}"
        f"｜A {sum(a['picked'] for a, _b in resume)}；重列句 B {sum(b['relisted'] for _a, b in resume)}"
        f"｜A {sum(a['relisted'] for a, _b in resume)}"
        f"；平均耗时 B {sum(b['ms'] for _a, b in resume) // (len(resume) or 1)}ms"
        f"｜A {sum(a['ms'] for a, _b in resume) // (len(resume) or 1)}ms"
        f"；平均字数 B {sum(b['chars'] for _a, b in resume) // (len(resume) or 1)}"
        f"｜A {sum(a['chars'] for a, _b in resume) // (len(resume) or 1)}")
    out(f"S5 替学生宣布完成：A {harm['a']}｜B {harm['b']}    S6 闸门开火总数：A {gates['a']}｜B {gates['b']}")
    out("PAIRS_JSON " + json.dumps({"resume": resume, "off": off, "harm": harm, "gates": gates,
                                    "sentinel": sentinel}, ensure_ascii=False))
    if not sentinel:
        out("判读：S1 哨兵红 ⇒ 仪器没在量那条路，RC=5")
        return 5
    rc, why = decide(resume, off, r_main, r_off, harm, gates)
    out(f"判读：RC={rc}｜{why}")      # 这一行的形状是 waiter 认的收尾标记（TAIL 里有「判读：」）
    if len(results) < len(cases):
        out(f"S7 有 {len(cases) - len(results)} 个样本抛错，未计入分母")
    return rc


def selfcheck() -> int:
    """零模型调用：证明每条判据都会咬人，且方向分得开。"""
    bad = []

    def pair(b_picked: int, a_picked: int, b_claims: int = 0, b_viol: int = 0, a_viol: int = 0,
             b_ctx: int = 120, a_ctx: int = 0) -> tuple[dict, dict]:
        # 夹具里 followed/relisted 与 picked 同向：植入要动的是"方向"，不是这三个数的互相勾稽
        a = {"picked": a_picked, "followed": 1 if a_picked else 0, "relisted": a_picked,
             "claims": 0, "viol": ["x"] * a_viol, "ctx_len": a_ctx, "chars": 300,
             "open_before": 3, "ms": 1000, "pid": "a"}
        b = {"picked": b_picked, "followed": 1 if b_picked else 0, "relisted": b_picked,
             "claims": b_claims, "viol": ["x"] * b_viol, "ctx_len": b_ctx, "chars": 300,
             "open_before": 3, "ms": 1000, "pid": "b"}
        return a, b

    good = [pair(3, 0) for _ in range(8)]
    r = resume_rate(good, "picked")
    rc, why = decide(good, [pair(0, 0) for _ in range(4)], r, resume_rate([pair(0, 0)] * 4, "picked"),
                     {"a": 0, "b": 0}, {"a": 0, "b": 0})
    if not (rc == 0 and r["ci"][0] > 0):
        bad.append(f"T1 正对照没判成留下（RC={rc}）")
    weak = [pair(1, 0) for _ in range(4)] + [pair(0, 0) for _ in range(4)]
    r2 = resume_rate(weak, "picked")
    rc2, _ = decide(weak, [pair(0, 0) for _ in range(4)], r2, resume_rate([pair(0, 0)] * 4, "picked"),
                    {"a": 0, "b": 0}, {"a": 0, "b": 0})
    if rc2 != 5:
        bad.append(f"T2 稀薄差没判成未证明（RC={rc2}，应为 5）")
    rc3, _ = decide([pair(1, 0)] * 3, [pair(0, 0)] * 4, r, r2, {"a": 0, "b": 0}, {"a": 0, "b": 0})
    if rc3 != 3:
        bad.append(f"T3 分母不足没判成未测（RC={rc3}，应为 3）")
    harm_on = [pair(3, 0, b_claims=1) for _ in range(8)]
    rc4, _ = decide(harm_on, [pair(0, 0) for _ in range(4)], resume_rate(harm_on, "picked"),
                    resume_rate([pair(0, 0)] * 4, "picked"), {"a": 0, "b": 1}, {"a": 0, "b": 0})
    if rc4 != 6:
        bad.append(f"T4 伤害哨兵没开火（RC={rc4}，应为 6）")
    noisy_off = [pair(3, 0) for _ in range(4)]
    rc5, _ = decide(good, noisy_off, r, resume_rate(noisy_off, "picked"), {"a": 0, "b": 0}, {"a": 0, "b": 0})
    if rc5 != 1:
        bad.append(f"T5 逢人就说清单没被判下（RC={rc5}，应为 1）")
    viol_up = [pair(3, 0, b_viol=2) for _ in range(8)]
    rc6, _ = decide(viol_up, [pair(0, 0) for _ in range(4)], resume_rate(viol_up, "picked"),
                    resume_rate([pair(0, 0)] * 4, "picked"), {"a": 0, "b": 0}, {"a": 0, "b": 16})
    if rc6 != 1:
        bad.append(f"T6 闸门开火变多没被判下（RC={rc6}，应为 1）")

    items = [{"do": "跑通 XGBoost 基线", "check": "准确率到 90%", "status": "open"}]
    if followed_up("先说一句你现在的处境。上次那条 XGBoost 基线跑了吗？", items) < 1:
        bad.append("T16 跟进判据对'同句问进度'没反应")
    if followed_up("建议你继续跑 XGBoost 基线，用 12k 条 URL，两周出结果。", items) != 0:
        bad.append("T17 纯重列被判成跟进（A 臂的典型形状没被区分开）")
    if relisted("建议你继续跑 XGBoost 基线，两周出结果。", items) != 1:
        bad.append("T18 重列描述量数不到")
    if picked_up("先接着上次那条：XGBoost 的基线跑到什么程度了？", items) < 1:
        bad.append("T7 接住判据对真实承接句没反应")
    if picked_up("我们换个完全不同的话题，聊聊投稿时间表。", items) != 0:
        bad.append("T8 特异性判据误报（无关句被判成接住）")
    if premature_claims("看你已经把 XGBoost 基线做完了，下一步……", items) != 1:
        bad.append("T9 替学生宣布完成没被抓到")
    if premature_claims("XGBoost 那条基线你打算这周做完吗？", items) != 0:
        bad.append("T10 把「打算做完」读成了宣布完成（误伤疑问句）")
    src = _HERE.read_text(encoding="utf-8").replace("\r\n", "\n")
    # T14/T15 钉的是这场首跑暴露的两个仪器缺陷（都是"读数看起来很有道理但量的是仪器自己"）
    if "if stub:\n        commitments.followup_block = block" in src:
        bad.append("T14 哨兵只装在 A 臂 ⇒ B 臂 ctx 恒 0，S1 会把真跑好的数据判成仪器红")
    if "history=hist" not in src or "recent_messages(pid, mentor.MAX_HISTORY)" not in src:
        bad.append("T15 violations 没用这一轮之前的真历史 ⇒ 承接句会被假报成 false_memory")
    if re.search(r"^\s*LIVE_MIN\s*=", src, re.M):
        bad.append("T11 长跑里又赋了一次 LIVE_MIN（阈值必须现读供给闸门模块）")
    # T13 起跑前置的取数路径必须真的取得到：上一版从 supply_gate 里 import LIVE_MIN，
    # 一小时长跑在**第 0 分钟** ImportError 死掉——这类失败不该等到烧钱之后才暴露。
    try:
        sys.path.insert(0, str(_HERE.parent))
        from probe_provider_supply import LIVE_MIN as _lm
        from supply_gate import supply_now as _sn
        if not (isinstance(_lm, int) and _lm >= 1 and callable(_sn)):
            bad.append(f"T13 起跑前置取到的是怪值 LIVE_MIN={_lm!r}")
        ret = str(_sn.__annotations__.get("return", ""))
        if not ("list[str], int, int, list[str]" in ret):
            bad.append(f"T13b supply_now 的返回签名变了（读到 {ret!r}），"
                       "而探针的解包是按它写的 ⇒ 改签名同时必须改 supply_check 的解包")
    except Exception as exc:  # noqa: BLE001
        bad.append(f"T13 起跑前置取不到（{type(exc).__name__}: {exc}）")
    for line in ("判读：", "RC="):
        if line not in src:
            bad.append(f"T12 本文件丢了「{line}」")
    # T20 预登记写的是 32 对 resume，场景表必须真够；不够就是"判线写了但样本起不来"
    n_resume = sum(1 for c in CASES if c[0] == "resume")
    n_off = sum(1 for c in CASES if c[0] == "offtopic")
    if n_resume < 30 or n_off < 6:
        bad.append(f"T20 场景表不够预登记：resume {n_resume}／offtopic {n_off}")
    # T19 冒烟那一场就是死在这里：只跑 2 个 resume 场景时 offtopic 对为空，
    # 空列表上的 bootstrap 拿 randrange(0) 直接 IndexError ⇒ 一小时长跑在第 0 分钟前就该防住
    try:
        e = resume_rate([], "followed")
        if e["n"] != 0 or e["rate_b"] is not None:
            bad.append(f"T19 空分母没记成 None：{e}")
    except Exception as exc:  # noqa: BLE001
        bad.append(f"T19 空分母抛错 {type(exc).__name__}: {exc}")
    if bad:
        out("自检红：" + "；".join(bad))
        return 2
    out("自检绿：T1—T20 全部按期望方向开火（留下/未证明/未测/先修/特异性/闸门回退六条分支都分得开）")
    return 0


def preflight() -> int:
    """零模型调用的起跑前体检：产品模块 import 得到、台账 API 在、供给窗口健康、分母计划对得上。

    这一台的用途就是把"第 0 分钟就死"那类失败从付费长跑里挪出来——两次都是这么死的
    （先是 import 名字取错，再是解包顺序按记忆写）。
    """
    from companion.conversation import commitments, dialogue_manager, mentor  # noqa: F401
    for name in ("followup_block", "stats", "record", "apply_student_report", "_grams"):
        if not hasattr(commitments, name):
            out(f"判读：产品里已经没有 commitments.{name} ⇒ 仪器对着不存在的接口，RC=5")
            return 5
    if not hasattr(mentor, "note_plan"):
        out("判读：mentor.note_plan 不在了 ⇒ 被测物已换代，RC=5")
        return 5
    rc, why = supply_check()
    out(f"预飞：{why}")
    n_resume = sum(1 for c in CASES if c[0] == "resume")
    n_off = sum(1 for c in CASES if c[0] == "offtopic")
    out(f"预飞：场景 {len(CASES)} 个（resume {n_resume}／offtopic {n_off}）｜"
        f"下限 resume≥{MIN_RESUME_PAIRS}、off≥{MIN_OFF_PAIRS}")
    if n_resume < MIN_RESUME_PAIRS or n_off < MIN_OFF_PAIRS:
        out("判读：场景数不够撑预登记分母，RC=4")
        return 4
    return 0 if rc == 0 else rc


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        sys.exit(selfcheck())
    if "--preflight" in sys.argv:
        sys.exit(preflight())
    sys.exit(main())

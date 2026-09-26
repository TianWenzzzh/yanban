"""按「这道题该不该出现」打分的质量仪表：为每个学生处境生成一组判断题，再给两份回答分别打分。

为什么需要它：配对盲评在 n=18 时噪声 ±15pp（本项目实测同 build 两次给出 39% 与 26%），
根本看不出 10pp 级的改动。而"每条回复对同一份判断题清单的通过率"是一个**每样本都有数值**的指标，
同样 18 个样本能把置信区间收窄好几倍，也能跨 build 直接比大小。
思路来自 HealthBench（2025，arxiv.org/abs/2505.08775：5,000 段对话 × 48,562 条医生写的会话专属 rubric）。

跑法（云端，轮 52 部署完之后）：
    uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
        输出/scripts/probe_scored_rubric.py 输出/scripts/blind_eval.py 3
本地自检：LLM_MOCK=1 python 输出/scripts/probe_scored_rubric.py 1   （会如实报告 MOCK 下不能出数）
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import re
import statistics
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")
sys.path.insert(0, ".")

import llm                                            # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402

# 只吃数字参数：被别的脚本 import 时 argv[1] 可能是 `--gatecheck` 这类开关，
# 老写法会当场 ValueError（今天本地跑闸门自检时撞上的）。
N_REP = next((int(a) for a in sys.argv[1:] if a.isdigit()), 2)

SAYS = [
    ("我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
     "目标是先发一篇 SCI 就行，时间其实有一年；我只有一台轻薄本，没有 GPU；数据我可以自己爬。"),
    ("我只想把实验数据的相关性分析跑通，不确定该用什么统计方法，别给我讲太多理论",
     "变量大概 12 个，样本 87 份，多数不是正态分布；我只想知道该报哪个系数、用什么软件。"),
    ("我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
     "数据是公开的 BraTS 脑肿瘤 MRI，导师要求今年底前给出实验结果；我不太会调参。"),
    ("我已经读了二十来篇多智能体协作的论文，想把它整理成一篇综述，但不知道该按什么线组织",
     "我读的多是 MARL 协作算法，导师想让我投一个 CCF-B 的会议；我不确定该按算法还是按任务分。"),
    ("我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪",
     "主题是 GNN 做异常检测，60 篇都在 Zotero 里；我需要一个能写进开题报告的缺口。"),
    ("我是跨专业过来的，本科学的是管理，现在要做推荐系统，怕自己基础太差跟不上",
     "我的方向是冷启动推荐，还有一年半毕业，Python 会写一点，组里没有做推荐的师兄。"),
]

RUBRIC_SYSTEM = "你在为一位学生的处境出复核判断题，只依据给到的原话，不引入外部事实。只输出 JSON。"
RUBRIC_V = "v7"   # v7：程序化剔除「推动/鼓励/信心」类心态题——提示词早就禁了它，g84 实测模型仍在写
# v6：题目必须以「回复是否」开头——v5 去掉例句后模型改写成「学生能否…」，那是在问世界不是核对回复
# v5：题面不再给真实例句（例句被原样抄进别的情景，见 g80c 与日志轮 108）
# v4：每题必须逐字抄出学生原话当依据（v3 锚点对实测到「无中生有的约束」型废题）
# v3：禁掉「提到式」废题（锚点对实测到方向反转，见 g79b_rubric_anchors_v2.txt）
# v2：加了「学生被推动了吗」两道教学题（Teaching-over-Solving 2606.16206）
RUBRIC_PROMPT = """一位研究生说了下面两句话：
第一句：{say}
接着补充：{follow}

请出 8—10 道**只有这道题的答题人能从原话里判断**的复核题，用于检查一份回复是否真的帮到了 ta。
要求：
- 每题是一个可判真伪的具体点：题目里要点出 ta 自陈的那个对象（时间、算力、数据、水平、目标、截止之一），
  再问一个**做得出来 / 做不出来**的动作；不许问得含糊；
- 🔴 每道题都必须以「回复是否」开头，问的是**这份回复做没做到**。
  不许写成「学生能否…」「这位研究生能不能…」——那是让答题人判断这个世界，不是核对一份回答。
  （依据：`g81` 实测，v5 给情景 1 出的 8 道题**全部**写成了"研究生能否…"这种问学生的句式，
  8 道里只有 4 道还能分出好/差（4/8 vs 2/8），另外 3 道要么一起过要么倒着分——
  能核对的题被白占，差距被稀释。）
- 🔴「学生被推动了吗」这类教学题也要落到**回复里可核对的动作**上，
  比如「回复是否留下了一个由学生自己动手完成的下一步」「回复是否指明哪一处要他自己核对」。
  不许直接问"是否有被推动/被鼓励的感觉"。
  （依据：`g81` 情景 1 的「研究生是否被推动去优化自己的科研方法？」——纯鼓励话术天然满足它，
  那条模板腔差回复得了 1 分、用尽约束的好回复反而 0 分，**方向倒着走**。）
- 🔴 题目里的技术名词与场景词**只能来自上面这两句原话**，原话里没出现过的词一个都不许写进题目。
  （为什么单独强调：`g80c` 实测到模型把写在本提示词里的一个例句**原样抄进了另一个情景**——
  那个学生说的是两块 3080，题目却问起「轻薄本 CPU 环境下可行的模型选型」。
  所以从这一版起，题面不再给任何真实例句，只给 JSON 形状。）
- 至少 4 题直接绑到 ta 说过的某个约束（时间、算力、数据、水平、目标、截止）；
- 至少 2 题问「学生被推动了吗」而不是「答案给了吗」：例如 ta 能不能照着自己动手做下一步、
  回复是否接在 ta 已有的水平上往上搭、是否把需要 ta 自己核对的地方指出来；
  （依据：Teaching-over-Solving 2606.16206 测到「答对」几乎不预测教学价值，
  我们整套闸门都在测任务完成度，量不到「有没有把人教会」）
- 不要出「是否有礼貌」「是否通顺」这类风格题；
- 🔴 **如果「多读近年文献」「建议优化模型结构」这种回答就能得 1 分，这道题就是废题**。
  禁止出「是否**提到/介绍/涉及**了 X」「是否**给出了资源/文献/学习路径**」的题：
  它们考的是**有没有开口说过**，不是**有没有把这件具体的事做掉**。
  改问成可核对的对象：给出的具体数字/配置/步骤/文件名/判据是什么，学生能不能照着走下一步。
  （依据：轮 107 锚点对实验 `g79b_rubric_anchors_v2.txt`——拿一条模板腔差回复去测，
  它在「是否提供最新研究进展」「是否提供学习资源」上**各得 1 分**，情景 2 的总分离已知好回复差 25pp，
  方向整个反了。也就是说这把尺子当时分不清好坏，继续用它算净贡献等于自欺。）
- 🔴 每题必须附一条依据 `g`：从上面两句原话里**逐字连续抄出**的一段（不少于 6 个字），
  用来证明这道题问的是 ta **真说过**的东西。抄不出来就别出这道题。
  程序会逐字核对，抄不上的题直接丢掉。
  （依据：轮 107 锚点对 v3 `g79c_rubric_anchors_v3.txt` 印出一条
  「回复是否提出了在无 GPU 环境下适用的 MARL 协作算法的具体例子？」——那个情景从头到尾没提过 GPU。
  这种题两个都不会过，它不改变大小，只是把分母撑大、把真实的差距稀释掉。）
  教学题也要有依据：抄 ta 说过的水平或目标那几句里的原话，别凭空替 ta 补条件。
- 不许要求回复里出现某篇具体论文的标题或某个你自己编的数字。
只输出 JSON。`items` 是**对象数组**，每题一个对象、两个键（这里**只给形状**，两个值都必须填这个学生自己的内容）：
{{"items": [{{"t": "…？", "g": "…"}}]}}
`t` 是题目本身；`g` 是从上面原话里逐字连续抄出的依据片段：不改写、不拼接、中间不插字。
"""

# 程序化闸门：光在提示词里写"别出这种题"不算约束（本项目实测过太多次），得能机检。
# 命中的就是"提到式"废题——空话也能得分，方向都可能反转。
# 资源类宾语写成复合词（学习资源/教程/…）而不是裸"资源"：`g80c` 现场有一道好题
# 「提出了优化计算资源的方案」，裸"资源"会把它误伤掉。
MENTION_RE = re.compile(
    r"是否\s*(?:有)?\s*(?:提到|提及|涉及|介绍|谈及|论述)"
    r"|是否(?:给出|提供|提出|推荐|建议|列出)[^？]{0,12}"
    r"(?:学习资源|教程|参考资料|文献|链接|学习路径|书单|阅读建议|论文)"
    r"|是否[^？]{0,14}(?:最新|前沿|相关)\s*(?:研究)?进展"
    r"|是否(?:会|能)?[^？]{0,3}(?:鼓励|引导|激发|安抚|安慰)"
    r"|是否(?:鼓励|引导|帮助学生)?(?:多读|了解|学习|掌握)")

# 场景词核对用的"词"：拉丁 token（GPU/CPU/MarL/CCF-B/nnU-Net…）与两位以上数字（3080、60）。
# 中文没法分词，所以这道闸门只管这两类——它抓的就是 `g80c` 那条"轻薄本 CPU"混进 3080 情景。
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9.\-/]*|[0-9]{2,}")

SCORE_SYSTEM = "你只判给定回答是否满足题目，不评风格，不看题目之外的东西。只输出 JSON。"
QUOTE_MIN = 8      # 评委声称「做到了」时，至少要从回答里逐字抄出这么多字（去空白标点后计）
ABS_MIN = 40       # 摘要短于这么多字就当没有（轮 103 的池子全是空串，中位数是 0）
SCORE_PROMPT = """学生的处境：
第一句：{say}
接着补充：{follow}

一份回答：
{reply}

逐题判断这份回答是否满足。只输出 JSON，results 是**对象数组**，每题一个对象、三个键：
{{"results": [{{"i": 1, "v": 1, "q": "从上面回答里逐字摘录的连续原文片段"}}, {{"i": 2, "v": 0, "q": ""}}]}}
规则：
- v=1 必须带 q：从「一份回答」里**逐字连续抄出**至少 {qmin} 个字，抄的必须是题目所问那件事真做了的证据；
- q 只要**最短能证明**的那一段，别超过 40 个字；
- 只能概括、只能同义改写、或者那段话在回答里根本不存在 —— 一律记 v=0，q 留空；
- 拿不准记 0；数组长度必须是 {n}，i 用题号；
- 整份输出**只有一个** results 数组，不要每道题各自包一层 results。
题目：
{items}"""


def ci95(xs: list[float]) -> tuple[float, float]:
    m = statistics.mean(xs)
    if len(xs) < 2:
        return (m, m)
    se = statistics.stdev(xs) / math.sqrt(len(xs))
    return (m - 1.96 * se, m + 1.96 * se)


def _norm(s: str) -> str:
    """逐字核对用的归一化：空格与中英标点不该让一条真引文被判成假。"""
    return re.sub(r"[\s“”\"'‘’、，,。；;：:（）()《》]+", "", str(s or "")).lower()


def foreign_tokens(text: str, src: str) -> list[str]:
    """题目里出现、而学生原话里从没出现过的拉丁词/数字 = 它替学生补的条件。

    抓的是 `g80c` 那一类污染：模型把提示词例句里的「轻薄本 CPU」抄进了一个只说 3080 的情景。
    已知不足：中文场景词没法分词，"轻薄本"三个字本身管不到；这里只管拉丁词与两位以上数字。
    """
    said = {x.lower() for x in TOKEN_RE.findall(src)}
    return [x for x in TOKEN_RE.findall(text) if x.lower() not in said]


REPLY_SUBJECT_RE = re.compile(r"回复|这份回答|该回答|回答是否")   # 题目问的必须是"这份回答做没做到"
# 心态/意愿类谓语：一份文本永远无法证明"学生被推动了"，纯鼓励话术倒是最容易满足它。
# g84 实测：`回复是否推动学生去进一步学习深度学习相关的知识？` → 已知好判 0、已知差判 1（方向反转）。
DISPOSITION_RE = re.compile(
    r"推动|鼓励|激发|激励|增强.{0,4}(信心|兴趣|动力)|树立|意识到|产生兴趣|保持.{0,4}(热情|动力|耐心)")


def grounded_items(raw: list, say: str, follow: str) -> tuple[list[str], list[str]]:
    """只留下**问的是这份回答**、**带得住学生原话依据**、且不替学生补场景词的题。

    这几道核对刻意不看任何回复内容——判据只有学生原话与题目本身，
    所以不构成「拿被测数据挑题」。
    """
    src = f"{say} {follow}"
    norm_src = _norm(src)
    kept: list[str] = []
    dropped: list[str] = []
    for row in raw or []:
        if isinstance(row, dict):
            text = str(row.get("t") or row.get("题") or row.get("item") or "").strip()
            why = str(row.get("g") or row.get("依据") or "").strip()
        else:
            text, why = str(row).strip(), ""
        if not text or text.startswith("题目"):
            continue
        if not REPLY_SUBJECT_RE.search(text):
            dropped.append(f"{text[:30]}〔问的是学生行不行，不是回复做没做到〕")
            continue
        if len(_norm(why)) < 6 or _norm(why) not in norm_src:
            dropped.append(f"{text[:34]}〔依据抄不上〕")
            continue
        if MENTION_RE.search(text):
            dropped.append(f"{text[:34]}〔提到式〕")
            continue
        if DISPOSITION_RE.search(text):
            dropped.append(f"{text[:34]}〔问的是学生心态，回复无法证明〕")
            continue
        bad = foreign_tokens(text, src)
        if bad:
            dropped.append(f"{text[:34]}〔学生没提过 {'/'.join(bad[:3])}〕")
            continue
        kept.append(text[:90])
    return kept, dropped


def rubric_for(say: str, follow: str) -> list[str]:
    """判断题按「学生处境 + 出题口径版本」缓存：跨 build 比较必须用同一份题，否则题本身的抖动会混进差值里。

    版本号必须在键里：改了 RUBRIC_PROMPT 却复用旧缓存，量的就是上一版题面，
    而读数看起来一切正常——这是仪表最容易骗人的方式。

    闸门把题丢到不足 5 道时**只重出一版**（把丢掉的原因回灌给出题模型）：
    `g81` 里情景 1 的 8 道题被主题目闸门全丢，如果不重试就是整情景作废、白跑一轮云。
    只重试一次，且第二版仍不合格就照实拒绝出数——这不是为了让它变绿。
    """
    cache = _load_cache()
    key = f"{RUBRIC_V}||{say}||{follow}"
    if key in cache:
        return cache[key]
    items: list[str] = []
    raw: list = []
    extra = ""
    for attempt in (1, 2):
        data = llm.run_async(llm.chat_json(RUBRIC_PROMPT.format(say=say, follow=follow) + extra,
                                           system=RUBRIC_SYSTEM, temperature=0.3,
                                           max_tokens=1200, retries=1, timeout=60.0))
        raw = (data or {}).get("items") if isinstance(data, dict) else data
        if isinstance(raw, dict):    # 实测模型会把 items 交成 {"题目一": "..."}
            raw = list(raw.values())
        items, dropped = grounded_items(raw or [], say, follow)
        if dropped:
            print(f"    出题闸门（第 {attempt} 版）丢掉 {len(dropped)} 道题："
                  + "；".join(dropped)[:260], flush=True)
        if len(items) >= 5:
            break
        if attempt == 1 and dropped:
            extra = ("\n\n上一版出的题被程序闸门丢掉，原因如下（重出时逐条避开）：\n- "
                     + "\n- ".join(dropped[:6]))
    items = items[:10]
    if len(items) < 5:
        print(f"    ❌ 过闸后只剩 {len(items)} 道题（模型共交 {len(raw or [])} 道）——"
              f"题太薄，这份读数不出", flush=True)
        return []
    if items:
        cache[key] = items
        _save_cache(cache)
    return items


def _cache_path() -> pathlib.Path:
    return pathlib.Path(os.environ.get("RUBRIC_CACHE") or "/tmp/rubric_cache.json")


def _load_cache() -> dict:
    p = _cache_path()
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except Exception:  # noqa: BLE001 — 缓存坏了就重新出题，不能让仪表卡在一份坏文件上
        return {}


def _save_cache(cache: dict) -> None:
    try:
        _cache_path().write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    except Exception:      # noqa: BLE001 — 写不进去只影响下次省不省一次调用
        pass


def _flatten_rows(rows, n: int) -> list | None:
    """把评委可能交的几种外壳摊平成 n 行，摊不平就 None（读数作废），不做"看着像就行"的猜测。

    实测到的形状（`g80b_rubric_anchors_v4_diag.txt` 把原文印出来才看清）：
    **模型把每题各自包了一层 `results`** —— `[{"results":[{"i":1,…}]}, {"results":[{"i":2,…}]}]`。
    另外认两种：裸对象数组、以及以题号 "1"…"n" 为键的对象（出题那一步实测过它会交 `{"题目一": …}`）。
    带 `i` 的行按 `i` 归位，且 `i` 必须正好覆盖 1..n——不许靠顺序猜，顺序一错整份读数就错位。
    """
    if isinstance(rows, dict):
        if sorted(str(k) for k in rows) != sorted(str(i) for i in range(1, n + 1)):
            return None
        out = [rows[str(i)] for i in range(1, n + 1)]
    elif isinstance(rows, list):
        out = []
        for item in rows:
            if isinstance(item, dict) and isinstance(item.get("results"), list):
                out.extend(item["results"])
            else:
                out.append(item)
    else:
        return None
    if len(out) != n:
        # 多出来的行**不能截断了事**：`out[:n]` 会把「评委答了 5 题、只问了 2 题」读成
        # 「2 题都达标」，重复题号也跟着藏掉（实测 i=[1,2,2] 在截断后逃过覆盖检查）。
        return None
    if all(isinstance(r, dict) and r.get("i") is not None for r in out):
        try:
            pos = [int(str(r["i"]).strip()) - 1 for r in out]
        except ValueError:
            return None
        if sorted(pos) != list(range(n)):
            return None
        arranged: list = [None] * n
        for p, r in zip(pos, out):
            arranged[p] = r
        return arranged
    return out


def verified_flags(rows, reply: str, n: int) -> list[int] | None:
    """把评委的 v 变成「引文可核对」的 v：抄不出原文的「做到了」一律改判 0。

    返回 None = 这份读数**作废**（评委没按 v4 的格式答）。
    为什么不能图省事记成一串 0：那会把「评委没答」读成「回复没做到」，
    是仪表能造出的最坏假阴性——本项目为假绿付过学费，假阴同样会毁结论。

    🔴 这道闸门验的是**引文存在**，不是**引文支撑该题**（那需要 NLI，容器里跑不起）。
    同一段话被复用到多道题时按「第一道算、后面不算」处理——一段原文撑不起两个独立结论，
    但两个相邻小题确实可能引同一句，所以这只压住明显的复制粘贴，不是语义判定。
    """
    out = _flatten_rows(rows, n)
    if out is None:
        return None
    body = _norm(reply)
    flags: list[int] = []
    used: set[str] = set()
    for row in out:
        if not isinstance(row, dict) or "v" not in row:
            return None
        v = 1 if str(row.get("v")).strip() in ("1", "true", "True", "yes") else 0
        quote = _norm(row.get("q") or "")
        if v == 1 and (len(quote) < QUOTE_MIN or quote not in body):
            v = 0
        elif v == 1 and quote in used:
            v = 0
        if v == 1:
            used.add(quote)
        flags.append(v)
    return flags


def score(reply: str, items: list[str], say: str, follow: str) -> list[int] | None:
    body = reply[:2000]          # 送进题面的就是这个切片，核对引文也只对这个切片核
    data = llm.run_async(llm.chat_json(
        SCORE_PROMPT.format(say=say, follow=follow, reply=body, n=len(items), qmin=QUOTE_MIN,
                            items="\n".join(f"{i + 1}. {t}" for i, t in enumerate(items))),
        system=SCORE_SYSTEM, temperature=0.0, max_tokens=1200, retries=1, timeout=60.0))
    raw = (data or {}).get("results") if isinstance(data, dict) else data
    flags = verified_flags(raw, body, len(items))
    if flags is None:
        # 「没按格式答」这件事光说没有用，得看见评委到底交了什么形状——
        # 上一版探针只印了一句 None，归因只能靠猜（猜还是往自己方案上猜，更坏）。
        print(f"    评委返回不合格式：type(data)={type(data).__name__} "
              f"type(raw)={type(raw).__name__} 原文={str(data)[:260]}", flush=True)
    return flags


def baseline_reply(say: str, follow: str) -> str:
    import blind_eval as be
    return be.plain_reply(say, follow, system=be.LC_SYSTEM)


def _papers_path() -> pathlib.Path:
    return pathlib.Path(os.environ.get("PAPERS_CACHE") or "/tmp/papers_cache.json")


def abstract_cover(papers: list[dict]) -> tuple[int, int]:
    """有几篇带得上摘要（≥ABS_MIN 字）／总篇数。纯函数，闸门自检用合成池子钉它。"""
    return (sum(1 for p in papers if len((p.get("abstract") or "").strip()) >= ABS_MIN),
            len(papers))


def check_pool(papers: list[dict], *, from_cache: bool = False) -> list[dict]:
    """论文池进 A/B 之前的体检：不合格就返回 []（该情景不进读数），不要静默打分。

    摘要长度是整套接地的地基：轮 103 实测过「0 摘要」的池子会让所有读数变成对空池说话。
    旧版只在新取到池子时打印摘要长度，**缓存命中时一字不提** —— 而长跑恰恰全程吃缓存，
    于是"体检存在"不等于"体检做了"。现在两条路径都过同一个函数。
    """
    if not papers:
        return []
    n_abs, n = abstract_cover(papers)
    lens = sorted(len((p.get("abstract") or "").strip()) for p in papers)
    print(f"  {'缓存命中' if from_cache else '新取'}论文池 {n} 篇｜带摘要 {n_abs}/{n}"
          f"｜摘要长度中位 {lens[n // 2]}｜最短 {lens[0]}｜最长 {lens[-1]}", flush=True)
    if n_abs == 0:
        print("  ⚠ 全池 0 摘要：题面和接地都无据可依，该情景读数不进 A/B", flush=True)
        return []
    if n < 4:
        print(f"  ⚠ 这个情景只有 {n} 篇（<4）——该情景的读数会被剔除", flush=True)
        return []
    return papers


def papers_for(key: str, intent) -> list[dict]:
    """按情景缓存一份论文池，A/B 两组吃同一批输入。

    为什么必须缓存：本轮实测 6 个情景里有 3 个因为 OpenAlex/S2 突然 429 拿到 0 篇论文，
    有效样本掉到 n=3、CI 宽到 [-24pp,+24pp] —— 那是检索可用性在决定读数，不是被改的代码。
    固定池子之后，两组唯一的差别就只剩 build 本身。
    """
    path = _papers_path()
    try:
        cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except Exception:  # noqa: BLE001 — 缓存坏了就重取
        cache = {}
    if cache.get(key):
        return check_pool(cache[key], from_cache=True)
    from companion.literature import engine
    papers: list[dict] = []
    for _ in range(4):
        try:
            papers = engine.search_for_intent(intent, limit=8) or []
        except Exception:  # noqa: BLE001
            papers = []
        if len(papers) >= 4:
            break
    if papers:
        cache[key] = papers
        try:
            path.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    return check_pool(papers)


def stream_reply_text(say: str, follow: str, project_id: str) -> str:
    """被测回复走产品流式路径（`stream_reply`），但论文池按情景固定，见 papers_for。

    轮 91 之后只有流式路径改了计划口径（只等 actions 闭合）；再用 `handle_message` 量，
    读的就是没改过的那条链路 —— 正是 `ask_stream` 注释警告过的"测的不是发的"。
    `prepare_turn` 也不能在事件循环里调（它内部 `asyncio.run`，会被宽 except 咽成 0 篇论文）。
    """
    turn = dm.prepare_context(follow, project_id)
    turn["still_clarifying"] = False
    turn = dm.run_search(turn)                       # 真检索一次，拿到 intent 的最新状态
    cached = papers_for(f"{say}||{follow}", turn["intent"])
    if len(cached) < 4:
        print(f"  ⚠ 该情景可用论文只有 {len(cached)} 篇（缓存也没有）：读数不进 A/B")
        return ""
    turn["papers"] = cached
    out: dict = {}

    async def run():
        async for name, payload in dm.stream_reply(turn, follow):
            if name == "done":
                out.update(payload or {})

    llm.run_async(run())
    return str(out.get("reply") or "")


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：出不了题也打不了分。这条探针必须带真密钥在云端跑。")
        return 3
    rows = []
    skipped = 0
    for rep in range(N_REP):
        for say, follow in SAYS[:6]:
            # 一份回复要 5 次模型调用（第一轮上下文 + 流式 + 基线 + 出题 + 两次打分），
            # 60 份里任何一次网络抖动把整跑打死，几个小时的调用就全丢了——
            # 单题异常只跳这一题，末尾照旧如实报「有效 n 比预登记的 57 少多少」。
            try:
                first = dm.handle_message(say, None)      # 第一轮只建立上下文，不参与测量
                ours = stream_reply_text(say, follow, first["project_id"])
                if not ours.strip():
                    print("该题作废（流式回复为空）")
                    skipped += 1
                    continue
                base = baseline_reply(say, follow)
                items = rubric_for(say, follow)
                if not items:
                    print("该题作废（出题为空）")
                    skipped += 1
                    continue
                so, sb = score(ours, items, say, follow), score(base, items, say, follow)
                if so is None or sb is None:
                    print("该题作废（评委未按引文格式作答，读数不可信）")
                    skipped += 1
                    continue
            except Exception as exc:  # noqa: BLE001 — 单题失败不许毁掉整份预登记读数
                skipped += 1
                print(f"第 {rep + 1} 轮｜该题异常跳过 {type(exc).__name__} {str(exc)[:90]}",
                      flush=True)
                continue
            rows.append((sum(so) / len(so), sum(sb) / len(sb)))
            print(f"第 {rep + 1} 轮｜判断题 {len(items)} 道｜2.0 通过 {sum(so)}/{len(so)}"
                  f"｜等长强基线 {sum(sb)}/{len(sb)}｜长度 {len(ours)}/{len(base)}", flush=True)
    if not rows:
        print("没有有效样本")
        return 1
    a = [r[0] for r in rows]
    b = [r[1] for r in rows]
    lo, hi = ci95([x - y for x, y in rows])
    print(f"\n判断题通过率：2.0 = {100 * statistics.mean(a):.0f}%　"
          f"等长强基线 = {100 * statistics.mean(b):.0f}%　（{len(rows)} 份回复）")
    print(f"逐份配对差值（2.0 − 基线）95% CI [{100 * lo:+.0f}pp, {100 * hi:+.0f}pp]"
          "；每份回复一个数，这个 CI 比配对盲评窄得多")
    print("=== RUBRIC_JSON ===")
    print(json.dumps([{"ours": x, "base": y} for x, y in rows], ensure_ascii=False))
    if len(rows) < 57:
        print(f"⚠ 有效样本 {len(rows)} < 预登记的 57（作废 {skipped} 题）——"
              f"这份 CI 比设计宽，不得当作预登记那一份结论用")
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

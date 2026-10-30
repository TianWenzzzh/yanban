"""研伴·文献检索智能体 v1（真实能力版）。

与梧桐平台已提交 ACS（agent_id 01a06c73-9263-7171-a575-05b0dedbf68a）的两个技能一一对应：
- yanban.literature.search         → 多源学术检索（sources.py：Crossref 主力含中文期刊 + arXiv 并行补充，单源失败不影响另一源）
- yanban.literature.review-framework → GLM 生成综述框架（OpenAI 兼容接口）

行为契约（与 ACS 描述一致）：
- 缺研究主题 → awaiting-input 提示补充
- 输入含"综述/框架/脉络/开题" → 综述框架技能；引号内的示例不算，同一句里有取数要求（找/查/检索/列出＋论文/文献/DOI）时按检索走
- 检索失败（网络等） → failed；生成失败 → failed
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import re
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from acps_sdk.aip import (
    Product,
    TaskCommand,
    TaskResult,
    TaskState,
    TextDataItem,
)
from acps_sdk.aip.aip_rpc_server import (
    CommandHandlers,
    DefaultHandlers,
    TaskManager,
)
from acps_sdk.amp import AccessEmitter, HeartbeatEmitter
from fastapi import FastAPI

import logging  # noqa: E402

from sources import failure_kind, multi_source_search, outward_text  # noqa: E402

# 平台分配的正式 AIC。轮 309 第二次身份迁移：1.5.1 记录审批通过时平台授予的新 AIC（现读公开
# discovery：`输出/证据/轮309/discovery_1DHO_原卡.json`）。上一版那颗 …1022（1.5.0）已随版本作废——
# 平台规则实测（registry-server 源码+控制台）：客户端**不能自选 AIC**（create schema 无此字段），
# 审批通过时给新记录**生成全新 AIC**，且已通过记录客户端**永远不能再改**（`_ensure_agent_is_editable`）
# ⇒ 每换一版就换一颗身份，服务器必须跟着迁，否则「在册卡 / 运行身份 / 证书身份」三者不一致。
# MQ 侧身份必须留在 …05BB——那张已通过记录的 AMQP 收件箱冻结为 inbox_05BB（**平台侧 1.5.1 卡上现在
# 也是这一颗**，逐字见上面那份 discovery 原卡的 endPoints），跟着 HTTP 身份一起换会把群组那条路指空。
PARTNER_AIC = "1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO"
PARTNER_AIC_MQ = "1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB"
PARTNER_NAME = "yanban-literature"

GLM_API_KEY = os.environ.get("GLM_API_KEY", "")
# ── 外部调用方的时间预算（轮 307，两个数都要小于 SDK 客户端写死的 30 秒，
#    这条由 `tests2/test_call_budget.py` 钉着；来历与实测见 `_await_within` 的说明）
SEARCH_BUDGET_S = 15.0        # 单源超了就按「暂不可用」写进结果，另一支照发
CAPABILITY_BUDGET_S = 20.0    # 整次能力调用的外墙；轮 308 把综述的生成量降到能在它内跑完（实测 27—32s→见 _glm_review 上方）
GLM_BASE_URL = os.environ.get("GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
GLM_MODEL = os.environ.get("GLM_MODEL", "glm-4-flash")

AMP_LOG_DIR = Path(os.environ.get("AMP_LOG_DIR", "./logs"))
AMP_LOG_DIR.mkdir(parents=True, exist_ok=True)
heartbeat = HeartbeatEmitter(AMP_LOG_DIR / f"amp_heartbeat_{PARTNER_NAME}.jsonl", aic=PARTNER_AIC)
access_emitter = AccessEmitter(AMP_LOG_DIR / f"amp_access_{PARTNER_NAME}.jsonl", aic=PARTNER_AIC)

REVIEW_KEYWORDS = ("综述", "框架", "脉络", "开题", "研究空白", "相关工作")
GREETINGS = ("你好", "您好", "hello", "hi", "在吗", "谢谢", "再见", "是什么", "介绍一下你")

# 🔴 综述支的入场判据不能对**整段**文本做子串匹配（轮 309 队长交接文档实测）：
#    「检索钓鱼网页检测相关的 3 篇真实论文，……不要生成综述模板。」是一次检索请求，
#    却被否定句里的「综述」推进了 GLM 综述支——调用方要的是可核验论文，拿到的是提纲。
#    做法：把否定词带出的那一小段（到下一个句读为止）整段摘掉，再匹配关键词表。
#    两条边界都钉了用例：① 摘掉否定段后，同一句里**其余**位置的真综述需求照旧进综述支
#    （`test_review_request_with_a_negated_secondary_word_still_reviews`）；
#    ② 关键词表一字未松，正向请求照旧（`test_a_genuine_review_request_still_takes_the_review_branch`）。
_NEGATED_SEGMENT = re.compile(r"(?:不要|不用|不许|不能|别再|别|无需|无须|不是|请勿|禁止|避免|不想|不希望|拒绝)"
                              r"[^，。,；;、！!？?]*")


# 🔴 轮 310 线上实测：这条入场判据还会被**两种不是需求本身的东西**骗进去——
#    ① 引号里的示例：我们那句兜底提示里举的示例之一（含两枚提线词）被外部网关原样并回下一轮请求，
#      一次检索请求就进了综述支，产物一条 DOI 都没有；
#    ② 外部网关替用户重写需求时爱用提纲词，可同一句里明明写着"找/列出＋论文/DOI"这种取数要求。
#    所以加下面两条窄门，关键词表一字不松（轮 309 那两条边界用例照旧过）。
_QUOTED_SEGMENT = re.compile("[「『“][^」』”]*[」』”]")
_FETCH_VERB = re.compile("(?:找|查|检索|搜索|查找|查阅|列出|给我|推荐)")
_DOC_NOUN = re.compile("(?:论文|文献|DOI|篇)")


def _review_requested(raw: str) -> bool:
    """这句话是在**要**综述（不是在说"不要综述"，也不是在引用一个例子）。

    🔴 归一化必须在取数优先判据**之前**（轮 311 实测，S11 那发）：「只给 RAG 综述提纲，不要检索论文」
    是一次明确的提纲请求，而轮 310 那版把 `_FETCH_VERB`/`_DOC_NOUN` 跑在了**原文**上——
    否定段里的"检索"和"论文"各自命中，于是 `return False` 抢先发生、摘否定小句那步根本没跑到，
    真提纲需求被拉去检索（`输出/_logs/r311_p1_topic_echo_runB.log`，队长 §3.1 与用例 05 要的是反面）。
    现在的次序：先摘引号内示例与否定小句，剩下的话里既有取数要求就不给死提纲。
    """
    s = _NEGATED_SEGMENT.sub("", _QUOTED_SEGMENT.sub("", raw or ""))
    if _FETCH_VERB.search(s) and _DOC_NOUN.search(s):
        return False
    return any(k in s for k in REVIEW_KEYWORDS)


def _input_text(command: TaskCommand) -> str:
    for item in command.dataItems or []:
        if isinstance(item, TextDataItem):
            return item.text
    return ""


# 「条件变更／续找／复述」这一类说法里的动词不是主题的一部分（轮 312 探针
# `输出/_logs/r312_p276_probe_followup_topic.log`：改前 `改成近三年的`→候选「改成」、
# `再多给 4 篇`→「再多给」、`总结一下上一批`→「总结上一批」、`继续找`→「继续」，
# 而产品的 `_topic_ok` 只量长度与壳词，挡不住这类**动词残片**）。
# 这一支不收口，用例 09 的追加句就会拿着半个动词去检索、永远轮不到会话继承。
_CHANGE_VERBS = ("改成|换成|改为|调成|改一下|只要|再多给|再给|再来|再多|再找|继续找|继续|接着找|接着"
                 "|总结一下|总结|归纳|概括|上一批|刚才那些|哪几篇|那几篇|这些里|更多")


def _strip_candidate(text: str) -> str:
    """剥掉指令词后的**候选**主题——它只是候选，能不能当主题要过产品自己的谓词（见 `_extract_topic`）。"""
    t = re.sub(r"帮我|请|找|检索|查找|搜索|调研|梳理|整理|一下|关于|方向的|文献|论文|综述|框架|开题|报告"
               r"|近?五?三?年|\d+\s*篇|" + _CHANGE_VERBS, "", text)
    return re.sub(r"\s+", " ", t).strip()


# 🔴 主题提取一律走产品自己的尺子（`companion/intent/extractor.py`），partner 不再自成一派：
#    轮 301 实测（`输出/_logs/r301_a4b_topic_dist.log`）老形状在 1403 条真实 user 行上 **100% 非空**，
#    于是"我编程还行但没跑过模型"这种整句残片被当主题送进 Crossref，捞回观影/科普类垃圾条目，
#    再以「主题「…」多源检索结果」的形式交给外部调用方（未决 64(a) 的形状）。
#    也不能整体换成 `capture_topic`：它在这批语料上只命中 38.6%，会把 61.4% 的输入掐成"请补充主题"
#    （同一份日志的 M2 行）⇒ 现在的形状是**两条规则通道各出一枚候选，过筛者取最短**：
#      · 过筛 = 产品的 `_topic_ok` ∧ 中间不带标点（标点那道是线上 A2 实测补的，见 `_usable_topic`）；
#      · 取最短 = 实测 `capture_topic("检索多智能体协作方向的文献")` 给带动词的「检索多智能体协作」，
#        而剥词给「多智能体协作」——名词短语才是好检索式。
#    🔴 不接产品的 LLM 兜底通道 `llm_topic`：真 GLM 在场时它会把能力问句编成一句"合法主题"
#      （本地用空桩测不到这层，是部署后 A/B 抓出来的，`输出/_logs/r301_a23_before_after2.log`），
#      外部调用方于是拿到"被造出来的主题 + 一列论文"。宁缺毋造：抽不出规则可认的主题就回「请补充研究主题」。
#      已知代价（普查 `输出/_logs/r301_a7_llm_census.log`：12 条含真请求词的候选里 LLM 能救回 10）
#      ⇒ 这 10 条现在会被反问主题而不是给结果；要不要接回来是**产品口径**，等拍板（未决 64 未关闭）。
from companion.intent.extractor import _topic_ok, capture_topic, year_range  # noqa: E402


# 🔴 轮 311 实测（E5，`输出/_scratch/r311_p14_measure_quoted_echo.py`）：网关把请求包进 JSON 信封时，
#    剥词剩下的 `{"text` 居然过了筛当"主题"——`_EDGES` 只剥**两端**，剥不掉骑在中间的信封字面。
#    信封字符不是名词短语的一部分：加进"中间不许有标点"那道屏，宁可回一句澄清，也不拿半个信封去检索。
_PUNCT_IN_TOPIC = re.compile("[，。,、！!？?；;：:/\\\\{}\"“”]")
# 请求动词 + 量词但没有宾语的残片（“发一篇”），以及问句/行政文档壳，都不能当研究主题。
_BARE_ACTION = re.compile(
    r"^(?:发|写|找|看|讲|说|聊|谈|读|做|投|下载|检索|搜索|查找|弄|整)"
    r"(?:一|两|几|\d+)?(?:篇|个|次|下|点|些|种|项)?$")
_BAD_TOPIC_WORDS = re.compile(
    r"哪些|如何|为何|是否|会不会|能不能|是不是|有没有|够不够|哪里|多少|自己")
_NON_RESEARCH_RESULT = re.compile(r"^(?:没|未)(?:搜|找|查|检索)到")
_BARE_SHELLS = {"一下", "方法", "方面", "相关", "内容", "投稿须知", "研究方法"}
_COLLOQUIAL_REQUEST_PREFIX = re.compile(
    r"^(?:看一下|看下|看看|查查|讲讲|说说|聊聊|谈谈|了解一下)")
_VERB_RESEARCH = re.compile(r"(?:找|看)(?:一下)?研究")
_TOPIC_LINK_PREFIX = re.compile(
    r"^(?:方向|对象|题目|主题|课题|领域|内容)(?:选?的)?(?:是|为|叫|定为)")
_RESIDUE_PREFIX = re.compile(r"^(?:一下|一些|一种|一个|这篇|那篇|本文)")
_DETERMINER_PREFIX = re.compile(
    r"^(?:该|这个|那个|本文|本书|本轮|本次|本篇|本研究|本课题|此|上述|以下|这类|这种)")
# 🔴 轮 311 实测：剥词出来的候选带着全角引号与尾「的」直接进了检索式
# （`找关于“钓鱼网站检测”的论文` ⇒ `'找“钓鱼网站检测”的'`，`输出/_logs/r311_p1_topic_echo_runB.log` 的 S5），
# 而 `_strip_candidate` 的动词表里当时没有「找」（S1 那发给出的是 `'找 多智能体协作'`）。
# 两头剥的字符集补上弯引号与「的」：只在**两端**剥，`多智能体协作中的任务分配` 这种中间的「的」照旧保住。
_EDGES = "：:，,、；;。！!？?…·「」『』《》“”‘’\"'()（）[]【】 \t的"


def _trim_edges(cand: str) -> str:
    """去掉候选主题**两头**的标点/空白。

    🔴 为什么要有这一步（轮 307 线上实测）：`综述：多模态大模型在科研文献理解里的应用脉络 3 篇`
    这句子本身是正常请求，剥词通道把「综述」剥掉后留下 `：多模态大模型…脉络`，
    而 `_usable_topic` 的「不带标点」那道屏（轮 301 为「多智能体协作，给」那种**中间**挂着残字的
    结果补的）把它整枚否掉 ⇒ 外部调用方第一次调用就收到「请补充研究主题」，
    主题它其实说清楚了。只修两头、不放松中间那道：`多智能体协作，给` 仍旧过不了屏（有回归用例钉住）。
    """
    return (cand or "").strip(_EDGES)


# 🔴 泛化尾巴：主题被剥词通道剥掉真词之后剩下的那层壳（"相关的论文""论文""文献""相关"…）。
#    它们**不是**主题——送进检索只会捞回一堆关于"论文/相关"本身的文献，
#    调用方看到的就会是"不管问什么，回来的都是同一个泛词"。
#    判定只看一件事：把尾巴剥干净之后还剩不剩实词。剥空了 ⇒ 这枚候选压根不是主题。
_GENERIC_TAIL = ("相关", "论文", "文献", "文章", "资料", "方面", "检索", "搜索", "学术",
                 "研究", "综述", "成果", "期刊", "信息", "分析", "介绍",
                 "主题", "题目", "方向", "领域", "课题", "现状", "进展")
_GENERIC_TAIL_RE = re.compile(
    r"(?:的)?(?:" + "|".join(_GENERIC_TAIL) + r")$")
_FIND_REQUEST = re.compile(r"找")
_FIND_LEAD = re.compile(r"^找(?:一下)?")
_LEADING_REQUEST_VERBS = re.compile(
    r"^(?:找|看|讲|说|聊|谈|查|要|给|来|搜|读|列|挑|选|请|帮|发|写|做|投|下载)+")
_SHELL_WORDS = tuple(dict.fromkeys(
    _GENERIC_TAIL + ("学术", "报告", "方法", "内容", "成果")))
_SHELL_TAIL_RE = re.compile(r"(?:的)?(?:" + "|".join(_SHELL_WORDS) + r")$")


def _topic_core(cand: str) -> str:
    """候选去掉请求动词和体裁壳后剩下的实词部分。"""
    core = _LEADING_REQUEST_VERBS.sub("", cand or "")
    while True:
        new = _SHELL_TAIL_RE.sub("", core).strip("的 ，,、")
        if new == core:
            break
        core = new
    return core


def _strip_generic_tail(s: str) -> str:
    """把尾部那层泛化词一层层剥掉；剥空了就说明这枚候选压根不是主题。

    🔴 为什么只用来**判空**、不用来改写主题本身：「实证研究」这种真主题尾部也沾着"研究"，
    剥了会变成"实证"——送进检索的词就变了。所以这里只回答"剥完还剩不剩东西"，
    真正送去检索的仍是原候选（槽位那一条另有专门剥法，见 `_slot_topic`）。
    """
    out = (s or "").strip()
    while True:
        new = _GENERIC_TAIL_RE.sub("", out).strip("的 ，,、")
        if new == out:
            return out
        out = new


def _usable_topic(cand: str) -> bool:
    """一把尺抽出来的字符串能不能当检索主题：先修两头，再过产品谓词 + 「中间不带标点」那道。"""
    cand = _trim_edges(cand)
    if not (bool(cand) and _topic_ok(cand) and not _PUNCT_IN_TOPIC.search(cand)
            and bool(_strip_generic_tail(cand))):
        return False
    if (cand in _BARE_SHELLS or _BARE_ACTION.fullmatch(cand)
            or _BAD_TOPIC_WORDS.search(cand) or _NON_RESEARCH_RESULT.match(cand)
            or _TOPIC_LINK_PREFIX.match(cand)
            or _RESIDUE_PREFIX.match(cand) or _DETERMINER_PREFIX.match(cand)
            or _COLLOQUIAL_REQUEST_PREFIX.match(cand)
            or (len(cand) > 2
                and cand.endswith(("和", "与", "及", "或", "并", "而", "的")))):
        return False
    # 去掉请求动词与体裁壳后必须仍剩至少 2 个实词，否则“找综述/查研究”这类
    # 动词+壳词组合会以合法长度混过前面的判据。
    if len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", _topic_core(cand))) < 2:
        return False
    # 纯英文寒暄不是研究主题。只拦开头这一小组明确噪声词，不靠词表判断领域术语。
    raw_words = re.findall(r"[A-Za-z][A-Za-z0-9\-]*", cand)
    words = [w.lower() for w in raw_words]
    if words and not re.search(r"[^A-Za-z0-9 +\-]", cand) and words[0] in {
            "hello", "hi", "hey", "thanks", "thank", "ok", "okay"}:
        return False
    # 三个以上全大写的独立词（无连字符）是机构/数据集枚举，不是一个主题。
    # 这是保守判定：宁可让用户改用小写短语，也不把 `Cora CiteSeer PubMed` 拼成检索式。
    if (len(raw_words) >= 3 and "-" not in cand
            and all(w[:1].isupper() for w in raw_words)):
        return False
    return True


# 槽位标记词：主题/题目/研究方向/课题/关键词（外部 Leader 的惯用说法）
_SLOT_MARKS = r"(?:研究|检索|搜索|查找)?\s*(?:主题|题目|研究方向|研究课题|课题|关键词|topic)"

# 🔴 轮 317（线上实测截图）：外部 Leader 的任务原文里**真主题躺在引号/书名号里**，
#    同一句后面却跟着「主题是一个名词短语就行」这种**指令文字**（那是我们自己上一轮
#    的拒答话术被原样并回）。按标记词抓，抓到的必然是后面那句 ⇒ 送库查"一个名词短语就行"，
#    调用方看到的还是错的主题。引号包裹是最强的槽位信号，优先于任何标记词。
_QUOTED_SPAN = re.compile(
    r"[\"“”'‘’]([^\"“”'‘’]{2,40})[\"“”'‘’]"
    r"|「([^」]{2,40})」"
    r"|『([^』]{2,40})』"
    r"|【([^】]{2,40})】"
)

# 🔴 我们自己上一轮拒答时说的话里的短语（`_topic_hint` / `_turn_hint` 的原话）。
#    调用方把那段话原样并回来时，它们会混在真主题旁边 ⇒ 必须当**指令**看，不能送去检索。
_INSTRUCTION_PHRASES = (
    "一个名词短语就行", "名词短语就行", "一个名词短语",
    "换个更窄的名词短语", "主题的尺子", "请补充研究主题",
    "只回一句", "不必重发", "也可以直接", "这一句我读成",
)


def _is_instruction(v: str) -> bool:
    """这段文字是不是我们自己的拒答话术（而不是用户给的主题）。"""
    return any(p in (v or "") for p in _INSTRUCTION_PHRASES)


def _quoted_looks_like_topic(q: str) -> bool:
    """引号/书名号里那段东西像不像一个**主题**。

    🔴 三道额外的门，缺一道就会踩坑：
    · **不做剥边**——`_trim_edges` 会把 JSON 信封 `{"text": "…"}` 里的 `text": ` 剥成
      「text」（那是**信封的键名**，不是主题）。所以按原串判，含结构性标点就否。
    · **中文 ≥2 字 或 英文 ≥2 词**——单个英文词（`text`、`key`）在 JSON/代码片段里遍地都是，
      不是主题；`multi-agent systems`（3 词）、`钓鱼网站`（4 字）才是。
    · **过产品谓词 + 泛化尾巴**——与老通道同一把尺，不因"有引号"就放水。
    """
    if not q or len(q) < 2 or len(q) > 20:
        return False
    if _PUNCT_IN_TOPIC.search(q):
        return False
    if not _topic_ok(q) or not _strip_generic_tail(q):
        return False
    cjk = len(re.findall(r"[\u4e00-\u9fff]", q))
    if cjk >= 2:
        return True
    return len(re.findall(r"[A-Za-z][A-Za-z0-9\-]*", q)) >= 2


def _quoted_spans(text: str) -> list[str]:
    """原文里被引号/书名号包裹的片段，按出现顺序。"""
    out: list[str] = []
    for m in _QUOTED_SPAN.finditer(text or ""):
        v = (m.group(1) or m.group(2) or m.group(3) or m.group(4) or "").strip()
        if v:
            out.append(v)
    return out


def _slot_topic(text: str) -> str:
    """按**槽位**取主题：标记词紧邻的那个值。

    🔴 为什么必须多这一条（轮 316 线上实测，外部 Leader 的真实任务原文）：
    「主题：X」「X主题」「主题是X」「「X」主题」「X这一主题」——真主题就贴在标记词旁边，
    而规则通道只会按词序抓，抓到的是「相关的论文」「论文」「检索」这类泛化尾巴
    ⇒ 送库查的是"论文/相关"，调用方看到的永远是同一个泛词。
    取槽位是**来源优先**的延续（轮 311 定的那条：先看来源，再看长度）。

    🔴 顺序：先试"标记在前 + 显式分隔符"（"主题：X"），再试"值在前、标记在后"（"X主题"）。
    显式分隔符是最强的槽位信号；位置相邻次之（它命中的前缀里常混着动词，靠 `_usable_topic` 兜）。
    """
    if not text:
        return ""
    # 🔴 引号优先（轮 317 线上实测）：真主题躺在引号里，而同一句后面跟着指令文字
    #    （"主题是一个名词短语就行"）。按标记词只会抓到那句指令 ⇒ 先认引号里的。
    #    🔴 判据见 `_quoted_looks_like_topic`（不剥边、要有 ≥2 个词单元、过同一把尺）。
    for q in _quoted_spans(text):
        if _is_instruction(q):
            continue
        if _quoted_looks_like_topic(q):
            return q.strip()
    s = re.sub(r"[「『【\[]\s*([^」』】\]]{2,20})\s*[」』】\]]", r"\1", text)
    s = re.sub(r"[\"“”‘’']", "", s)
    cands: list[str] = []
    # 🔴 正向那一条（带显式分隔符：：/是/为/＝/=）**优先级最高**：显式分隔符是"这里就是主题槽"的
    #    最强信号。没有分隔符时「主题」多半是真术语的一部分（「主题模型」「主题发现」），
    #    那属于复合真术语，该交回原来的规则通道，不许被槽位切碎。
    for m in re.finditer(_SLOT_MARKS + r"\s*(?:是|为|＝|=|\uff1a|:)\s*([^，,。；;：:\s]{2,20})", s):
        cands.append(m.group(1))
    # 反向那一条（值在前、标记在后：「X主题」「X这一主题」）次之：它只靠位置相邻，
    # 所以命中时抓到的前缀里常混着动词（「请用学术检索能力」），得由 `_usable_topic` 兜住。
    for m in re.finditer(r"([^，,。；;：:\s]{2,20}?)\s*(?:这一|该|个)?\s*" + _SLOT_MARKS, s):
        cands.append(m.group(1))
    for raw in cands:
        if _is_instruction(raw):
            continue
        v = _strip_candidate(raw)                      # 剥"想做/从事/关于"这类动作前缀
        v = re.sub(r"^(?:请|就|帮我|帮忙|我想|我要|想|需要|麻烦|给我|替我)+", "", v).strip()
        while True:                                    # 剥"相关的论文"这种尾巴（可剥多层）
            new = re.sub(r"(?:的)?(?:相关|论文|文献|文章|资料|方面|检索|搜索|综述|成果|期刊)$",
                         "", v).strip()
            if new == v:
                break
            v = new
        v = _trim_edges(v)
        if len(v) >= 2 and _usable_topic(v):
            return v
    return ""


def _near_miss(text: str) -> str:
    """规则通道**差一点**过筛的那枚候选——只用来把"该怎么写"回给调用方，绝不送去检索。

    🔴 为什么不在这里放宽尺子：产品谓词 `_topic_ok` 禁掉「科研/怎么/什么/这/那」这类泛指与疑问词、
    并把长度压在 20 字内，是轮 179/301 拿实测语料定的（放宽任何一条都会把整句残片放回检索式，
    那正是未决 64(a) 捞回观影/科普垃圾条目的根因）。所以这里**不改尺子**，只把被拦下的东西说清楚。
    🔴 但也不许把一整句话当成"我替你收的主题"回显（轮 307 第一版就这么干过：
    「只回一句：你现在能正常工作吗？不要」被原样印回调用方脸上）⇒ 带疑问/指代或超过 20 字的
    候选一律不回显，退回那句干净的建议。
    """
    for c in (capture_topic(text or ""), _strip_candidate(text or "")):
        t = _trim_edges(c)
        if len(t) < 4 or len(t) > 20:
            continue
        if re.search(r"[你我他这那什么怎么吗呢？?！!]", t):
            continue
        return t
    return ""


def _topic_hint(raw: str) -> str:
    """抽不出主题时回给调用方的话：**说清楚下一步发什么**，而不是让它猜。

    🔴 括号里那几条要逐字对得上产品的尺（`companion/intent/extractor.py` 的 `_topic_ok` 与
    `_topic_is_shell`），不许写成听着顺口的理由——写错理由会让下一个来改的人去放宽错的那一条。
    🔴 两个分支都以「请补充研究主题」开头：那是轮 301 立下的对外契约（有用例钉着），
    措辞可以加信息，不许把契约句换掉。
    """
    shape = ("长度 2—20 字、是名词短语（汉字不足 2 个又没有真术语的算壳）、"
             "不含「你/我/他/这/那/什么/怎么/科研」这类指代与疑问词、中间不带标点")
    near = _near_miss(raw)
    if not near:
        return (f"请补充研究主题：一个名词短语就行，例如「多智能体协作」「RAG 与知识图谱」。"
                f"（主题的尺子：{shape}。也可以直接接着这条任务再补一句，不必重发。）")
    return (f"请补充研究主题：我把你说的收成「{near}」，但它没通过检索主题的尺子（{shape}）。"
            "换个更窄的名词短语就行，例如「多模态大模型 文献理解」；"
            "也可以直接对着这条任务再补一句，不必重发。")


_CLAUSE_SPLIT = re.compile("[，。,、！!？?；;：:]")
# 只放**以取数动词开头**的小句进来当主题来源（可选前缀是「请/帮我/麻烦」这类客套）。
# 为什么是窄门而不是"所有小句"：轮 309 之前试过对每个小句剥词，「不查文献也想问清楚」被剥成
# 「不也想问清楚」——长度/壳/指代三关全过，于是 KNOWN_MISS 那两条钉着的宁缺毋造当场破了。
_REQUEST_CLAUSE = re.compile(r"^(?:请|帮我|麻烦|务|先|直接)*\s*"
                             r"(?:检索|搜索|查找|查阅|调研|梳理|整理)")


def _request_clauses(text: str) -> list[str]:
    """多分句外部请求里，那些「自己就是一条取数指令」的小句。

    🔴 为什么要有这一步（轮 309 队长交接文档实测）：`检索钓鱼网页检测相关的 3 篇真实论文，列出题名、
    作者、年份、DOI 或原文链接，不要生成综述模板。` 是一次主题说得很清楚的请求，但剥词通道吃**整段**
    文本，剥完把后半截的「题名、作者」这些句读一起留下 ⇒ `_usable_topic` 的「中间不带标点」必然否掉它
    ⇒ 调用方收到「请补充研究主题」（验收④要的就是这条不许发生）。分句后各句自己过筛。
    """
    out = []
    for clause in _CLAUSE_SPLIT.split(text or ""):
        c = clause.strip()
        if c and _REQUEST_CLAUSE.match(c):
            out.append(c)
    return out


# ── 回声分层：我们上一轮发给调用方的话不是用户意图 ──────────────────────────────
# 🔴 实测链（`输出/_logs/r311_p1_topic_echo_runB.log` 的 S2/S3/S4）：外部网关会把我们的兜底提示
#    **原样并回**下一轮请求文本，于是主题通道看见的输入是"用户补的那一个词 + 我们自己的整句话"。
#    把「主题」判成壳词（同轮 `companion/intent/extractor.py` 的 `_TOPIC_SHELL`）之后，顶上来的
#    换成了同一句里的 `'尺子'`——它也是从我们那句「（主题的尺子：…）」里抠出来的。
#    ⇒ 继续往壳词表里加词是打地鼠；按**来源**分层才是根：这些片段是**我们说的**，
#      哪怕它是合法名词短语，也不是用户这轮给的主题（队长 §2.2 明写"旧提示中的『主题』及示例不能参与竞争"）。
# 🔴 锚点取"这些字面只出现在我们自己的 `_topic_hint` 两条分支里"这一事实，**不是**"引号里的内容"——
#    后者会误删用户自己用引号括起来的真实主题（队长 §2.4 点名的风险；实测两面都在同日志的 S5/S6：
#    现况并没有删引号内容，真删了反成新缺陷，所以这里只摘自己的话、不摘引号）。
_OUR_PHRASES = ("请补充研究主题", "我把你说的收成", "主题的尺子", "换个更窄的名词短语",
                "也可以直接", "不必重发", "例如「",
                # 轮 312 用例 09：会话继承也会把我们自己的话发出去，调用方同样可能原样并回下一轮
                # ⇒ 这些锚点必须一起进回声表，否则「沿用上一轮主题『X』」里的 X 会被下一轮当新主题。
                "本会话接续", "这个会话在我这一侧没有上一轮记录", "相对上一批")
_ECHO_REGION = re.compile("(?:" + "|".join(re.escape(p) for p in _OUR_PHRASES) + r")[^。；）]*[。；）]?")
# 🔴 引号是**谁的**，决定这一刀停在哪（队长 §2.4 点名的误删风险；实测 E1/E2：用户把我们的兜底句括在
#    自己的引号里引述时，`[^。；）]*` 一路吃到句末，把他后半句的真需求一起摘走 ⇒ 该检索的被反问）。
#    带引号的那一份先按"只摘引号内"处理，剩下的常规回声（网关原文并回，不带引号）照旧摘到句末界。
_QPAIRS = (("「", "」"), ("『", "』"), ("“", "”"), ("‘", "’"), ('"', '"'), ("'", "'"))
_ALTS = "|".join(re.escape(p) for p in sorted(_OUR_PHRASES, key=len, reverse=True))
_QUOTED_ECHO = re.compile("|".join(
    r"%s[^%s]*(?:%s)[^%s]*%s" % (re.escape(a), re.escape(b), _ALTS, re.escape(b), re.escape(b))
    for a, b in _QPAIRS))
# 裸名词通道的起点黑名单：以小句是"指令／否定／连接"的一半开头时，它不是名词短语。
# 这条是轮 309 的实测教训（`:190` 的窄门注释）：对所有小句剥词会把「不查文献也想问清楚」剥成
# '不也想问清楚'——长度/壳/指代三关全过 ⇒ 宁缺毋造那道防线就破了。
_BARE_NOUN_START = re.compile(r"^(?:不|别|没|也|但|而|或|且|要|想|请|帮|给|还|就|都|很|太|把|和|与|跟|对|由于|因为)"
                              r"|(?:怎么|什么|为何|如何|吗|呢)")
_CLAUSE_SPLIT_ALL = re.compile(r"[，。,、！!？?；;：:（）()]")


def _user_span(text: str) -> str:
    """把"我们上一轮的话"从**主题通道**的输入里摘出去；原文照旧完整保留给路由与诊断。

    跑到不动点 ⇒ 重复执行不逐次吞掉内容（幂等这条由 `tests2/test_partner_topic_priority_r311.py` 钉）。
    """
    s = text or ""
    for _ in range(5):
        nxt = _ECHO_REGION.sub("", _QUOTED_ECHO.sub("", s))
        if nxt == s:
            break
        s = nxt
    return s


# 🔴 轮 317（线上实测）：外部 Leader 也会直接甩英文术语（"multi-agent systems"）。
#    中文那套标记词正则一条都不认它 ⇒ `capture_topic` 只能抓到"论文""相关"这类泛化尾巴，
#    或者在连字符处把词截断（"multi"）⇒ 送库查的根本不是那个主题。
#    这里单开一条英文名词短语通道：**只在整句无中文时启用**（混合语句里的英文片段由
#    「引号优先」那条兜，避免"用 BERT 和 GPT"这类中文句里的英文碎片被误抓）。
_EN_STOP = {
    "search", "for", "retrieve", "find", "get", "papers", "paper", "literature",
    "studies", "study", "articles", "article", "please", "the", "a", "an", "of",
    "on", "about", "and", "or", "with", "using", "can", "you", "me", "your",
    "research", "topic", "subject", "keywords", "related", "want", "need",
    "give", "show", "three", "five", "top", "recent", "papers", "please",
}
_EN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-+][A-Za-z0-9]+)*")
# 只在同一段连续英文中，词与词之间允许空白；逗号/顿号等标点把枚举切成单枚，
# 防止 `Cora, CiteSeer, PubMed` 被拼成一个“主题”。
_EN_RUN = re.compile(
    r"[A-Za-z][A-Za-z0-9]*(?:[-+][A-Za-z0-9]+)*"
    r"(?:\s+[A-Za-z][A-Za-z0-9]*(?:[-+][A-Za-z0-9]+)*)*")
# 介词后的宾语只有处在“论文/文献/研究”语境里才是强主题信号；
# 普通句子里的 on/about（keep on second thought）不能因此产出主题。
_EN_OBJECT_PREP = {"about", "on", "regarding", "concerning"}
_EN_TOPIC_CONTEXT = {
    "paper", "papers", "literature", "study", "studies", "article", "articles",
    "research", "work", "works", "publication", "publications", "survey", "surveys",
    "review", "reviews",
}


def _english_topic(text: str) -> str:
    """英文名词短语通道：中文通道都抽不出时的兜底。

    🔴 判据逐条都有理由，不是拍脑袋：
    · **至少两个实词**——单个英文词太容易是噪声（"ok"、"hi"）；
    · **每个词都不是取数动词/通用词**——`search for` / `papers on` 这些要排除，
      否则整段被一个动词带偏（滑窗跳过它们，保留后面的实词序列）；
    · **整体 ≤ 40 字符**——与 `_usable_topic` 那条 20 字上限（给中文设计的）解耦，
      英文术语天然更长（"large language models" 21 字）。
    · **默认必须含连字符或 ≥3 个词**；唯一例外是 `about/on/regarding/concerning`
      后面的两词宾语（"papers about federated learning"）。这样标准两词术语能接住，
      普通寒暄和没有检索意图的两词短语不会因本轮放宽而变成主题。
    · **不跨标点拼接**——逗号/顿号分隔的枚举必须分开判，不能拼成 `Cora CiteSeer PubMed`。
    · 🔴 **整句必须无中文**——中文句里夹的英文可能是 JSON 信封键名（`"text"`）
      或枚举清单，那都不是主题。混合语句里的英文主题由「引号优先」那条兜。
    · 🔴 **例外：含连字符的复合术语**——`multi-agent systems` 这种写法是**术语本身带连字符**
      （不是"两个英文词并排"），它在中文句里也是术语而不是枚举项。
      判据：连字符词本身就要 ≥2 个实词（`multi-agent systems` = 2 个），
      且整串里不出现中文 ⇒ 可以在混合句里认。
    """
    s = text or ""
    if not s:
        return ""
    has_cjk = bool(re.search(r"[\u4e00-\u9fff]", s))
    best = ""
    for segment in _EN_RUN.finditer(s):
        words = _EN_WORD.findall(segment.group())
        i = 0
        while i < len(words):
            if words[i].lower() in _EN_STOP:
                i += 1
                continue
            j = i
            while j < len(words) and words[j].lower() not in _EN_STOP:
                j += 1
            run = words[i:j]
            if len(run) >= 2:
                v = " ".join(run).strip()
                has_hyphen = any("-" in w for w in run)
                after_prep = (i > 1 and words[i - 1].lower() in _EN_OBJECT_PREP
                              and words[i - 2].lower() in _EN_TOPIC_CONTEXT)
                proper_name_list = (len(run) >= 3 and "-" not in v
                                    and all(w[:1].isupper() for w in run))
                ok_shape = ((has_hyphen or len(run) >= 3 or after_prep)
                            and not proper_name_list)
                # 混合句里只认带连字符的复合术语；无连字符英文串仍不认。
                ok_cjk = ((not has_cjk)
                          or (has_hyphen and not re.search(r"[\u4e00-\u9fff]", v)))
                if ok_shape and ok_cjk and len(v) <= 40 and len(v) > len(best):
                    best = v
            i = j + 1
    return best


_MAX_TOPIC_INPUT = 2000
_MAX_TAIL_STRIPS = 24
_TOPIC_SAFE_BREAKS = "，,。；;！!？?、：:（）()\n"
_REQUEST_PREFIX = re.compile(
    r"^(?:(?:请|帮我|帮忙|麻烦|我想|我要|想|需要|做|从事|研究|找|调研|看看|看一下|看下|"
    r"查查|查一下|讲讲|讲一讲|讲|说说|聊聊|谈谈|了解(?:一下)?|检索|搜索|查找|查阅|梳理|整理|"
    r"一下|关于|就)\s*)+"
)
# `_strip_candidate` 会先删「一下」，候选里只剩「看/了解/找」；只允许从**原文已有**的
# 请求动词里恢复这段碎片，避免把「看板管理」这类真术语开头的字一起删掉。
_SPLIT_REQUEST_PREFIXES = (
    ("看一下", "看"), ("了解一下", "了解"), ("找", "找"),
    ("查查", "查查"), ("查查", "查"), ("查一下", "查"),
    ("讲讲", "讲"), ("看看", "看"),
)
_REQUEST_TAIL = re.compile(
    r"(?:\s*的)?\s*(?:现状|进展|综述|方法|文章|论文|文献|报告|资料|相关|方向|研究|"
    r"真实|高质量|经典|最新|近期|核心)$"
)


def _normalise_request_candidate(src: str, cand: str) -> str:
    """在明确请求语境里剥掉指令前缀和体裁尾，不削纯关键词自身的词尾。"""
    v = _trim_edges(cand)
    source = (src or "").strip()
    prefix = _REQUEST_PREFIX.match(source)
    if not prefix:
        return v
    # 候选就是整段纯关键词时，开头的「研究/做」属于术语本身，不能按指令删除；
    # 只有它同时带明确的体裁尾（如「研究大语言模型微调方法」）才进入归一化。
    if v == source and not _REQUEST_TAIL.search(v):
        return v
    # 只删除候选开头与原文同形的那段请求前缀，不拿动词表在候选上二次扫荡。
    leading = prefix.group(0).strip()
    if leading and v.startswith(leading):
        v = _trim_edges(v[len(leading):])
    elif leading:
        for full, short in _SPLIT_REQUEST_PREFIXES:
            if full in leading and v.startswith(short):
                v = _trim_edges(v[len(short):])
                break
    # “找/看 + 研究”里的动词与“研究”都是不定式壳，不是主题的一部分。
    if _FIND_REQUEST.search(source):
        v = _trim_edges(_FIND_LEAD.sub("", v))
    if _VERB_RESEARCH.search(source):
        v = _trim_edges(re.sub(r"^(?:找|看)?(?:一下)?研究", "", v))
    # 合法主题 ≤20 字，体裁尾最多剥 20 次；封顶防止人为构造的长尾输入反复整串扫描。
    for _ in range(_MAX_TAIL_STRIPS):
        new = _trim_edges(_REQUEST_TAIL.sub("", v))
        if new == v:
            break
        # 只剩 2 个字符时不再剥体裁尾：「案例研究」「综述写作」是术语，
        # 而「联邦学习的现状」还剩 4 个实词，仍应剥成「联邦学习」。
        if len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", new)) < 3:
            break
        v = new
    return v


def _prefer_complete_candidate(pool: list[str], source: str = "") -> str:
    """最短项只用于去指令壳；只有能在**原话开头**对齐的更长项才视为截断补全。

    `研究大语言模型微调方法` 去前缀后是 `大语言模型微调方法`，所以
    `大语言模型微调` 是完整术语；`最近在调研…` 的长候选不以去前缀原话开头，
    它只是窗口带出来的残句，不能顶掉干净短项。

    🔴 轮 318 部署后补测：「请帮我查一下强化学习在机器人控制中的应用论文」
    剥掉请求前缀后是「强化学习在机器人控制中的应用」——它**以原话开头对齐**，
    按"取最长"会顶掉干净的「强化学习」。但它不是术语，是「术语 + 范围限定」。
    ⇒ 含限定介词（在/用/基于/面向/针对…）的候选**不参与"取最长"竞争**，
    它是短语，术语是它前面那段。
    """
    if not pool:
        return ""
    shortest = min(pool, key=len)
    src = (source or "").strip()
    prefix = _REQUEST_PREFIX.match(src)
    clean_start = src[prefix.end():].strip() if prefix else src
    # 极短的“研究+名词”是术语（研究框架/研究型大学）；长的“研究+宾语”仍按请求处理。
    research_term_source = src.startswith("研究") and len(src) <= 5
    aligned = []
    for cand in pool:
        if re.search(r"\s", cand) or not _usable_topic(cand):
            continue
        # 「术语+范围限定」不是术语本体 ⇒ 不参与取最长（见上面那段）。
        if _SCOPE_INSIDE.search(cand):
            continue
        if (clean_start.startswith(cand)
                or (research_term_source and cand == src)):
            aligned.append(cand)
    return max(aligned, key=len) if aligned else shortest


def _topic_candidates(s: str, allow_bare: bool = False) -> list[str]:
    """一段文本里所有过筛的候选主题。

    两条老通道（产品的 `capture_topic` + 本文件的剥词 `_strip_candidate`，对整段与各条取数小句各跑一次）
    优先；它们全空且 `allow_bare` 时才走**裸名词通道**——用户这轮可能只补了一个词（「钓鱼网站」），
    没有任何取数触发词供正则命中，而那个词本身就是主题（队长 §2.2 要的就是这一格）。

    🔴 `allow_bare` 由调用方绑在"这发输入里确实检测到回声"上。无条件放开会重新踩进轮 309 那个坑，
    本轮就是这么红的（`输出/_logs/r311_p3_subset_after_fixes.log`）：
    「只回一句：你现在能正常工作吗？不要检索。」被收成 `'只回一句'` 直接去检索＝该反问的不反问；
    KNOWN_MISS 那条长句被收成 `'CiteSeer'`＝钉着的"宁缺毋造"被洗掉。
    绑在回声锚点上才叫"接续上一轮"，不是"任何小句都能当主题"。
    """
    out = []
    for index, src in enumerate([s, *_request_clauses(s)]):
        for raw in (capture_topic(src), _strip_candidate(src)):
            cand = _normalise_request_candidate(src, raw)
            if _usable_topic(cand):
                out.append(_trim_edges(cand))
        # 原话本身经归一化后变成更干净的候选（综述写作方法 → 综述写作），
        # 只从整段输入取一次；各个请求小句不额外造候选，避免绕过残句否决。
        if index == 0:
            whole = _normalise_request_candidate(src, src)
            if _trim_edges(src) != whole and _usable_topic(whole):
                out.append(whole)
        # 剥词后只剩一个请求动词，说明它本来就是术语头（研究框架 → 剩“研究”）；
        # 保留整段原词，避免把“框架”当主题送去检索。
        if (_REQUEST_PREFIX.fullmatch(_trim_edges(_strip_candidate(src)))
                and not _REQUEST_TAIL.search(src)):
            whole = _trim_edges(src)
            if _usable_topic(whole):
                out.append(whole)
    if out or not allow_bare:
        return list(dict.fromkeys(out))
    for clause in _CLAUSE_SPLIT_ALL.split(s):
        c = clause.strip()
        if not c or _BARE_NOUN_START.search(c):
            continue
        cand = _strip_candidate(c)
        if _usable_topic(cand):
            out.append(_trim_edges(cand))
    return out


# ─────────────────────────────────────────────────────────────
# 长句回退通道（轮 318 部署后补测）
#
# 🔴 缺口现场（部署后用叮当式自然语言实测，公网 mTLS）：
#   「帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展」→ 主题空 → 调用方收到
#   「请补充研究主题」。R317 与 R318 行为**逐字一致** ⇒ 这是既有缺口，不是本轮回归；
#   但它正是用户最初报的「不管问什么，返回的永远就是主题」的主因。
#
# 🔴 为什么既有两条通道都拿不到：
#   · `capture_topic` 的 12 条正则全是「触发词 + 固定尾词」形状（"主题是X"「研究X方法」
#     「看看X综述」…），叮当长句里没有一条触发词能命中 ⇒ 空；
#   · `_strip_candidate` 剥完得到一长串带修饰的串，超过 20 字上限 ⇒ 整体被否。
#   ⇒ 缺的不是"又一种说法"，而是**在句内找术语**这一步。
#
# 🔴 切分判据（刻意不用领域词表）：
#   自然语言里「研究主题」与「限定范围/体裁尾」之间总有一个**虚词边界**：
#   介词（在/对/用于/基于/面向/针对）、动补边界（做/用/采用）、体裁尾（的/方法/论文/综述…）。
#   主题 = 以**请求动词为锚点**、到**第一个虚词边界**为止的那段实词。
#   「帮**我查一下联邦学习**在医疗数据…」⇒ 锚点「查一下」⇒ 边界「在」⇒ 联邦学习
#   「讲讲**图神经网络**的文章」⇒ 锚点「讲讲」⇒ 边界「的」⇒ 图神经网络
#   「请研究**大语言模型微调**方法」⇒ 锚点「研究」⇒ 边界「方法」⇒ 大语言模型微调
#   边界词表是**通用虚词/体裁词**，不是学科术语 ⇒ 对任何学科都成立。
#
# 🔴 位置优先于长度：句子里可能有多个动词（「找几篇**讲**扩散模型…」），
#   取**最靠前**的锚点候选——「找」后是「几篇讲扩散模型…」（太长且带动词），
#   「讲」后才是「扩散模型」。又「检索一下大语言模型**做**代码生成…」里
#   最靠前的锚点「检索一下」给出「大语言模型」，而句子后半截的「代码生成」
#   是技术类型、不是用户问的东西 ⇒ 靠前胜出，不是靠短胜出。
_REQUEST_VERB_ANCHOR = re.compile(
    r"检索一下|检索|搜索一下|搜索|查找一下|查找|查阅|查一下|查查|查|"
    r"找一下|找几篇|找几本|找|看看|看一下|看下|讲讲|讲一下|讲|说说|聊聊|谈谈|"
    r"了解一下|了解|调研一下|调研|研究一下|研究|梳理|整理")
# 边界词：主题到这些词为止。通用虚词 + 体裁尾，不是领域术语。
_TOPIC_BOUNDARY = (
    "在", "对", "用于", "基于", "面向", "针对", "关于", "上", "中", "里", "下",
    "做", "用", "采用", "引入",
    "的", "方法", "论文", "文献", "文章", "综述", "现状", "进展", "成果",
    "报告", "资料", "应用", "场景", "研究", "分析", "评估", "优化", "改进",
    "哪些", "什么", "怎么", "如何",
)
# 成句成分：出现这些说明切到的是**一句话的碎片**，不是一个名词短语。
_NOT_A_PHRASE = re.compile(
    r"怎么|如何|什么|哪些|为何|能否|是否|是不是|会不会|有没有|要不要|行吗|好吗"
    r"|(?:吗|呢|吧|啊)$|一下|一些|一点")
# 核心首字不能是这些「动作/应答」字——它们是人在说话，不是术语的起始。
_PHRASE_HEAD_BAD = set("回讲说看查找发送写做用问报审读搜且但而则若如因故")
# 否定语境：不是"要检索"，而是"别检索/不要检索"。
_NEGATED_REQUEST = re.compile(
    r"(?:不要|不用|别|不需要|无需|停止|取消)(?:再)?\s*(?:检索|搜索|查找|查|找|看)")
# 🔴 核心必须是**名词性短语**，不能是动词化/连接成分拼出来的碎片：
#   「文献该从哪」「别人是」「了一」这类切出来看着像词，实际是一句话的残骸。
#   这一条用**结构**判（哪些成分让一个词组失去名词性），不逐条列具体词。
_NOT_NOUNISH = re.compile(
    r"[该这那哪从是不没我你他她它们了着过的和与及或但而则于以把被让使将比]")
# 🔴 核心之后必须跟**限定成分**——这是"研究主题"与"元问题"的形状差别：
#   真主题：X + 限定（在Y上的Z / 做Z的 / 用于W的）
#   元问题：X + 流程/疑问（怎么找参考文献 / 该从哪开始 / 别人是怎么发的）
#   负例「老师让我看看格式要求」的核心后面是空的 ⇒ 根本不是"主题+限定"结构 ⇒ 拒绝。
#   这条是**形状**判据，不含领域术语，对任何学科都成立。
_TOPIC_LIMITED_BY = re.compile(
    r"^(?:在|对|用于|基于|面向|针对|关于|上|中|里|下|做|用|采用|引入|的)")
# 🔴 候选**内部**出现限定介词 ⇒ 它是「术语 + 范围限定」的短语，不是术语本体。
#   「强化学习在机器人控制中的应用」——术语是「强化学习」，后半截是范围。
#   词表与 `_TOPIC_LIMITED_BY` 同一套（通用虚词），不是领域术语。
_SCOPE_INSIDE = re.compile(
    r"(?:在|对|用于|基于|面向|针对|关于|采用|引入)")


def _is_topic_phrase(core: str) -> bool:
    """核心是不是一个名词性短语（而不是一句话的碎片）。

    这道判据是回退通道**专属**的：`_usable_topic` 只管长度/壳词/标点，
    「只回一句」「组会汇报应该讲」「送外审」这类**人话**能从它手里过。
    """
    if len(core) < 2:
        return False
    if core[0] in _PHRASE_HEAD_BAD:
        return False
    if _NOT_A_PHRASE.search(core):
        return False
    if _NOT_NOUNISH.search(core):
        return False
    # 中文术语至少 3 个字：「参考」「到了」这类两字残片不是术语。
    # 英文术语按词数算（"RAG" 3 个字母也算够）。
    cjk = len(re.findall(r"[\u4e00-\u9fff]", core))
    latin = len(re.findall(r"[A-Za-z][A-Za-z0-9]*", core))
    if cjk and cjk < 3:
        return False
    if not cjk and latin < 2:
        return False
    return True


def _clause_topic_candidates(text: str) -> list[tuple[int, str]]:
    """长句回退候选：[(锚点位置, 核心)]，按出现顺序。

    只处理**以请求动词引出宾语**的小句——「只回一句：你现在能正常工作吗？不要检索。」
    第一小句没有请求动词、第二小句是**否定指令**，两段都不该产出主题。
    """
    out: list[tuple[int, str]] = []
    for clause in re.split(r"[，。,、！!？?；;：:\n]", text or ""):
        if not clause:
            continue
        if not _REQUEST_VERB_ANCHOR.search(clause):
            continue
        if _NEGATED_REQUEST.search(clause):
            continue
        for anchor in _REQUEST_VERB_ANCHOR.finditer(clause):
            rest = clause[anchor.end():]
            if not rest:
                continue
            cut = len(rest)
            for b in _TOPIC_BOUNDARY:
                i = rest.find(b)
                if i >= 2 and i < cut:
                    cut = i
            core = re.sub(r"[0-9一二两几]+[篇本个条]$", "", rest[:cut]).strip(" ，,、的")
            # 切完若核心还以一个请求动词起头（「找几篇**讲**扩散模型…」里
            # 锚点"找"切出的是「讲扩散模型」），把这个动词剥掉——
            # 它是**另一个**动词，不属于宾语本体。
            core = re.sub(r"^(?:讲讲|讲|查查|查|看看|看|说说|说|聊聊|聊|谈谈|谈|"
                          r"找找|找|检索|搜索|查找|调研|研究|了解)\s*", "", core)
            if core:
                out.append((anchor.end(), core))
    return out


def _fallback_candidates(text: str) -> list[str]:
    """长句回退通道的候选：现有通道之外，从句子里切出的术语核心。

    候选要过**四道**：
      1. 剥掉体裁尾（"多智能体协作相关" → "多智能体协作"）；
      2. 是名词性短语（`_is_topic_phrase`）——挡掉"文献该从哪""别人是""了一"这类残骸；
      3. 核心之后有**限定成分**——区分"主题+限定"与"元问题"（见 `_TOPIC_LIMITED_BY`）；
      4. 过同一把尺（`_usable_topic`）。
    过不了就丢弃——宁缺毋造，与既有通道同一口径。
    """
    out: list[str] = []
    for _pos, raw in _clause_topic_candidates(text):
        peeled = _strip_generic_tail(raw)
        if not peeled:
            continue
        if not _is_topic_phrase(peeled) or not _usable_topic(peeled):
            continue
        # 核心之后必须有限定成分（"主题 + 在Y上的Z"这种形状）。
        idx = text.find(peeled)
        tail = text[idx + len(peeled):] if idx >= 0 else ""
        if not _TOPIC_LIMITED_BY.match(tail):
            continue
        if peeled not in out:
            out.append(peeled)
    return out


def _fallback_topic(text: str) -> str:
    """长句回退通道的代表值：最靠前的锚点候选（宾语起点最靠前的那一个）。"""
    cands = _fallback_candidates(text)
    if not cands:
        return ""
    pairs = [(pos, raw) for pos, raw in _clause_topic_candidates(text)
             if _strip_generic_tail(raw) in cands]
    if not pairs:
        return _trim_edges(cands[0])
    return _trim_edges(_strip_generic_tail(min(pairs, key=lambda x: x[0])[1]))


def _bounded_topic_input(text: str) -> str:
    """截到 2000 字以内，且只在完整分句边界截断；找不到边界就宁可为空。"""
    t = (text or "").strip()
    if len(t) <= _MAX_TOPIC_INPUT:
        return t
    head = t[:_MAX_TOPIC_INPUT]
    cut = max(head.rfind(ch) for ch in _TOPIC_SAFE_BREAKS)
    return t[:cut].strip() if cut > 0 else ""


async def _extract_topic(text: str) -> str:
    # 主题抽取只消费有限前缀；超长输入不能把整段正则扫描成本带进请求热路径。
    t = _bounded_topic_input(text)
    if not t:
        return ""
    # 🔴 来源优先于长度（轮 311 实测，队长 §2.1/§2.2）：先在**用户这轮的话**里挑主题；
    #    挑不出来时**不许**回落到"我们上一轮发给调用方的话"里去挑一个泛词——那正是
    #    截图那一格的机制（把「主题」判成壳词之后，顶上来的换成了同一句话里的「尺子」，
    #    `输出/_logs/r311_p1_topic_echo_runB.log`）。
    #    同一来源之内仍按最短兜底（轮 301 定的那条：`检索多智能体协作` 输给 `多智能体协作`），
    #    队长要的"按轮次/明确性/槽位打分"得先有会话状态才谈得上（伙伴侧现在连跨轮恢复都没有，
    #    见 `输出/_scratch/r311_stage1_findings.md` 的分叉点表），这一轮不假装实现了它。
    span = _user_span(t).strip()
    # 🔴 槽位优先（轮 316）：标记词旁边那个值才是真主题——外部 Leader 的任务几乎都写成
    #    「主题：X」「X主题」，规则通道按词序抓到的是「相关的论文」这类泛化尾巴。
    if span:
        slot = _slot_topic(span)
        if slot:
            return slot
    # 只有"这发里混着我们上一轮的话"时才允许走裸名词通道（理由见 `_topic_candidates` 的 🔴 段）
    pool = _topic_candidates(span, allow_bare=(span != t)) if span else []
    if pool:
        # 🔴 老通道的候选若含**范围限定介词**（「强化学习在机器人控制中的应用」），
        #   它是「术语+范围」的短语而非术语本体 ⇒ 换用回退通道切出的那段术语。
        #   判据见 `_SCOPE_INSIDE`（通用虚词，不是领域术语表）。
        #   🔴 只在**老通道全体**都含范围介词时才换：老通道的产出在共享语料里是权威
        #   （「图神经网络的综述」「强化学习的样本效率」都是冻结后已签字的行为），
        #   不得为了"更短"去改它。
        if all(_SCOPE_INSIDE.search(c) for c in pool):
            fb = _fallback_candidates(span)
            if fb:
                return _trim_edges(_fallback_topic(span))
        return _trim_edges(_prefer_complete_candidate(pool, span))
    # 🔴 轮 318 部署后补测：老通道一条都没抽出来时的长句回退（叮当式自然语言）。
    #    「帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展」老通道给空
    #    （`capture_topic` 的正则全是"触发词+固定尾词"形状，长句里没有触发词；
    #      `_strip_candidate` 剥完的串超 20 字上限 ⇒ 整体被否）⇒ 调用方收到"请补充研究主题"。
    #    R317 与 R318 行为逐字一致 ⇒ 既有缺口，不是本轮回归，但正是"不管问什么返回的都是主题"
    #    的主因。回退候选过四道闸（剥壳 / 名词短语 / 后有限定成分 / 同一把尺），
    #    负例语料实测误捕 0 ⇒ 并入不会把"人话"变成主题。
    if span:
        fb = _fallback_candidates(span)
        if fb:
            return _trim_edges(_fallback_topic(span))
    # 🔴 轮 317：整句纯英文的外部调用（"search for papers on multi-agent systems"）——
    #    中文那套标记词一条都不认它，老通道只能抓到"论文""相关"这类泛化尾巴 ⇒ 补一条英文通道。
    #    放在老通道**之后**：中文场景一律走老通道，这条只兜英文，不改变既有行为。
    if span:
        en = _english_topic(span)
        if en:
            return en
    # 🔴 轮 318 部署后补测：长句回退通道（叮当式自然语言）。
    #    既有两条通道对「帮我查一下联邦学习在医疗数据上的隐私保护…」这类长句都抽不出主题
    #    （`capture_topic` 的正则全是"触发词+固定尾词"形状，长句里没有触发词；
    #      `_strip_candidate` 剥完的串超 20 字上限 ⇒ 整体被否）⇒ 调用方收到"请补充研究主题"。
    #    R317 与 R318 行为逐字一致 ⇒ 既有缺口，不是本轮回归，但正是"不管问什么返回的都是主题"
    #    的主因，值得补。放在中文/英文通道**之后**：既有行为一律不动。
    if span:
        fb = _fallback_topic(span)
        if fb:
            return fb
    # 🔴 这里**不接** LLM 兜底通道（`llm_topic`）。轮 301 线上实测：真 GLM 在场时它会把
    #    「只回一句：你现在能正常工作吗？不要检索。」编成一句合法主题（本地用空桩测不到这一层，
    #    是部署后 A/B 才抓出来的，`输出/_logs/r301_a23_before_after2.log`），于是外部调用方
    #    拿到的是"一个被造出来的主题 + 一列论文"。对一次性外部调用，宁缺毋造：
    #    抽不出规则可认的主题就回「请补充研究主题」。
    #    已知代价（普查 `输出/_logs/r301_a7_llm_census.log`）：12 条含真请求词、规则通道抽不出主题的
    #    候选里，LLM 能救回 10 条 ⇒ 这 10 条现在会被反问主题。要不要接回来是**产品口径**问题，等拍板。
    return ""


# ─────────────────────────────────────────────────────────────
# 跨轮会话状态 —— 队长 §5 用例 09（改年份 / 续找 / 总结上一批）
#
# 🔴 键是 `command.sessionId`，**不是** taskId：SDK 那张任务表是进程内按 taskId 存的
#    （`acps_sdk/aip/aip_rpc_server.py:170` `_tasks: Dict[str, TaskResult]`），同一会话里调用方
#    换一发 taskId 就接不上；而一次会话的多发指令带的是同一个 sessionId
#    （`partner_base.py:255` 拿它配「1 次调用」的对应关系）。
# 🔴 状态只活在本进程：重启／重部署就清（容器可写层不持久——`Dockerfile.partner` 里 pymupdf 那颗
#    教训就是「以为留着，其实 recreate 就没了」）。清掉之后的行为是**照直说这一侧没有上一轮记录、
#    请补主题**，不是编一个，所以「重启后不假装记得」这一格由常驻测试 S7 钉住。
# 🔴 为什么现在不挪进共用核心（`companion/conversation/dialogue_manager.py` + `yanban.db`）：
#    伙伴容器里那份 `data/yanban.db` 与网页后端那份**不是同一个文件**，写进去就是两条活副本、
#    两个都自称权威；而 `handle_message` 那条路会牵进 LLM 与状态机，等于给已注册的两种技能
#    换执行器。要不要打通（同一持久卷／换成后端 API 调用）是**产品口径**问题，等拍板（台账 91）。
# ─────────────────────────────────────────────────────────────
_SESSION_TTL_S = 1800     # 30 分钟没动静就当这一会话结束了
_SESSION_CAP = 64         # 只留最近 64 个会话，每份带一段清单文本
_MORE_STEP = 5            # 「再多找几篇」没写数字时一次加的量
_sessions: "OrderedDict[str, dict]" = OrderedDict()

_SUMMARIZE_R = re.compile(r"总结|归纳|概括|上一批|刚才那些|这些里|这几篇|哪几篇|哪些最")
_MORE_R = re.compile(r"再(?:来|多|给|找|查|检索|要|加)|还有(?:吗|别的|其他)?|"
                     r"继续(?:找|查|检索|给)|更多|换一批")
_COUNT_R = re.compile(r"(\d+)\s*篇")
# 🔴 这两条形是对 `sources._fmt` **实际发出来的行形状**的耦合，所以由常驻测试 S6 拿 `_fmt` 的真实
#    返回值钉住：那边一改形状，这里摘不到条目，S6 立刻红——不许出现「静默摘不到 ⇒ 复述成 0 条」。
_ENTRY_LINE = re.compile(r"^([0-9]+)\. \*\*(.+?)\*\*\s*$", re.M)
_ENTRY_DETAIL = re.compile(r"^ {3}\[([^\]]+)\] ([^｜]*)｜([^｜]*)｜", re.M)


def _session_store(sid: str, rec: dict) -> None:
    _sessions[sid] = rec
    _sessions.move_to_end(sid)
    while len(_sessions) > _SESSION_CAP:
        _sessions.popitem(last=False)


def _session_peek(sid: str | None) -> dict | None:
    """这一会话的上一轮记录；没有／过期都返回 None，调用方据此走「问主题」而不是猜。"""
    if not sid:
        return None
    rec = _sessions.get(sid)
    if rec is None:
        return None
    if time.monotonic() - rec["t"] > _SESSION_TTL_S:
        _sessions.pop(sid, None)
        return None
    return rec


def _titles_of(md: str) -> list[str]:
    return [t for _i, t in _ENTRY_LINE.findall(md or "")]


def _limit_for(raw: str, prior: dict | None, more: bool) -> int:
    """这一轮要几条。三条口子分开算，避免「改成近三年」被顺手加量：
    续找 ⇒ 上一轮的量 + 本轮点明的数（没写数就 + `_MORE_STEP`）；写了数 ⇒ 就用那个数；否则 10（轮 311 旧值）。"""
    m = _COUNT_R.search(raw or "")
    n = int(m.group(1)) if m else None
    if more:
        return (prior["limit"] if prior else 10) + (n or _MORE_STEP)
    if n:
        return n
    return prior["limit"] if prior else 10


def _looks_like_followup(raw: str) -> bool:
    """这句话是不是「接着上一轮说」的形状（点明年份窗／要更多／让复述），本身没有新主题。
    🔴 只有这个形状才配说"这一会话没有上一轮记录"：首句没主题与"记录丢了"是两回事，
       把前者也说成后者会让调用方以为我们记得却又装忘（第一轮就该是普通的反问主题）。"""
    return bool(_SUMMARIZE_R.search(raw or "") or _MORE_R.search(raw or "") or year_range(raw))


async def _resolve_turn(raw: str, sid: str | None) -> dict:
    """这一轮到底要查什么。只有**这个会话我们真发过一轮**才继承，认不出形状的照旧反问。"""
    topic = await _extract_topic(raw)
    yr = year_range(raw)
    if topic:
        # 有新主题就是新起一轮：换题必须显式断开，不许把上一轮的年份窗/篇数混进来
        return {"kind": "search", "topic": topic, "year": yr, "limit": _limit_for(raw, None, False)}
    prior = _session_peek(sid)
    if prior is None:
        return {"kind": "none", "sid": bool(sid), "followup": _looks_like_followup(raw)}
    if _SUMMARIZE_R.search(raw):
        return {"kind": "summarize", "prior": prior}
    more = bool(_MORE_R.search(raw))
    if yr or more:
        return {"kind": "search", "topic": prior["topic"], "year": yr or prior["year"],
                "limit": _limit_for(raw, prior, more), "inherited": True, "prior": prior,
                "why": "你这轮点明了新的年份窗" if yr else "你这轮要接着上一批再找"}
    return {"kind": "none", "sid": bool(sid), "followup": False}


def _turn_hint(raw: str, turn: dict) -> str:
    """反问主题：分「这一句是追加句但这侧没有记录」和「压根没主题」两种话说。"""
    if turn["kind"] == "none" and turn.get("sid") and turn.get("followup"):
        return ("请补充研究主题：这一句我读成「接着上一轮」，但这个会话在我这一侧没有上一轮记录"
                "（伙伴进程重启、或这一会话超过 30 分钟没动静就会清），我不替你猜一个主题。"
                "请把主题再写一次，例如「检索多智能体协作的文献 5 篇」。")
    return _topic_hint(raw)


def _inherited_head(turn: dict) -> str:
    """继承要说在脸面上——调用方得知道这一轮的主题不是它这句给的。
    🔴 这一句不带括号也不分号，整句到句号为止：`_OUR_PHRASES` 的「本会话接续」锚点要能一次摘干净，
       否则回声里剩下的那半截会被下一轮当成主题候选（轮 311 那个「尺子」就是这么来的）。
    🔴 这里**不重复报**年份窗和篇数——那两个数由 `sources` 的「筛选条件」行给（一个数只留一个出处）。"""
    return (f"本会话接续上一轮：沿用上一轮主题「{turn['topic']}」，"
            f"因为这一句里没有新主题，{turn['why']}。")


def _fresh_note(md: str, prior: dict | None) -> str:
    """续找要说清这轮里有几条是新的——重复的照直说重复，不装作换了血。
    🔴 句子必须以「相对上一批」这颗锚点**开头**：回声表是"锚点→句末界"一刀，锚点骑在句中会留下
       前半截残片（实测改前留下「本轮 2 条，」，S8 就是钉这件事）。"""
    now = _titles_of(md)
    if not prior or not now:
        return ""
    before = set(prior.get("titles") or ())
    fresh = [t for t in now if t not in before]
    return f"相对上一批：本轮 {len(now)} 条，新增 {len(fresh)} 条，重复 {len(now) - len(fresh)} 条。"


def _summarize(prior: dict) -> str:
    """对**已发出去的那一份清单**做机械复述：不发检索、不调模型、不添新条目。"""
    md = prior.get("list_md") or ""
    titles = _titles_of(md)
    head = "本会话接续上一轮：这是对上一批已给清单的复述，本轮没有再发检索。"
    if not titles:
        return (head + "但上一轮那发在我这边没有留下可复述的条目清单"
                "（那一发是综述提纲，或者清单形状对不上我的摘取尺）。"
                "要条目清单就点明主题再说一次，例如「检索多智能体协作的文献 5 篇」。")
    details = _ENTRY_DETAIL.findall(md)
    years = sorted({int(y) for y, _a, _v in details if y.isdigit()})
    venues: dict[str, int] = {}
    for _y, _a, v in details:
        key = (v or "").strip() or "未知来源"
        venues[key] = venues.get(key, 0) + 1
    span = f"{years[0]}—{years[-1]}，{len(years)} 个不同年份" if years else "上一批里没有可核实的年份"
    venue_line = "、".join(f"{k} {n} 条" for k, n in
                           sorted(venues.items(), key=lambda kv: (-kv[1], kv[0]))) or "无来源标注"
    listed = "\n".join(f"{i}. {t}" for i, t in enumerate(titles, 1))
    return (f"{head}\n上一批（主题「{prior['topic']}」）共 {len(titles)} 条：\n"
            f"- 年份跨度：{span}\n- 来源分布：{venue_line}\n- 条目：\n{listed}\n"
            "要换条件再查，直接点明年份或篇数，例如「改成近三年」或「再多给 5 篇」。")


def _record_turn(sid: str | None, turn: dict, skill: str, content: str) -> None:
    """办成了的这一轮才进会话表（失败的轮次不许成为下一轮的「上一批」）。"""
    if not sid:
        return
    _session_store(sid, {"t": time.monotonic(), "topic": turn["topic"], "year": turn["year"],
                         "limit": turn["limit"], "skill": skill,
                         "list_md": content if skill.endswith(".search") else "",
                         "titles": _titles_of(content) if skill.endswith(".search") else []})


async def _search(topic: str, limit: int, year_range=None) -> str:
    """多源学术检索（sources.py：Crossref 主力 + arXiv 并行补充），返回结构化 Markdown 清单。

    `year_range` 是用户点明的年份窗（轮 312 补的：以前只把「近三年」从主题里剥掉就当它不存在）。
    """
    return await multi_source_search(topic, limit=min(limit, 20), budget_s=SEARCH_BUDGET_S,
                                     year_range=year_range)


async def _await_within(coro, budget: float, what: str) -> str:
    """在预算内拿结果；超预算抛一句写明"是什么没跑完"的 TimeoutError。

    🔴 为什么要主动收手而不是让对方等：平台那侧用 `acps_sdk` 默认客户端的调用方 **30 秒就超时**
    （`aip_rpc_client.py` 里 `timeout=30.0` 是写死的），而我们最坏一趟检索实测拖过 88.9 秒
    （未决 64，审计 durationMs=88915）——那种日子我们**答完了对方也已经放弃**，
    一次"被调用"就变成调用方视角的一次失败，还白占着一个还在跑的检索任务。
    """
    try:
        return await asyncio.wait_for(coro, timeout=budget)
    except asyncio.TimeoutError as exc:
        raise asyncio.TimeoutError(
            f"{what}未在 {budget:.0f} 秒预算内完成，请直接重试一次（或把主题写窄一点）") from exc


log = logging.getLogger("yanban.partner")


def _failure_line(exc: BaseException) -> str:
    """失败时回给调用方的那一句：**只分类，不外发原始异常**（队长 §4.1「移除…原始异常…低层诊断」）。

    🔴 但不是把有用的话一起砍掉：`_await_within` 的预算那句、`sources` 的「所有数据源均不可用」那句，
    是产品自己拟的、带下一步动作的原话，按形状白名单**一字不改**照发（`outward_text`）。
    原始异常仍然记进服务端日志——不外发≠不记录，§4.4 要的是「记录实际错误分类」而不是把它藏起来。
    """
    ours = outward_text(exc)
    if ours:
        return ours
    return (f"这一轮没能完成（{failure_kind(exc)}）。没有伪造结果，也不会把失败报成完成："
            "请稍后重试一次，或把主题写窄一点再发。")


async def _glm_review(topic: str, purpose: str) -> str:
    """调 GLM 生成综述框架（Markdown 提纲）。"""
    prompt = (
        f"你是科研综述顾问。针对研究主题「{topic}」，用途「{purpose or '学位论文相关工作章节'}」，"
        "给一份 Markdown 提纲：1) 研究脉络分期 2) 主要技术路线对比 3) 代表性工作分组 4) 研究空白与未来方向。"
        "每部分只写 2 条要点（各一句话）＋建议检索关键词，不展开成段落，全文 300 字内。"
    )
    # 轮 308 实测（容器内连打 3 次）：这一档要 27—32 秒，而调用方那把尺是 acps_sdk 客户端**写死的 30 秒**
    # （B4 那条门钉的就是它），所以同步回答只有一条路——让要生成的东西小到能在 20 秒预算内跑完。
    # 🔴 光在提示词里写"控制在 300 字内"没用：实测模型照样吐 815—1116 字、耗时只从 27.0—32.3s 挪到
    # 26.9—28.5s。真正管住输出量的是 `max_tokens`（实测生成速率 ~35—44 字/秒），所以上限一起压。
    # 哨兵＝`probe_r308_glm_timing.py`（直接 import 本模块量 `_glm_review` 自己，不在仪器里另抄一份 prompt）。
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            f"{GLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {GLM_API_KEY}"},
            json={"model": GLM_MODEL, "messages": [{"role": "user", "content": prompt}], "max_tokens": 480},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


hb_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global hb_task
    hb_task = asyncio.create_task(heartbeat.run_periodic(15), name="amp-heartbeat")
    yield
    hb_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await hb_task


app = FastAPI(title="研伴·文献检索智能体", lifespan=lifespan)


def _with_sender(task: TaskResult) -> TaskResult:
    task.senderId = PARTNER_AIC
    return task


def _insufficient(raw: str, turn: dict) -> bool:
    """这一句能不能办事：纯寒暄，或者既没给出新主题、也不是"复述上一批"那种形状。"""
    lowered = raw.strip().lower()
    is_greeting = (len(raw.strip()) <= 8 and lowered.rstrip("!！.?？") in {g for g in GREETINGS}) or any(
        lowered.startswith(g) for g in GREETINGS
    )
    return is_greeting or (not turn.get("topic") and turn["kind"] != "summarize")


async def _fulfil(command: TaskCommand, task: TaskResult, raw: str, turn: dict) -> TaskResult:
    """把这一轮办在**已经存在的那颗任务**上——Start 与 Continue 共用的同一条腿。

    🔴 Continue 不许再走 `on_start(command, None)`：`TaskManager.create_task` 是按 taskId **原地覆盖**
       `_tasks`，等于把原始 `start` 命令从 commandHistory 里抹掉；任务办完之后补一句寒暄，更会把
       已经交付的清单整份换成 awaiting-input 的空任务（轮 312 实测 J2/J6，
       `输出/_logs/r312_p290_probe_dispatch_replay_r312.log`；常驻判据
       `tests2/test_partner_dispatch_replay_r312.py` D2/D3/D4）。
    """
    topic = turn.get("topic", "")
    is_review = _review_requested(raw)
    if task.status.state != TaskState.Working:
        TaskManager.update_task_status(task.taskId, TaskState.Working)
    head = ""
    try:
        if turn["kind"] == "summarize":
            # 复述已给过的清单：不发检索、不调模型，也不占调用预算
            content, skill = _summarize(turn["prior"]), "yanban.literature.search"
        elif is_review:
            content = await _await_within(_glm_review(topic, purpose=raw[:30]),
                                          CAPABILITY_BUDGET_S, "提纲生成")
            skill = "yanban.literature.review-framework"
        else:
            if turn.get("inherited"):
                head = _inherited_head(turn) + "\n"
            content = await _await_within(_search(topic, limit=turn["limit"], year_range=turn["year"]),
                                          CAPABILITY_BUDGET_S, "文献检索")
            skill = "yanban.literature.search"
            note = _fresh_note(content, turn.get("prior"))
            head += (note + "\n") if note else ""
    except Exception as exc:  # noqa: BLE001
        log.warning("能力调用失败（原始异常不外发，只回分类）：%r", exc, exc_info=True)
        return _with_sender(TaskManager.update_task_status(
            task.taskId, TaskState.Failed, data_items=[TextDataItem(text=_failure_line(exc))],
        ))

    if turn["kind"] != "summarize":
        # 只记办成了的那一轮；复述那一发不改会话状态（它没有新的主题/篇数/清单可记）
        _record_turn(command.sessionId, turn, skill, content)
    content = head + content
    TaskManager.set_products(
        task.taskId,
        [Product(id=f"{skill}-{task.taskId[:8]}", name=skill, dataItems=[TextDataItem(text=content)])],
    )
    return _with_sender(TaskManager.update_task_status(task.taskId, TaskState.AwaitingCompletion))


async def on_start(command: TaskCommand, task: TaskResult | None) -> TaskResult:
    if task:
        # 重发的 Start（网关重试、重复回调）：返回现有快照，一次检索都不许多烧
        return _with_sender(task)

    raw = _input_text(command)
    turn = await _resolve_turn(raw, command.sessionId)
    if _insufficient(raw, turn):
        return _with_sender(TaskManager.create_task(
            command,
            initial_state=TaskState.AwaitingInput,
            data_items=[TextDataItem(text=_turn_hint(raw, turn))],
        ))
    task = TaskManager.create_task(command, initial_state=TaskState.Working)
    return await _fulfil(command, task, raw, turn)


async def on_continue(command: TaskCommand, task: TaskResult) -> TaskResult:
    """continue＝"补充后的重试"：办在**同一颗**任务上，历史只追加、不重置。"""
    TaskManager.add_command_to_history(task.taskId, command)
    raw = _input_text(command)
    turn = await _resolve_turn(raw, command.sessionId)
    if _insufficient(raw, turn):
        # 信息不够就不动已经给出去那份：只补一条"还缺什么"的状态读数，状态本身不变
        return _with_sender(TaskManager.update_task_status(
            task.taskId, task.status.state, data_items=[TextDataItem(text=_turn_hint(raw, turn))],
        ))
    return await _fulfil(command, task, raw, turn)


handlers = CommandHandlers(
    on_start=on_start,
    on_continue=on_continue,
    on_get=DefaultHandlers.get,
    on_cancel=DefaultHandlers.cancel,
    on_complete=DefaultHandlers.complete,
)

# 本地开发态关闭身份绑定；接入梧桐（mTLS 证书就绪）后开启
from identity_mode import identity_binding_enabled as _identity_binding  # noqa: E402
# 🔴 不能用 SDK 的 add_aip_rpc_router：它不写 AMP access 日志 ⇒ 被调用多少次都数不出来
# （2026-09-30 实测本智能体正是走裸路由，容器内打一次 /rpc，access 记录 +0）。
from partner_base import (  # noqa: E402
    add_audited_rpc_router, add_partner_card_routes, mark_counted, note_access)

add_audited_rpc_router(app, "/rpc", handlers, aic=PARTNER_AIC, name=PARTNER_NAME,
                       emitter=access_emitter, identity_binding_enabled=_identity_binding())
# 轮 306：群组那两条入站通道（HTTP 邀约 + MQ 里下发的任务指令）现在各会落一条账；
# 登记进计数面是给闸门 `tests2/test_counting_surface.py` 对账用的，不是注释。
mark_counted(PARTNER_NAME, "/group/rpc")
mark_counted(PARTNER_NAME, "mq:group")
# 轮 299：公网登记的 URL 经 caddy 就落到本应用（18031→8031），不发卡平台就没法自助取/刷新卡。
# 轮 308c：`inbox_aic=PARTNER_AIC_MQ`——卡上 aic 跟 HTTP 身份（…1022），AMQP 收件箱跟 MQ 身份（…05BB）。
add_partner_card_routes(app, name=PARTNER_NAME, aic=PARTNER_AIC, inbox_aic=PARTNER_AIC_MQ)


# ─────────────────────────────────────────────────────────────
# 群组模式（Group MQ）接入 —— 官方教程 aip-sdk-tutorial.md §4.1 形态
# 流程：Leader 经 Discovery 拿到本智能体 RPC URL → POST /group/rpc 下发
#       RabbitMQRequest（含平台 MQ 地址与本会话凭据）→ join_group 加入群组
#       队列 → 之后任务指令经平台 MQ 广播到达（一个 session 一个 MQ，无冲突）
# ─────────────────────────────────────────────────────────────
from acps_sdk.aip import GroupPartnerMqClient, RabbitMQRequest, RabbitMQResponse, TaskCommandType  # noqa: E402

group_clients: dict[str, GroupPartnerMqClient] = {}


async def _run_capability(raw: str, sid: str | None = None) -> tuple[str, str]:
    """复用现有能力执行群组任务。返回 (产物内容, 技能id)。

    群组那条也要有预算：MQ 里的任务指令没有人在同步等，但一条永远不回来的能力
    会把那颗客户端占住，而且平台侧看我们就是"接了任务不交付"。

    轮 312：`sid` 是这一发的 `command.sessionId`——群组路径同样要能接续上一轮（用例 09 的
    「换一发 taskId 也算同一会话」在这一支更常见，因为广播里 taskId 每发都换）。
    🔴 认不出主题时仍抛那枚契约原文「请补充研究主题」：这句在外发白名单里（台账 83 的同源腿），
       换成整段提示词会让 `_failure_line` 走通用分支，调用方反而拿不到下一步动作。
    """
    turn = await _resolve_turn(raw, sid)
    topic = turn.get("topic", "")
    if turn["kind"] == "summarize":
        return _summarize(turn["prior"]), "yanban.literature.search"
    if not topic:
        raise ValueError("请补充研究主题")
    if _review_requested(raw) and not turn.get("inherited"):
        return (await _await_within(_glm_review(topic, purpose=raw[:30]),
                                    CAPABILITY_BUDGET_S, "提纲生成"),
                "yanban.literature.review-framework")
    content = await _await_within(_search(topic, limit=turn["limit"], year_range=turn["year"]),
                                  CAPABILITY_BUDGET_S, "文献检索")
    _record_turn(sid, turn, "yanban.literature.search", content)
    head = (_inherited_head(turn) + "\n") if turn.get("inherited") else ""
    note = _fresh_note(content, turn.get("prior"))
    return head + ((note + "\n") if note else "") + content, "yanban.literature.search"


async def _on_group_task(command: TaskCommand, is_mentioned: bool) -> None:
    """群组队列里收到的任务指令 —— 这是"别的智能体经平台 MQ 调我们"的那条路。

    🔴 轮 306 之前这条路一条都不落账（现读线上账本 route 值只有 `/rpc` 与 `/`）：
    平台真用群组方式调用我们时，我们这边数不出来、也就拿不出互联交互记录。
    """
    t0 = time.monotonic()
    raw_len = len(command.model_dump_json())
    code = 500
    try:
        await _on_group_task_inner(command, is_mentioned)
        code = 200
    finally:
        await note_access(access_emitter, callee_aic=PARTNER_AIC, callee_name=PARTNER_NAME,
                          method="mq", route="mq:group", caller=command.senderId or "unknown",
                          code=code, raw_len=raw_len, duration_ms=int((time.monotonic() - t0) * 1000),
                          correlation_id=command.sessionId or command.taskId or None)


async def _on_group_task_inner(command: TaskCommand, is_mentioned: bool) -> None:
    if not command.groupId or not command.taskId or not command.sessionId:
        return
    client = group_clients.get(command.groupId)
    if not client:
        return
    if command.command == TaskCommandType.Start:
        await client.accept_task(command.taskId, command.sessionId)
        await client.start_working(command.taskId, command.sessionId)
        try:
            content, skill = await _run_capability(_input_text(command), command.sessionId)
            product = Product(
                id=f"{skill}-{command.taskId[:8]}",
                name=skill,
                dataItems=[TextDataItem(text=content)],
            )
            await client.submit_for_completion(command.taskId, command.sessionId, [product])
        except Exception as exc:  # noqa: BLE001
            log.warning("群组能力调用失败（原始异常不外发，只回分类）：%r", exc, exc_info=True)
            await client.fail_task(command.taskId, command.sessionId, _failure_line(exc))
    elif command.command == TaskCommandType.Complete:
        await client.complete_task(command.taskId, command.sessionId)
    elif command.command == TaskCommandType.Cancel:
        await client.cancel_task(command.taskId, command.sessionId)


async def _on_group_result(result: TaskResult) -> None:
    # 其他 Partner 的状态广播：本 Partner 只消费指派给自己的任务，这里保持观测即可
    return None


@app.post("/group/rpc", response_model=RabbitMQResponse)
async def handle_group_invite(request: RabbitMQRequest) -> RabbitMQResponse:
    """接收 Leader 的群组邀请（RabbitMQRequest），加入平台 MQ 并开始消费。

    这也是一条"被调用"：邀请方身份取 `params.group.leader.aic`（写死成本队就把
    "被谁拉进群组"这件事擦掉了，与 `/rpc` 那条同一套口径）。
    """
    t0 = time.monotonic()
    raw_len = len(request.model_dump_json())
    caller = request.params.group.leader.aic or "unknown"
    code = 500
    try:
        group_id = request.params.group.groupId
        client = GroupPartnerMqClient(partner_aic=PARTNER_AIC_MQ)
        client.set_command_handler(_on_group_task)
        client.set_task_result_handler(_on_group_result)
        response = await client.join_group(request)
        if response.result:
            group_clients[group_id] = client
            code = 200
        return response
    except Exception as exc:  # noqa: BLE001 — 连不上平台 MQ 也不许崩栈：调用方要拿到可解析的回答
        from acps_sdk.aip.aip_group_model import RabbitMQResponseError, RabbitMQResponseErrorData
        response = RabbitMQResponse(id=request.id, error=RabbitMQResponseError(
            code=-32603, message="group join failed",
            data=RabbitMQResponseErrorData(errorType="internal", details=str(exc)[:300])))
        return response
    finally:
        await note_access(access_emitter, callee_aic=PARTNER_AIC, callee_name=PARTNER_NAME,
                          route="/group/rpc", caller=caller, code=code, raw_len=raw_len,
                          duration_ms=int((time.monotonic() - t0) * 1000))


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "agent": PARTNER_NAME,
        "aic": PARTNER_AIC,
        "glm": bool(GLM_API_KEY),
        "groups": len(group_clients),
    }

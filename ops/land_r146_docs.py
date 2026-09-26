"""轮 146 落档：三份证据 + 三处 PINNED 登记 + 迭代日志 + clock。

sha 全部**从磁盘上的冻结字节现算**（不手抄）；证据正文是当场捕获/当场重放的输出，不是我重敲的字。
每处文本替换都断言锚点恰好 1 次、改完断言「新文本在且旧锚点不在」，重复执行有幂等守卫。
"""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
ROOT = MIG / "code" / "yanban"
SCR = MIG / "输出" / "scripts"
EVD = ROOT / "docs" / "evidence"
TEST = ROOT / "tests2" / "test_measure_snapshot.py"
LOG = ROOT / "docs" / "ITERATION_LOG.md"
RT = ROOT / "docs" / "RUNTIME_STATE.md"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
SNAPS = {
    "measure-20260925g": "probe_topic_channel.py",
    "measure-20260925h": "probe_topic_reject_reason.py",
    "measure-20260925i": "explain_topic_reject_local.py",
}


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def strip_runner(text: str) -> str:
    return "\n".join(ln for ln in text.replace("\r\n", "\n").split("\n")
                     if not ln.startswith("上传 "))


def write_evidence() -> int:
    # g140 / g141：容器里那两场的当场输出（已在跑的时候落进 输出/scripts/_r146_*.txt）
    for src, dst, head in (
        (SCR / "_r146_channel.txt", EVD / "g140_topic_channel_online.txt",
         "# 轮 146：线上真路径下主题兜底通道活着吗？英语提问能不能拿到 topic（容器内，零落库，模型调用上限 4）\n"
         "# 起跑：cd 迁移包根 && MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --python 3.12 --with paramiko \\\n"
         "#         输出/scripts/run_cloud_probe.py 输出/scripts/probe_topic_channel.py <g132 池的绝对路径>\n"
         "# （run_cloud_probe 自己打印的「上传 …」两行不属于读数，已剥掉）\n"),
        (SCR / "_r146_reject.txt", EVD / "g141_topic_reject_reason_online.txt",
         "# 轮 146：被判空的英语提问，模型**原始返回**是什么（容器内，零落库）\n"
         "# 🔴 这台仪器自己印的 R 分类不作数（它只复刻了三道校验、顺序也不对）；权威成因见 g142。\n"
         "# 这一场的价值只有两条：通道活着 + 模型原始返回的原文。\n"),
    ):
        body = strip_runner(src.read_text(encoding="utf-8"))
        if "判读：" not in body:
            print(f"判读：{src.name} 里没有判定行 ⇒ 那场跑得不完整，不落证据（RC=2）")
            return 2
        dst.write_bytes((head + body.rstrip() + "\n").encode("utf-8"))
        print(f"证据落盘 {dst.name}｜{dst.stat().st_size} bytes")

    # g142：本机零模型调用重放，当场跑当场收（同一份字节既产出读数又被钉）
    work = SCR / "explain_topic_reject_local.py"
    r = subprocess.run([str(VENV_PY), str(work)], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(ROOT))
    out = r.stdout.replace("\r\n", "\n").rstrip()
    if r.returncode != 0 or "判读：以上全部零模型调用" not in out:
        print(f"判读：本机重放场 RC={r.returncode}（要求 0 且三例一致）⇒ 不落证据、不冻结（RC=2）")
        return 2
    head = ("# 轮 146：把云端记录下来的两个「模型原始 topic」按产品自己的校验链逐道重放（零模型调用，本机）\n"
            "# 命令：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe ../../输出/scripts/explain_topic_reject_local.py\n"
            "# 判据：三例的「第一道开火」必须与产品实判一致（任一不一致 RC=2）。\n")
    (EVD / "g142_topic_guard_replay_local.txt").write_bytes((head + out + "\n").encode("utf-8"))
    print(f"证据落盘 g142_topic_guard_replay_local.txt｜{(EVD / 'g142_topic_guard_replay_local.txt').stat().st_size} bytes")

    snap = ROOT / "tools" / "snapshots" / "measure-20260925i"
    snap.mkdir(parents=True, exist_ok=True)
    (snap / work.name).write_bytes(work.read_bytes())
    assert sha(snap / work.name) == sha(work), "本机仪器冻结字节不符"
    (snap / "README.md").write_bytes((
        "轮 146 的**权威成因**量具：零模型调用，把云端 `g141` 记录下来的模型原始 topic 按产品\n"
        "`llm_topic` 的同一条链（长度/标点 → `_topic_is_shell` → `_TOPIC_FILLER` → 逐字校验）逐道重放，\n"
        "并报出第一道开火的闸门；三例都与产品实判一致才给 RC=0。\n"
        "读数见 `docs/evidence/g142_topic_guard_replay_local.txt`。\n\n"
        "钉字节的理由：这台仪器是「英语 topic 结构性进不了检索」这句话的唯一证据；\n"
        "它只调产品自己的 `_topic_is_shell` / `_TOPIC_FILLER`，一旦有人改这两道闸门，\n"
        "这份读数就该跟着变——而它必须能复现，否则那句结论没有出处。\n\n"
        "🔴 快照里的副本不能在原位复跑（它按自身路径深度 sys.path），复跑用 `输出/scripts/` 那份。\n\n"
    ).encode("utf-8"))
    print(f"冻结完成 measure-20260925i｜三台 sha={[sha(snap / 'explain_topic_reject_local.py')[:12]]}")
    return 0


PIN_TEMPLATE = """    # 25g/25h = 轮 146 那对**云端**仪器（通道活性 + 模型原始返回）；字节从容器 /tmp 取回，
    # 与工作副本当场比过一致。25h 自己印的 R 分类不可信（校验复刻不全），它的价值只有「通道活着」
    # 与「模型原文」两条，权威成因改由 25i 给。
    # 25i = 轮 146 的本机零模型重放（逐道调用产品的 _topic_is_shell / _TOPIC_FILLER），
    # 是「英语 topic 结构性进不了检索」这句话的唯一出处。
    "measure-20260925g": {
        "probe_topic_channel.py":
            "%s",
    },
    "measure-20260925h": {
        "probe_topic_reject_reason.py":
            "%s",
    },
    "measure-20260925i": {
        "explain_topic_reject_local.py":
            "%s",
    },
"""

LOG_NEW = '''## 轮 146（2026-09-25 08:1x–08:2x）：把「0/206」换成线上真路径的读数，顺手抓到英语 topic 是**结构性**进不了检索

**为什么值得再量一次。** 轮 145 那个 0/206 是在 `LLM_MOCK=1` 的口径下量的，也就是「规则通道单独能放行几条」。
它替代不了产品真实路径的结论——线上 `llm_topic` 是可用的。所以这一轮去容器里量同一件事（三段独立证据之第二段）。

**读数一（`g140_topic_channel_online.txt`，容器内，模型调用 4 次=预算上限，`C4` 用 mtime+size 自证零落库）**：
`LLM_MOCK=False`、`GLM_API_KEY 非空=True`、`glm-4-flash` ⇒ **通道活着**；中文正对照 → topic=「钓鱼网站检测」；
三条英语提问 **0/3** 拿到 topic；包装层**一条异常都没捕获到** ⇒ 不是请求层坏了，是模型有响应、被产品自己的校验判成空。
判读 **V3**（RC=0）。

**读数二（`g141_topic_reject_reason_online.txt`，容器内）**：把被判空那两条的**模型原始返回**打出来——
一条是「研究生挫败感处理」（模型把英语提问译成中文作答），另一条是 `mice killing`（**英文、逐字来自原话**，仍被判空）。
🔴 **而这台仪器自己印的 R 分类是错的**：它的 `classify()` 只复刻了三道校验、也没按产品的顺序判，
把第一条误标成「撞逐字校验」。C0 正对照抓不到这个不完整——正对照那条样本恰好三道同向。
所以 R 标签不作数，这一场只留两条价值：通道活着 + 模型原文。

**读数三（`g142_topic_guard_replay_local.txt`，本机，零模型调用，权威成因）**：把上面两个模型原文
按产品 `llm_topic` 的**同一条链、同一个顺序**逐道重放（只调产品自己的 `_topic_is_shell` / `_TOPIC_FILLER`，
不复制它的判断），三例与产品实判**全部一致**（任一不一致就 RC=2）：
「研究生挫败感处理」死于**第三道 `_TOPIC_FILLER`**（开头那个「研究」被当动作前缀吃掉，`extractor.py:103`+`:175`）；
`mice killing` 死于**第二道 `_topic_is_shell`**（`extractor.py:119-123` 以「core 里 CJK ≥2 字」当「有内容」的判据）；
正对照三道全过。顺带把这条闸门的形状量出来：`graph neural networks`、`machine learning` 的壳词判定都是 `True`
⇒ **「纯英文 topic 永远进不了检索」是代码级必然，与模型好不好、这批提问写得含糊不含糊都无关。**

⇒ **#25 的天花板现在有三段独立证据**（轮 144 线上 140/140 空 topic、轮 145 本机 mock 口径 0/206、
轮 146 线上通道活+闸门定位）。第四次 A/B 在这个池上依然没有分母，**不跑**。

**新发现 D（产品侧，登记不改）**：主题闸门链对英语是**结构性不可过**（两道都按中文形状写：CJK 计数、
以「研究/做/关于…」开头的动作前缀表）。这不是"provider 坏了"也不是"提问写得不好"。
要不要支持英文用户是**产品决定**，不是缺陷修复；而这个决定直接改 #26 的下一步——
如果决定不支持英文，外部语料池就该换成**中文**来源（知乎/小木虫/学校论坛一类），
现在这批 Stack Exchange 英语提问在检索路径上永远走不到第二轮，量不出任何用户可见的差别。
改动属 `companion/**`，需要单独一轮 + 部署 + 中英两种口径的验收，本轮未动。

**方法教训（写进纪律）**：拿"复刻产品校验链"的仪器做解释时，**一条正对照同向不够**——
正对照只覆盖它恰好走到的那条分支，漏掉的分支永远不会被它抓到（本轮就是：解释器少复刻两道，
把成因指错了地方）。要么像 `g142` 那样**逐道直接调用产品自己的函数**，要么给每条分支各配一条对照。

**与轮 145 预登记下一步的偏差（要记）**：轮 145 写的是「把这台仪器原样搬进容器，用真路径复量 206 条，
过 `POOL_MIN` 才起 A/B」。我没有那么跑——那要 206 次真模型调用（单次 timeout 25s），而本轮的两台最小仪器
已经给出更强的结论：**这个数不需要量**。纯英文首问在两条 topic 通道上是**结构性不可过**——
`capture_topic` 的模式全是中文形状（`extractor.py:104-110`），`llm_topic` 一侧则被两道互斥的闸门封死：
模型答英文 ⇒ 撞「壳词」（CJK<2 即判壳，`g142` 实测 `graph neural networks`／`machine learning` 都是 True），
模型答中文 ⇒ 撞「逐字校验」（汉字不在英文原话里就是补写，`:177-178`；本轮实测那条正是这么死的）。
⇒ 206 条的量法省掉了，换成一句能被代码与两条实测共同背书的判定；预登记的 `POOL_MIN` 闸门**没跑过**，
这条要在下一轮引用时说清楚（不是"量了没过"，是"证明了这个池子量不出非零"）。

本轮零产品代码改动、零用例增减（只往 `PINNED` 加三条），G1 计数以本文件下方那行为准；
三台仪器冻进 `tools/snapshots/measure-20260925{g,h,i}`。云端模型调用共 10 次（g140 四 + g141 六），
全部是最小探针；线上库 mtime/size 前后逐位相同。
'''

CLOCK_NEW = (
    "轮 146（2026-09-25 08:1x–08:2x，🔴 **英语提问进不了检索轮这件事从『池子不合适』改判成『闸门结构性不可过』**"
    "——三段独立证据：轮 144 线上 140/140 抽取后 topic 空、轮 145 本机 mock 口径 0/206、本轮线上真路径"
    "（`g140`，容器内、零落库、模型调用 4=预算上限）：`LLM_MOCK=False`＋key 非空＋中文正对照拿到"
    "「钓鱼网站检测」⇒ **通道活着**，而三条英语提问 0/3、**一条请求异常都没有** ⇒ 判空发生在产品自己的校验里。"
    "`g141` 打出模型原始返回：一条「研究生挫败感处理」（模型把英语译成中文答）、一条 `mice killing`"
    "（英文、逐字来自原话，仍被判空）；🔴 这台仪器自己印的 R 分类**不作数**——它的 `classify()` 少复刻两道校验、"
    "顺序也不对，而 C0 正对照恰好三道同向所以没抓到。权威成因改由 `g142`（本机零模型调用，逐道**调用产品自己的函数**，"
    "三例与产品实判全一致）给出：「研究生挫败感处理」死于第三道 `_TOPIC_FILLER`（`extractor.py:103`+`:175` 吃掉开头的「研究」），"
    "`mice killing` 死于第二道 `_topic_is_shell`（`:119-123` 以「core 里 CJK≥2 字」当「有内容」），"
    "且 `graph neural networks`／`machine learning` 的壳词判定都是 True ⇒ **纯英文 topic 永远进不了检索是代码级必然**。"
    "🆕 新发现 D（登记不改）：主题闸门按中文形状写死，要不要支持英文是**产品决定**不是修 bug；"
    "这个决定直接改 #26——若不支持英文，外部池必须换成中文来源，现在这批 SE 英语提问在检索路径上走不到第二轮。"
    "🔴 方法教训：复刻校验链做解释器时**一条正对照同向不够**（它只覆盖自己走到的那条分支），"
    "要么逐道调用产品函数（`g142` 的做法），要么每条分支各配一条对照。#25 第四次仍不起跑（无分母）。"
    "#25 第四次仍不起跑（无分母）。⚠ 与预登记的偏差：轮 145 写的「把仪器搬进容器真路径复量 206 条」没跑"
    "（要 206 次真调用），改用两台最小仪器 + 结构性论证：英文答案撞「壳词」、中文答案撞「逐字校验」，"
    "两条互斥封死 ⇒ 这个池子量不出非零；`POOL_MIN` 那道闸门**未量过**，下轮引用要说清。"
    "零产品代码改动、零用例增减；仪器冻进 `measure-20260925{g,h,i}`；云端模型调用共 10 次，线上库未被触碰）"
)


def crlf_ify(path: pathlib.Path, text: str) -> bytes:
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def main() -> int:
    if write_evidence() != 0:
        return 2
    digests = [sha(ROOT / "tools" / "snapshots" / s / f) for s, f in SNAPS.items()]
    block = crlf_ify(TEST, PIN_TEMPLATE % tuple(digests))
    raw = TEST.read_bytes()
    key = b'"measure-20260925f": {'
    if b'"measure-20260925g"' in raw:
        print("PINNED：g/h/i 已登记，跳过")
    else:
        if raw.count(key) != 1:
            raise SystemExit(f"判读：PINNED 锚 key 出现 {raw.count(key)} 次 ⇒ 停手（RC=2）")
        cut = raw.index(b"}", raw.index(key))            # f 那条的收口 }
        tail = raw.index(b"\n}", cut)                     # PINNED 字典的收口
        TEST.write_bytes(raw[:tail + 1] + block + raw[tail + 1:])
        after = TEST.read_bytes()
        for d in digests:
            if d not in after.decode("utf-8"):
                raise SystemExit("判读：PINNED 写入后 sha 不在文件里 ⇒ 停手（RC=2）")
        print("PINNED：g/h/i 三条已登记（sha 由磁盘现算）")

    raw = LOG.read_bytes()
    if "## 轮 146" in raw.decode("utf-8"):
        print("ITERATION_LOG：已有轮 146，跳过")
    else:
        LOG.write_bytes(raw + crlf_ify(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：轮 146 段已追加")

    # clock 这一处不能用 sub_once：替换文本自己含锚点（旧一轮 clock: 轮 145），
    # 「旧锚点必须消失」这条自检在这里天生不成立——所以改成断言「锚点恰好剩 1 次（被降级的那条）」。
    raw = RT.read_bytes()
    anchor = "clock: 轮 145".encode("utf-8")
    new = ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 145").encode("utf-8")
    if "clock: 轮 146".encode("utf-8") in raw:
        print("RUNTIME_STATE：clock 已是轮 146，跳过")
    elif raw.count(anchor) != 1:
        raise SystemExit(f"判读：clock 锚点出现 {raw.count(anchor)} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(raw.replace(anchor, new, 1))
        after = RT.read_bytes()
        if "clock: 轮 146".encode("utf-8") not in after or after.count(anchor) != 1:
            raise SystemExit("判读：clock 改完自检不过（新行不在，或旧行没被降级成恰好 1 处）⇒ 停手（RC=2）")
        print("RUNTIME_STATE：clock 已推进到轮 146（轮 145 降级为旧一轮）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""轮 237 · 二手文档回扫（判红版，只读）。

**为什么要有这支仪器**：§4 的收敛规则写了"每 3—4 轮做一次二手文档回扫（README/接棒件/SOP 最容易留着
过期读数）"，但回扫本身没有仪器——那就是"靠人记得做"。而且 `tests2/test_doc_evidence_paths.py` 只 glob
`code/yanban/docs/*.md`（该文件 :40 `DOCS = ROOT / "docs"`），**每场新对话真正被贴进去的那份接棒件住在
`输出/`，一层防护都没有**（轮 237 实测：`输出/*.md` 共 21 份、点名 128 条带扩展名的路径串，全库无判据）。

**判据跑前写死（本段先于任何读数）**：
在册判红集（只有这三份参与判红，其余同目录文档只报分布不判红——它们是归档，重写归档既无价值也会把
"回扫"变成"改历史"）：
  V1 现役接棒件 = `输出/提示词_无限迭代对标_*交接*.md` 里标题轮最大者（并列取 mtime 最新），
     首 3 行含「已归档」的不算现役
  V2 `code/yanban/README.md`、V3 `code/yanban/docs/TOOLS.md`

四条判红：
  C1 路径可定位：在册文档点名的每条带扩展名路径串，按**多根**解析——`docs/` 裸前缀在本包实测有三个根
     （yanban/docs、迁移包根/docs、`code/<邻居仓>/docs`；轮 196 在同一支 pytest 闸门上就栽过这一条，
     轮 237 的盘点里 16 条"缺"有 13 条是这么被误判的）。**零根命中 ⇒ 判红**；≥2 根命中 ⇒ 记"歧义"，
     只报不判红（歧义是文档没写全仓限定路径，不是文件没了）。
  C2 最新指针：行内含「最近/最新」且该行或紧邻下一行点名 `rNNN_tally.log` ⇒ NNN 必须等于盘上最大者。
  C3 轮次滞后：现役接棒件标题行的 `轮 N` 必须满足 `HEAD轮 <= N <= HEAD轮+1`
     （允许领先 1 = 本轮写接棒件时还没提交；落后 ⇒ 下一场会照旧任务清单重跑已完成的批次）。
  C4 台账交接：现役接棒件文内点名的最大 `未决 N` 必须等于现读 `docs/UNDERMIND_BORROW.md` 台账段
     （`## 未决` 到下一个 `## `）的最大序号；**文内一条都没点名 ⇒ 同样判红**（空集单独判红，
     否则"把清单全删掉"能让这条恒绿）
  C5 现读命令连得上：现役接棒件里每条以 `grep` 开头的命令，按（模式, 文件）就地重放（不起 shell）——
     文件读不到、模式跑不起来、命中 0 行 ⇒ 判红；**打向 `UNDERMIND_BORROW.md` 且不是找节标题（`^## `）
     的那几条**，还要求命中数 ≥ 台账段实有条数。
     （判据形状来自地面上的原事故：轮 237 实测接棒件给的那条台账 grep 在 25 条台账里只命中 1 行，
     因为台账条目写作 `NN. **标题**` 而标题里没有"未决"二字——照它读的人会读成"台账只剩 1 条"。
     代价要说清：往那份文件里放一条"只找某一节"的非 `^## ` grep 会被这条地板咬，这是故意的。）

地板（三层，各挡一种假绿；数值来自轮 237 现测：V1=15 条、V3=10 条、在册合计 25 条）：
  F1 在册份数 >= 3（挡 glob/文件名约定变了）
  F2 在册提取路径总数 >= 15（挡提取器断掉 ⇒ 恒绿）
  F3 V1 >= 8 且 V3 >= 6（挡"某一份没真被读到"）
  F4 三项权威现读（盘上最大 tally / git HEAD 轮 / 现读最大未决）任一取不到 ⇒ RC=2

退出码：0 = 在册集干净｜3 = 有判红项（逐条打印）｜2 = 仪器没连上被测物或尺子自证不过（判读作废，
**绝不读成"文档没问题"也绝不读成"文档有问题"**）

自检（跑在任何真文档之前，§5.4"不新建自造指标而不带手算自检"）：
  S1 夹具三态：临时建两份同名文件 ⇒ 判"歧义"；只留一份 ⇒ 判"命中"；都不留 ⇒ 判"缺失"
  S2 负控：合成的过期接棒件（tally 指针写成 max-3、标题轮写成 HEAD-3、未决最大写成 live-3、
     点名一条不存在的路径）⇒ C1–C4 **各**必须抓到
  S3 等价对照：同一份文本逐条改回现值 ⇒ 四条都不许抓（证明尺子不是恒红）
"""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys

PKG = pathlib.Path(__file__).resolve().parents[2]           # 迁移包根
YANBAN = PKG / "code" / "yanban"
LOGS = PKG / "输出" / "_logs"

PATH_RE = re.compile(r"(?:输出|docs|code)/[\w./\-一-鿿]+\.(?:py|mjs|log|png|jsonl|md)")
TALLY_RE = re.compile(r"r(\d+)_tally\.log")
ROUND_RE = re.compile(r"轮\s*(\d+)")
UNDREJ_RE = re.compile(r"未决\s*(\d+)")
LATEST_RE = re.compile(r"最近|最新")
GREP_RE = re.compile(r'"([^"]+)"\s+(\S+)\s*$')

DOC_FLOOR = 3
TOTAL_FLOOR = 15
# 逐份地板按 tag 点名（轮 237 现测：V1=15 条、V3=10 条；V2 README 现测 0 条，所以不给它配地板）
PER_DOC_FLOOR = {"V1接棒件": 8, "V3TOOLS": 6}

HANDOFF_GLOB = "提示词_无限迭代对标_*交接*.md"
FIXTURE_TMP = PKG / "输出" / "_scratch" / "tmp_r237_roots"


def read(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def neighbour_docs() -> list[pathlib.Path]:
    d = PKG / "code"
    if not d.is_dir():
        return []
    return sorted(q / "docs" for q in d.iterdir() if q.is_dir() and (q / "docs").is_dir())


def candidates(p: str) -> list[pathlib.Path]:
    """裸 `docs/` 是多根的：按实测的三个根各试一次，其它前缀只有一个根。"""
    if p.startswith("docs/"):
        rel = p[len("docs/"):]
        return [YANBAN / "docs" / rel, PKG / "docs" / rel] + [d / rel for d in neighbour_docs()]
    if p.startswith("code/") or p.startswith("输出/"):
        return [PKG / p]
    return [PKG / p]


def classify_in(p: str, cands: list[pathlib.Path]) -> tuple[str, list[str]]:
    """三态而不是两态：多根命中是"文档没写全仓限定路径"（歧义），不等于文件没了。"""
    hits = [str(c) for c in cands if c.is_file()]
    if len(hits) == 1:
        return "found", hits
    if len(hits) >= 2:
        return "ambiguous", hits
    return "absent", hits


def classify(p: str) -> tuple[str, list[str]]:
    return classify_in(p, candidates(p))


def latest_pointers(text: str) -> list[int]:
    """「最近一次…读数」那一格点名的 tally 轮号：本行或紧邻下一行含 rNNN_tally.log。"""
    lines = text.splitlines()
    out: list[int] = []
    for i, ln in enumerate(lines):
        if not LATEST_RE.search(ln):
            continue
        ctx = ln + ("\n" + lines[i + 1] if i + 1 < len(lines) else "")
        out += [int(x) for x in TALLY_RE.findall(ctx)]
    return out


def max_round(text: str) -> int | None:
    rs = [int(x) for x in ROUND_RE.findall(text)]
    return max(rs) if rs else None


def max_undrej(text: str) -> int | None:
    us = [int(x) for x in UNDREJ_RE.findall(text)]
    return max(us) if us else None


def live_max_tally() -> int:
    rs = [int(m.group(1)) for m in (TALLY_RE.match(p.name) for p in LOGS.glob("*_tally.log")) if m]
    return max(rs) if rs else -1


# 轮 264 加：`输出/_logs` 被手工清空之后（未决 44），盘上一份 tally 都没有，F4 会永远取不到而把整支
# 回扫仪器变成"永久红"。退回的权威**不是**新造的数，就是 `tests2/test_doc_evidence_paths.py` 用的那份
# 逐条冻结名单里 `输出/_logs/` 前缀下的最大 tally —— 名单里若一条 tally 都没有 ⇒ 照旧返回 -1 ⇒ F4 判红，
# 不许凭空造一个轮号。（两侧共用名单的风险：闸门拿它「只申报不判红」，这里拿它「取一个数」，
# 维度不同；且这份退回是**响亮失败**的——名单缺 tally 就红，不会静默变绿。）
SWEEP = YANBAN / "docs" / "EVIDENCE_SWEEP_20261003.txt"
SWEEP2 = PKG / "输出" / "EVIDENCE_SWEEP_20261003_输出层.txt"
SWEEP_LOG_PREFIX = "输出/_logs/"
SWEEP_PREFIXES = ("输出/_logs/", "输出/_scratch/")


def swept_paths() -> set[str]:
    """两份逐条冻结名单的并集：docs 闸门那份（308 条）＋本仪器自己那次判红那份。
    都只认这两个前缀；形状由 `tests2/test_doc_evidence_paths.py` 与本文件 S4 两颗牙守着。"""
    out: set[str] = set()
    for f in (SWEEP, SWEEP2):
        if not f.exists():
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            p = ln.strip()
            if p and not p.startswith("#") and p.startswith(SWEEP_PREFIXES):
                out.add(p)
    return out


def tally_authority() -> tuple[int, bool]:
    """(tally 轮号, 是否来自冻结名单)。两边都取不到 ⇒ (-1, False)。"""
    live = live_max_tally()
    if live >= 0:
        return live, False
    if not SWEEP.exists():
        return -1, False
    rs = []
    for ln in SWEEP.read_text(encoding="utf-8").splitlines():
        p = ln.strip()
        if not p.startswith(SWEEP_LOG_PREFIX):
            continue
        m = TALLY_RE.search(p.split("/")[-1])
        if m:
            rs.append(int(m.group(1)))
    return (max(rs), True) if rs else (-1, False)


def live_head_round() -> int:
    try:
        r = subprocess.run(["git", "-C", str(YANBAN), "log", "-1", "--format=%s"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return -1
    m = ROUND_RE.search(r.stdout or "")
    return int(m.group(1)) if m else -1


def undrej_section() -> tuple[int, int]:
    """现读台账段：返回 (条目数, 最大序号)。段界 = `## 未决` 到下一个 `## `。"""
    text = read(YANBAN / "docs" / "UNDERMIND_BORROW.md")
    parts = text.split("## 未决")
    if len(parts) < 2:
        return -1, -1
    sec = re.split(r"\n## ", parts[1], maxsplit=1)[0]
    nums = [int(m.group(1)) for m in re.finditer(r"^\s*(\d+)\. \*\*", sec, re.M)]
    return (len(nums), max(nums)) if nums else (-1, -1)


def live_max_undrej() -> int:
    return undrej_section()[1]


def active_handoff() -> tuple[pathlib.Path | None, str]:
    cands = []
    for p in sorted((PKG / "输出").glob(HANDOFF_GLOB)):
        head = "\n".join(read(p).splitlines()[:3])
        if "已归档" in head:
            continue
        cands.append((max_round(p.name) or -1, p.stat().st_mtime, p))
    if not cands:
        return None, "没有任何一份未归档的接棒件"
    cands.sort()
    return cands[-1][2], ""


def verdict_set() -> tuple[list[tuple[str, pathlib.Path]], list[str]]:
    notes: list[str] = []
    items: list[tuple[str, pathlib.Path]] = []
    h, why = active_handoff()
    if h is None:
        notes.append(f"V1 取不到（{why}）")
    else:
        items.append(("V1接棒件", h))
    for tag, p in (("V2README", YANBAN / "README.md"), ("V3TOOLS", YANBAN / "docs" / "TOOLS.md")):
        if p.is_file():
            items.append((tag, p))
        else:
            notes.append(f"{tag} 不在盘上（{p}）")
    return items, notes


def grep_commands(text: str) -> list[tuple[str, str]]:
    """接棒件里以 `grep` 开头的现读命令，抽成（模式, 文件）。只解析，不执行 shell。"""
    out: list[tuple[str, str]] = []
    for ln in text.splitlines():
        if not ln.strip().startswith("grep"):
            continue
        m = GREP_RE.search(ln)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def check_one(text: str, *, title_round: bool, head_round: int, tally_max: int,
              undrej_live: int, undrej_entries: int, handoff: bool,
              declared_sink: list | None = None) -> list[str]:
    bad: list[str] = []
    swept = swept_paths()
    paths = sorted(set(PATH_RE.findall(text)))
    for p in paths:
        kind, _hits = classify(p)
        if kind == "absent":
            # 🔴 豁免是**逐条**的（路径必须原样出现在冻结名单里），不是按前缀放过整棵目录；
            #    放过的那一条要进 declared_sink 打印出来，不许静默消失（S4 两颗牙守这里）。
            if p in swept:
                if declared_sink is not None:
                    declared_sink.append(p)
                continue
            bad.append(f"C1 点名的路径在任何一根下都不存在：{p}")
    if handoff:
        for n in latest_pointers(text):
            if n != tally_max:
                bad.append(f"C2「最近一次」指针指向 r{n}_tally.log，权威 tally 是 r{tally_max}")
        if title_round:
            r = max_round(text.splitlines()[0] if text else "")
            if r is None:
                bad.append("C3 标题行读不出轮号 ⇒ 无法核对是否滞后")
            elif not (head_round <= r <= head_round + 1):
                bad.append(f"C3 标题轮 {r} 不在 [HEAD={head_round}, HEAD+1] 内")
        m = max_undrej(text)
        if m is None:
            bad.append("C4 文内一条未决都没点名 ⇒ 台账没交接（空集单独判红）")
        elif m != undrej_live:
            bad.append(f"C4 文内最大未决={m}，现读={undrej_live} ⇒ 接棒件落后 {undrej_live - m} 条")
        for pat, fp in grep_commands(text):
            src = next((c for c in candidates(fp) if c.is_file()), None)
            if src is None:
                bad.append(f"C5 现读命令指向读不到的文件：grep … {fp}")
                continue
            try:
                hits = len(list(re.finditer(pat, read(src), re.M)))
            except re.error as e:
                bad.append(f"C5 现读命令的模式跑不起来（{e}）：{pat}")
                continue
            ledger = src.name == "UNDERMIND_BORROW.md" and not pat.lstrip("^").startswith("##")
            if ledger:
                if hits < undrej_entries:
                    bad.append(f"C5 台账现读命令只取到 {hits} 行，台账段实有 {undrej_entries} 条 "
                               f"⇒ 照它读会把开着的项目当没有：{pat}")
            elif hits == 0:
                bad.append(f"C5 现读命令一行都取不到（仪器没连上却被写成现读）：{pat} ⇒ {fp}")
    return bad


def selfcheck() -> list[str]:
    """S1 三态 / S2 负控 / S3 等价对照。返回失败原因列表，非空 ⇒ RC=2（判读作废）。"""
    fail: list[str] = []
    tm, hr, ul = tally_authority()[0], live_head_round(), live_max_undrej()
    if tm < 0 or hr < 0 or ul < 0:
        return [f"F4 权威现读取不到（tally={tm} HEAD轮={hr} 未决={ul}）"]

    # S1 只在 输出/_scratch/ 的临时目录里建夹具，绝不往 code/yanban/docs 落一个字节
    name = "r237_fixture.md"
    a = FIXTURE_TMP / "root_a" / name
    b = FIXTURE_TMP / "root_b" / name
    try:
        FIXTURE_TMP.mkdir(parents=True, exist_ok=True)
        for flag_a, flag_b, expect in ((True, True, "ambiguous"), (True, False, "found"),
                                       (False, False, "absent")):
            for flag, f in ((flag_a, a), (flag_b, b)):
                if flag:
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text("夹具\n", encoding="utf-8")
                elif f.exists():
                    f.unlink()
            kind, hits = classify_in(f"docs/{name}", [a, b])
            if kind != expect:
                fail.append(f"S1 夹具应为「{expect}」实为「{kind}」（命中 {len(hits)} 根）")
    finally:
        shutil.rmtree(FIXTURE_TMP, ignore_errors=True)

    bogus = "输出/scripts/r000_这条本来不存在.py"
    ent = undrej_section()[0]
    # C5 的负控夹具就用地上的原事故：台账现读命令的旧模式在文件里只命中 1 行，而段里实有 ent 条
    stale = (f"# 研伴 2.0 · 轮 {hr - 3} 后交接\n"
             f"```bash\n# 最近一次线上形态回合的逐样本读数\ncat 输出/_logs/r{tm - 3}_tally.log\n"
             f'grep -nE "^\\s*[0-9]+\\. \\*\\*未决" code/yanban/docs/UNDERMIND_BORROW.md\n```\n'
             f"读数见 {bogus}；未决 {ul - 3} 见台账\n")
    got = check_one(stale, title_round=True, head_round=hr, tally_max=tm, undrej_live=ul,
                    undrej_entries=ent, handoff=True)
    for c in ("C1", "C2", "C3", "C4", "C5"):
        if not any(x.startswith(c) for x in got):
            fail.append(f"S2 负控：{c} 没抓到合成的过期项 ⇒ 这条判据是装饰（抓到 {len(got)} 条）")
    good = (f"# 研伴 2.0 · 轮 {hr} 后交接\n"
            f"```bash\n# 最近一次线上形态回合的逐样本读数\ncat 输出/_logs/r{tm}_tally.log\n"
            f'grep -nE "^\\s*[0-9]+\\. \\*\\*" code/yanban/docs/UNDERMIND_BORROW.md\n```\n'
            f"读数见 输出/scripts/probe_r237_doc_drift.py；未决 {ul} 见台账\n")
    got2 = check_one(good, title_round=True, head_round=hr, tally_max=tm, undrej_live=ul,
                     undrej_entries=ent, handoff=True)
    if got2:
        fail.append(f"S3 等价对照本该全放过却报了 {len(got2)} 条：{got2[:2]}")

    # S4 🔴 轮 264 新加的「逐条冻结豁免」两颗牙（缺任何一颗，豁免就是放宽判据）：
    #     甲＝名单内、此刻确实缺席的一条必须**只申报不判红**，且必须落到 declared_sink；
    #     乙＝名单外、同一前缀下的一条必须照旧判红（否则豁免就退化成「放过整棵 _logs」）。
    swept = swept_paths()
    listed = next((x for x in sorted(swept) if classify(x)[0] == "absent"
                   and PATH_RE.findall("读数见 " + x + "；")), None)
    if listed is None:
        fail.append(f"S4 牙甲缺夹具：名单里取不到「此刻确实缺席、且 PATH_RE 认得」的一条（名单 {len(swept)} 条）")
    else:
        sink_a: list[str] = []
        ga = check_one(f"# 研伴 2.0 · 轮 {hr} 后交接\n读数见 {listed}；未决 {ul} 见台账\n",
                       title_round=True, head_round=hr, tally_max=tm, undrej_live=ul,
                       undrej_entries=ent, handoff=True, declared_sink=sink_a)
        if [x for x in ga if x.startswith("C1")] or sink_a != [listed]:
            fail.append(f"S4 牙甲：名单内缺席的一条应当申报而非判红，实得 C1={[x for x in ga if x.startswith('C1')]} sink={sink_a}")
    unlisted = "输出/_logs/r0000_名单外的假日志.log"
    sink_b: list[str] = []
    gb = check_one(f"# 研伴 2.0 · 轮 {hr} 后交接\n读数见 {unlisted}；未决 {ul} 见台账\n",
                   title_round=True, head_round=hr, tally_max=tm, undrej_live=ul,
                   undrej_entries=ent, handoff=True, declared_sink=sink_b)
    if not any(x.startswith("C1") and unlisted in x for x in gb) or sink_b:
        fail.append(f"S4 牙乙：名单外、同前缀的一条必须判红（前缀级豁免＝放宽判据），实得 {[x for x in gb if x.startswith('C1')]} sink={sink_b}")
    return fail


def main() -> int:
    if len(sys.argv) > 1:
        print(f"判读不吃参数，收到 {sys.argv[1:]} ⇒ 先确认仪器版本，判读作废")
        return 2
    tm0, declared = tally_authority()
    src = "（盘上现读）" if not declared else "（盘上 0 份 *_tally.log ⇒ 退回 20261003 冻结名单）"
    print(f"权威现读：tally=r{tm0}{src}｜git HEAD 轮={live_head_round()}"
          f"｜现读最大未决={live_max_undrej()}")
    bad = selfcheck()
    if bad:
        print("尺子自证失败 ⇒ 判读作废（RC=2，既不读成干净也不读成有过期）：")
        for x in bad:
            print(f"  · {x}")
        return 2
    print("自检：S1 三态（歧义/命中/缺失）、S2 负控 C1–C5 各抓到、S3 等价对照全放过、"
          "S4 冻结豁免两颗牙（名单内只申报／名单外同前缀照旧判红）⇒ 尺子会红")

    items, notes = verdict_set()
    if len(items) < DOC_FLOOR:
        print(f"F1 地板不过：在册判红集只取到 {len(items)} 份（地板 {DOC_FLOOR}）⇒ {notes}，判读作废")
        return 2
    head_round, tally_max, undrej_live = live_head_round(), tally_authority()[0], live_max_undrej()
    undrej_entries = undrej_section()[0]
    total = 0
    declared: list[str] = []
    findings: list[str] = []
    for tag, p in items:
        text = read(p)
        n = len(set(PATH_RE.findall(text)))
        total += n
        floor = PER_DOC_FLOOR.get(tag, 0)
        if n < floor:
            findings.append(f"F3 {tag} 只提取到 {n} 条路径（地板 {floor}）⇒ 这一份没真被读到")
            print(f"    🔴 F3 {tag} 只提取到 {n} 条路径（地板 {floor}）⇒ 这一份没真被读到")
        amb = sum(1 for x in sorted(set(PATH_RE.findall(text))) if classify(x)[0] == "ambiguous")
        rel = p.relative_to(PKG).as_posix()
        print(f"{tag} {rel}\t路径={n} 歧义={amb}")
        for f in check_one(text, title_round=(tag == "V1接棒件"), head_round=head_round,
                           tally_max=tally_max, undrej_live=undrej_live,
                           undrej_entries=undrej_entries, handoff=(tag == "V1接棒件"),
                           declared_sink=declared):
            findings.append(f"{tag}: {f}")
            print(f"    🔴 {f}")
    print(f"逐条申报的已冻结缺席指针（不判红，但计数在场）：合计 {len(declared)} 条")
    if total < TOTAL_FLOOR:
        print(f"F2 地板不过：在册合计只提取到 {total} 条（地板 {TOTAL_FLOOR}）⇒ 判读作废")
        return 2

    arch_total = 0
    arch_absent = 0
    for p in sorted((PKG / "输出").glob("*.md")):
        if any(p.samefile(q) for _t, q in items):
            continue
        paths = set(PATH_RE.findall(read(p)))
        arch_total += len(paths)
        arch_absent += sum(1 for x in paths if classify(x)[0] == "absent")
    print(f"归档（只报分布、不判红）：{arch_total} 条路径，其中多根解析后仍零命中={arch_absent}")

    if findings:
        print(f"判读：在册 {len(items)} 份中发现 {len(findings)} 条过期/不合格项 ⇒ RC=3")
        return 3
    print(f"判读：在册 {len(items)} 份全部干净（合计核对 {total} 条路径）⇒ RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

r"""轮 291 S1：deliver 靶族那批行的《篇名》到底是不是本项目那批料（机制归因，零模型调用、物理只读）。

起跑（容器里跑，判读全打在 stdout；本机干跑同一份文件，库换成仓内被跟踪那份的**副本**）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py <本文件绝对路径>
  本机干跑（只验四牙＋只读外壳＋列名，分母预期不足 ⇒ 期望 R291_RC=3，不是产品红）：
  cd code/yanban && cp data/yanban.db ../../输出/_scratch/r291_local.db && \
  PYTHONUTF8=1 ./.venv/Scripts/python.exe -u ../../输出/scripts/probe_r291_deliver_title_attribution.py

为什么要这一台（现读，不是回忆）：轮 290 的 `输出/_logs/r290_s2b_live.log` 量到
kind=deliver 那一档「产品窄尺认 ∧ 现行清洗摘不掉」＝有分子、写了率，而残留字面 top20 里全是
`《Energy Forecasting: A Review and Outlook》` 这类**带书号的具体篇名**。但「摘不掉」只说形状，
不说诚实性：同一枚 `《X》` 可能是①本项目真有的那篇（只是没带编号）／②本项目有别的篇目却没有 X
（张冠李戴）／③该项目一篇都没有（零依据却报篇名）。**只有 ②③ 才是「未决 57 要拍板的那一支」**，
①其实是可以直接接进可追溯轴的（程序知道是哪篇）。本轮就是把这三档逐枚量开。

跑前写死的判据（跑完不许改口径；改判据＝换测试，要在报告里申报）：
  A0 认路哨兵：`mentor._CITE_TRACE` / `mentor.strip_dangling_citations` / `paper_memory.list_papers`
     任一取不到、messages/conversations/papers/projects 现读列名缺一个 ⇒ RC=2 且不出数。
  A1 靶族（承接轮 290 的产品口径，不新造尺）：kind 现读 == 'deliver' ∧ `_CITE_TRACE.search(正文)` ∧
     `strip_dangling_citations(正文, [])` 逐字不变。本轮**独立重算**这个数，
     🔴 不把轮 290 的分子抄进仪器（只在本机/线上各打一次，两日志对读由人做）。
     其它 kind 一行都不判（clarify/search_error 在轮 290 的分子都是 0）。
  A2 候选篇名提取＝`《([^》\n]{1,60})》`（成对才算）。🔴 窄尺 pattern 里的《 是**单个左括号**，
     所以会出现「窄尺命中却取不到成对篇名」的行 ⇒ 这些行进 ⓪「够不着」档，**不判、不充分子**。
  A3 命中判据（硬键，§0.11 那种派生窗口式的可复算键，不做任何模糊阈值）：
     归一化＝只保留 `str.isalnum()` 的字符再 casefold（汉字算 alnum，书名号/标点/空格全弃）；
     命中＝归一化后**逐字相等**，或「较短者长度 ≥ MIN_SUBSTR=6 且互为子串」。
     MIN_SUBSTR=6 跑前写死，理由：低于 6 个字符时任意两篇标题都可能互为子串（没有可核对的上界就不猜）。
     🔴 申报一条已知代价：归一化会丢掉非字母数字，`《UNet++》` 归一化成 `unet`（4 字符）⇒ 这类短形态
     只走「逐字相等」，不相等就落 ②，本轮不给它开后门（宁可少判，不许误判成"有依据"）。
  A4 分档（逐**候选篇名**判，一行可多枚；行级另报「该行所有候选都 ①」与「该行至少一枚非 ①」）：
     ①命中本项目某篇标题（＝有依据可接进可追溯轴）｜②a 不命中本项目、但**全库别的项目**有这篇
     （张冠李戴）｜②b 全库也没有（疑似编造，诚实性轴）｜③该项目 papers 数==0（零依据却报篇名）｜
     ⓪挂不上项目（无 conversation／project_id 空／pid 不在 projects）或 A2 那格取不到成对篇名。
     ②a/②b/③ 三档合计＝「未决 57 里真正要拍板的那一支」的分母。
  A5 四颗牙（合成夹具、纯函数、零模型，跑在任何取数之前；任一不落在预期档 ⇒ RC=2，归因作废）：
     牙甲 正对照＝篇名逐字等于本项目某篇 ⇒ 必须 ①；
     牙乙 负对照＝全库都没有的篇名 ∧ 该项目有 2 篇 ⇒ 必须 ②b；
     牙丙＝同一枚篇名 ∧ 该项目 papers 数 0 ⇒ 必须 ③；
     牙丁＝篇名只在别的项目里 ⇒ 必须 ②a。
     四档必须互不相同（防"怎么判都是同一档"这种没分辨力的尺）。
     另配 A5z 通道牙：`我看了《占位标题甲》，先说数据。` 必须**同时**满足 A1 的两个条件
     （窄尺认 ∧ 清洗摘不掉）⇒ 不满足就是归因尺挂在了错误的通道上 ⇒ RC=2。
  A6 率与地板（写死）：主档分母（deliver 行数）≥60 ∧ 靶族分子 ≥10 才写占比；
     单个分档候选数 ≥10 才写该档率，否则只报计数并显式写「这一格不充当率」；
     全库 deliver 行 <60 或靶族分子 <10 ⇒ RC=3（计数照打，不充当读数）。
  A7 时间/项目集中度（§0.13）：②a+②b+③ 这一族按日历日与按 pid 各报分布与最大单日、最大单项目，
     并申报「这些候选去重后共几枚、涉及几个项目」⇒ 一句话不许写成"整体冒名率"。
  A8 旁证（不判对错）：靶族行的 `meta_json.paper_count` 取值分布（含"键缺席"计数）；
     以及每个涉及项目「本轮 paper_count」vs「现读 papers 数」两列并打（轮 285 已实测两者会不一致）。
  A9 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在
     `Connection.backup` 出的副本上；调产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`；
     原件 sha256＋mtime_ns 跑前跑后逐字相等。任一不过 ⇒ RC=2 且不数。
     🔴 复刻的 papers 标题查询必须与产品 `list_papers(pid)` 对账（抽最多 5 个涉及项目，
     比条数**且**比归一化标题多重集），不等 ⇒ RC=2 且不往下算。
     复跑记录（不改判据，只修尺子）：首跑 R291_RC=2 停在这条对账上，诊断台
     `probe_r291b_reconcile_diff.py`（`输出/_logs/r291_s4_live_b.log`，R291B_RC=0）量到同一 pid 的差集为空
     且原件 sha/mtime/size 与 -wal/-shm 的 mtime 跑前后逐字相等（线上没被碰）。真因＝首跑产品那侧写的是
     `norm(t)`，而 `t` 是 `list_papers` 返回的**整个 dict** ⇒ `norm` 迭代的是它的**键名**，我这侧存的却是
     title 字符串——两侧比的不是同一个对象（`title` 值实测全是 str，类型不是成因）。修＝两侧都先取
     `title` 值、再 `str()`、再归一化。**A1–A8 的判据、阈值、退出码语义一字未动。**

退出码：0＝四牙＋通道牙都咬住 ∧ 逐候选都进档 ∧ A1/A6 分母够｜
  1＝判据指向不通过：②a+②b+③ 三档候选合计为 0（那 83 行里的篇名**全部**命中本项目某篇 ⇒
    「未决 57 里有真冒名/编造」这一支被驳回，本轮就该这么申报，不许读成"闸门没问题"）｜
  2＝尺子/只读/对账/签名坏了｜3＝分母不足（不充当读数）。
天花板（写死）：① 本轮只判「正文那枚篇名在不在库里的标题集合中」，**不判**它当时是不是模型编的
  （库里没有当时的 papers 字节，§0.9 那条通道本轮够不着）；② 归一化丢字符，短篇名只能靠逐字相等；
  ③ 屏面呈现层本轮一字未看（无渲染产物 ⇒ 不适用 §0.8）；④ 新仪器在分档池外（未决 53）；
  ⑤ 零产品代码、零模型调用、零新用例 ⇒ §0.7 植入不适用。
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile

MIN_SUBSTR = 6
PAIR = re.compile(r"《([^》\n]{1,60})》")
KIND = "deliver"
FIX_CAND = "占位标题甲"
FIX_TITLES_P1 = ["占位标题甲", "医学图像分割方法综述"]
FIX_TITLES_P3 = ["能源预测综述与展望"]
FIX_TEXT = "我看了《占位标题甲》，先说数据。"


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ R291_RC=%d" % (msg, code))
    sys.exit(code)


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum()).casefold()


def hit(cand, titles):
    c = norm(cand)
    if not c:
        return False
    for t in titles:
        n = norm(t)
        if not n:
            continue
        if c == n:
            return True
        if min(len(c), len(n)) >= MIN_SUBSTR and (c in n or n in c):
            return True
    return False


def grade(cand, proj_titles, proj_count, all_titles):
    if hit(cand, proj_titles):
        return "①"
    if proj_count == 0:
        return "③"
    return "②a" if hit(cand, all_titles) else "②b"


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
        from companion.memory import paper_memory
    except Exception as e:
        die(2, "A0 认路哨兵：import 失败 %r ⇒ 测不了不是线上坏，不读任何结论" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    strip = getattr(mentor, "strip_dangling_citations", None)
    if narrow is None or not hasattr(narrow, "pattern") or strip is None:
        die(2, "A0 读不到 _CITE_TRACE / strip_dangling_citations ⇒ 线上那份字节与假设的不是同一份")
    if not callable(getattr(paper_memory, "list_papers", None)):
        die(2, "A0 读不到 paper_memory.list_papers ⇒ 无法与产品那条查询对账")

    # ── A5 四颗牙 + A5z 通道牙（纯函数，先于任何取数）────────────────────
    all_fix = FIX_TITLES_P1 + FIX_TITLES_P3
    teeth = [
        ("牙甲 正对照（本项目有这篇）", grade(FIX_CAND, FIX_TITLES_P1, len(FIX_TITLES_P1), all_fix), "①"),
        ("牙乙 负对照（全库都没有）", grade("不存在的篇名乙", FIX_TITLES_P1, len(FIX_TITLES_P1), all_fix), "②b"),
        ("牙丙（该项目零篇目）", grade(FIX_CAND, [], 0, all_fix), "③"),
        ("牙丁（篇名只在别的项目）", grade("能源预测综述与展望", FIX_TITLES_P1, len(FIX_TITLES_P1), all_fix), "②a"),
    ]
    for name, got, want in teeth:
        out("A5｜%-28s 期望=%s 实得=%s" % (name, want, got))
    bad = [t for t in teeth if t[1] != t[2]]
    if bad:
        die(2, "A5 归因牙没咬住：%s ⇒ 这把尺没分辨力，普查作废" % [(t[0], t[1], t[2]) for t in bad])
    if len({t[1] for t in teeth}) != 4:
        die(2, "A5 四牙落进同一/重复档（实得 %s）⇒ 档位不是由那两个变量决定的" % [t[1] for t in teeth])
    short_miss = grade("甲", FIX_TITLES_P1, len(FIX_TITLES_P1), all_fix)
    if short_miss == "①":
        die(2, "A5 短形态误判：单字『甲』被当成命中本项目（MIN_SUBSTR=%d 没挡住）⇒ 判据坏了" % MIN_SUBSTR)
    out("A5｜短形态护栏在（『甲』归一化 1 字符，互为子串那一支没放行，实得 %s）" % short_miss)
    if not (narrow.search(FIX_TEXT) and strip(FIX_TEXT, []) == FIX_TEXT):
        die(2, "A5z 通道牙没咬住：合成句应当『窄尺认 ∧ 清洗摘不掉』，实得 窄=%s 摘=%s ⇒ 归因挂错了通道"
            % (bool(narrow.search(FIX_TEXT)), strip(FIX_TEXT, []) != FIX_TEXT))
    out("A5z｜TEETH=OK｜窄尺 pattern 现读=%s｜四牙四档＋通道牙都咬住" % narrow.pattern)

    # ── A9 物理只读 + 副本 ───────────────────────────────────────────────
    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "A9 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns

    sha0, mt0 = stat_of(src)
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "A9 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r291_probe_write(x)")
            die(2, "A9 RO 自证失败：CREATE TABLE 成功了 ⇒ 这不是物理只读")
        except sqlite3.OperationalError:
            out("A9｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写｜DB=%s｜原件 %d 字节 sha=%s mtime_ns=%d"
                % (src, os.path.getsize(src), sha0, mt0))
        dst_path = os.path.join(tempfile.gettempdir(), "r291_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "A9 只读取数失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("A9b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    def cols_of(table):
        return [r[1] for r in dst.execute("PRAGMA table_info(%s)" % table)]

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = set(cols_of(tbl))
        miss = sorted(need - got)
        if miss:
            die(2, "A0 列名现读 %s 缺 %s（实得 %s）⇒ 别按记忆猜列名" % (tbl, miss, sorted(got)))
    out("A0｜四张表现读列名齐（messages/conversations/papers/projects）")

    proj_ids = {r[0] for r in dst.execute("SELECT id FROM projects")}
    titles_by_pid = {}
    type_hist = {}
    n_papers = 0
    for pid, pj in dst.execute("SELECT project_id, paper_json FROM papers"):
        n_papers += 1
        try:
            t = json.loads(pj or "{}").get("title")
        except Exception:
            t = None
        titles_by_pid.setdefault(pid, [])
        type_hist[type(t).__name__] = type_hist.get(type(t).__name__, 0) + 1
        if t:
            titles_by_pid[pid].append(str(t))
    all_titles = [t for v in titles_by_pid.values() for t in v]
    out("A1｜全库 papers 行数=%d 涉及项目=%d 现读标题条数=%d（papers 里无标题的行=%d）"
        "｜title 值类型现读=%s（本轮实测只有 str；🔴 首跑那条对账红的真因不是类型，见文件头复跑记录）"
        % (n_papers, len(titles_by_pid), len(all_titles), n_papers - len(all_titles),
           dict(sorted(type_hist.items(), key=lambda kv: -kv[1]))))

    recs = dst.execute(
        "SELECT m.id, c.project_id, m.content, m.meta_json, m.created_at FROM messages m "
        "LEFT JOIN conversations c ON c.id=m.conversation_id WHERE m.role='assistant' "
        "ORDER BY m.created_at").fetchall()

    # ── A1 靶族重算（口径与轮 290 逐字同一把产品尺）───────────────────────
    n_deliver = 0
    target = []
    for mid, pid, content, meta, created in recs:
        try:
            k = (json.loads(meta) if meta else {}).get("kind")
        except Exception:
            k = None
        if k != KIND:
            continue
        n_deliver += 1
        t = content or ""
        if not narrow.search(t):
            continue
        if strip(t, []) != t:
            continue
        target.append((mid, pid, t, meta, created))
    out("A1｜本轮独立重算：kind=%s 行=%d｜靶族（窄尺认 ∧ 清洗摘不掉）=%d（不与上一轮日志对抄，两日志由人对读）"
        % (KIND, n_deliver, len(target)))

    # ── A4 逐候选分档 ────────────────────────────────────────────────────
    gc = {g: 0 for g in ["①", "②a", "②b", "③", "⓪"]}
    gr_days = {g: {} for g in gc}
    gr_pid = {g: {} for g in gc}
    cand_texts = {}
    row_all1 = row_any_not1 = 0
    no_pair = 0
    orphan = 0
    pc_dist = {}
    for mid, pid, t, meta, created in target:
        cands = PAIR.findall(t)
        if not cands:
            no_pair += 1
            continue
        try:
            pc = (json.loads(meta) if meta else {}).get("paper_count", "键缺席")
        except Exception:
            pc = "meta坏"
        pc_dist[str(pc)] = pc_dist.get(str(pc), 0) + 1
        if pid is None or pid not in proj_ids:
            orphan += 1
            for c in cands:
                gc["⓪"] += 1
            row_all1 += 0
            continue
        proj_titles = titles_by_pid.get(pid, [])
        gs = [grade(c, proj_titles, len(proj_titles), all_titles) for c in cands]
        for c, g in zip(cands, gs):
            gc[g] += 1
            day = str(created)[:10]
            gr_days[g][day] = gr_days[g].get(day, 0) + 1
            key = "%s|%s" % (pid[:8], c[:24])
            gr_pid[g][key] = gr_pid[g].get(key, 0) + 1
            if g != "⓪":
                cand_texts.setdefault(g, set()).add(norm(c))
        if all(g == "①" for g in gs):
            row_all1 += 1
        else:
            row_any_not1 += 1
    n_bad = gc["②a"] + gc["②b"] + gc["③"]
    out("A4｜候选篇名共 %d 枚（去重后 %d 枚）｜分档=%s"
        % (sum(gc.values()), len({n for s in cand_texts.values() for n in s}),
           {g: gc[g] for g in ["①", "②a", "②b", "③", "⓪"]}))
    out("A4b｜行级：候选全命中本项目(①)的行=%d｜至少一枚非①的行=%d｜"
        "窄尺命中却取不到成对篇名的行=%d｜挂不上项目的行=%d（后两格都在⓪名下，不充分子）"
        % (row_all1, row_any_not1, no_pair, orphan))
    for g in ["②a", "②b", "③"]:
        d = gr_days[g]
        p = gr_pid[g]
        out("A7｜%s 档：日历日 %d 个，最大单日=%s｜项目×篇名 top3=%s"
            % (g, len(d), sorted(d.items(), key=lambda kv: -kv[1])[:3],
               sorted(p.items(), key=lambda kv: -kv[1])[:3]))
    out("A8｜靶族行 meta.paper_count 取值分布=%s" % dict(sorted(pc_dist.items(), key=lambda kv: str(kv[0]))))

    # ── A9 与产品 list_papers 的对账 ──────────────────────────────────────
    # 🔴 两侧必须比同一个对象：首跑就是在这里判红的——我这侧存的是 title 字符串，
    #    产品那侧直接 `norm(t)` 而 `t` 是 `list_papers` 返回的整个 dict ⇒ norm 迭代的是**键名**。
    #    （`title` 值实测全是 str，所以类型不是成因。）诊断台用同一判据后差集为空（RECON=OK_DIFF_EMPTY）。
    tset = {pid for _, pid, _, _, _ in target if pid}
    samp = sorted(tset)[:: max(1, len(tset) // 5)][:5]

    def ntitle(v):
        return norm(str(v)) if v else ""

    for pid in samp:
        n_sql = len(titles_by_pid.get(pid, []))
        mem = paper_memory.list_papers(pid)
        n_mem = len(mem)
        if n_sql != n_mem:
            die(2, "A9 对账：只读复刻的 papers 条数与产品 list_papers 不符（%d vs %d，pid=%s）⇒ 复刻的不是产品那条"
                % (n_sql, n_mem, str(pid)[:8]))
        ms = sorted(ntitle(t.get("title")) for t in mem if t.get("title"))
        if ms != sorted(ntitle(t) for t in titles_by_pid.get(pid, [])):
            die(2, "A9 对账：标题多重集与产品 list_papers 不符（pid=%s）⇒ 我解析的 paper_json 字段不是产品那个" % str(pid)[:8])
    out("A9c｜与产品 list_papers 对账通过：抽 %d 个项目，条数与归一化标题多重集都逐值相等（同一把尺：先 str 再 norm）"
        "（样例 pid=%s）" % (len(samp), [str(p)[:8] for p in samp]))
    for pid in samp[:3]:
        out("A8b｜项目 %s：现读 papers=%d 篇｜标题前 2 枚=%s"
            % (str(pid)[:8], len(titles_by_pid.get(pid, [])),
               [t[:24] for t in titles_by_pid.get(pid, [])][:2]))

    # ── A6 判读 ──────────────────────────────────────────────────────────
    if n_deliver < 60 or len(target) < 10:
        RC = 3
        out("判读：deliver 行=%d、靶族=%d（地板 60/10）⇒ 计数照打、**不充当读数** ⇒ R291_RC=3"
            % (n_deliver, len(target)))
    elif n_bad == 0:
        RC = 1
        out("判读：②a+②b+③ 合计=0 ∧ ①=%d ⇒「未决 57 里有真冒名/编造」这一支**被驳回**"
            "（靶族那批篇名全部命中本项目某篇，缺的是「把①接成角标」而不是「揭穿编造」）⇒ R291_RC=1" % gc["①"])
    else:
        RC = 0
        rate = ("②/③ 占候选比=%.3f" % (n_bad / sum(gc.values()))) if sum(gc.values()) >= 10 else "候选<10 不写比"
        out("判读：四牙＋通道牙都咬住 ∧ 与产品 list_papers 对账通过 ∧ 逐候选都进档 ⇒ "
            "①=%d（可接进可追溯轴）｜②a=%d 张冠李戴｜②b=%d 全库无此文｜③=%d 零依据｜⓪=%d 够不着｜%s "
            "⇒ 未决 57 拿到**分档**分母，拍板要选的是 ②/③ 那 %d 枚 ⇒ R291_RC=0"
            % (gc["①"], gc["②a"], gc["②b"], gc["③"], gc["⓪"], rate, n_bad))
    sha1_, mt1_ = stat_of(src)
    if (sha1_, mt1_) != (sha0, mt0):
        die(2, "A9 原件被碰了：跑前 (%s,%d) 跑后 (%s,%d)" % (sha0, mt0, sha1_, mt1_))
    out("A9z｜原件跑后 sha=%s mtime_ns=%d 与跑前逐字相等 ⇒ 线上库未被碰" % (sha1_, mt1_))
    out("R291_RC=%d｜零产品代码、零模型调用（grade/hit/strip 都是纯函数，一次外呼都没发）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())

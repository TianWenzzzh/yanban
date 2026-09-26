"""轮 147 落档：证据 g143（修复前 / 修复后两段）+ 冻结仪器 + PINNED + G1 计数行 + 日志 + clock。

sha 从磁盘上的冻结字节现算；证据正文是当场捕获的 stdout。
本步**不含部署**（`companion/**` 改了 ⇒ 部署与线上复验由 sync_cloud / check_cloud_drift / 云端复量那条链负责）。
"""
from __future__ import annotations

import hashlib
import pathlib
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
ROOT = MIG / "code" / "yanban"
SCR = MIG / "输出" / "scripts"
EVD = ROOT / "docs" / "evidence"
TEST = ROOT / "tests2" / "test_measure_snapshot.py"
LOG = ROOT / "docs" / "ITERATION_LOG.md"
RT = ROOT / "docs" / "RUNTIME_STATE.md"
WORK = SCR / "probe_topic_guard_shapes.py"
SNAP = ROOT / "tools" / "snapshots" / "measure-20260925j"

G1_OLD = "G1 pytest=332 passed / 5 deselected ✅（2026-09-25 04:1x，轮 139：新测试文件"
G1_NEW = ("G1 pytest=336 passed / 5 deselected ✅（2026-09-25 09:1x，轮 147：壳词闸门修复带来 4 条新测试；"
          "这条采集数闸门第七次派上用场——加完测试的全量跑当场把它判红（文档 332／采集 336），"
          "报错点名「改了用例数没改文档」。旧一轮 04:1x，轮 139：新测试文件")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def norm(s: str) -> str:
    return s.replace("\r\n", "\n").rstrip()


def write_evidence(digest: str) -> None:
    before = norm((SCR / "_r147_before.txt").read_text(encoding="utf-8"))
    after = norm((SCR / "_r147_after.txt").read_text(encoding="utf-8"))
    for tag, body in (("修复前", before), ("修复后", after)):
        if "判读：" not in body:
            raise SystemExit(f"判读：{tag}那一段没有判定行 ⇒ 那场跑得不完整，不落证据（RC=2）")
    head = (
        "# 轮 147：主题壳词闸门的修复前 / 修复后对照——零模型调用、零网络，本机跑\n"
        "# 命令：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe ../../输出/scripts/probe_topic_guard_shapes.py\n"
        f"# 钉住的仪器字节 sha256={digest}（产出的是下面『修复后』那一段）。\n"
        "# 🔴 『修复前』那一段由同一台仪器的**更早一版字节**产出，那版没保住：我在跑完之后就地改了它\n"
        "#    （A 维度的形状守卫、判读归因），改完再没退回旧字节。这与轮 114/131/132 记过的\n"
        "#    「复制工作副本 = 钉一份从没跑过的代码」是同一类错、方向相反（先改后钉）。\n"
        "#    后果说清楚：修复前那一段的两个关键数（A1=0／A2=2、C 含术语 4/8）与它的判读行\n"
        "#    只有本文与迭代日志里这份记录可凭，不能由快照里的字节复算。下不为例：钉之前先算 sha 并写进本文件头。\n"
        "# 三段判据（跑前写死）：A 死支证明（只对修复前那份产品代码可算）｜B 意图对账｜C 用户可见后果。\n"
    )
    body = ("\n\n===== ① 修复前（`_topic_is_shell` 仍是 `len(cjk) < 2 or (…)` 那一句）=====\n"
            + before
            + "\n\n===== ② 修复后（闸门拆成先分流 CJK / 纯拉丁，`_BOILER_LATIN` 那句真正生效）=====\n"
            + after + "\n")
    (EVD / "g143_topic_guard_shell_fix.txt").write_bytes((head + body).encode("utf-8"))
    print(f"证据落盘 g143_topic_guard_shell_fix.txt｜{(EVD / 'g143_topic_guard_shell_fix.txt').stat().st_size} bytes")


LOG_NEW = '''## 轮 147（2026-09-25 08:5x–09:2x）：壳词闸门修好了——它把「中文句里嵌英文术语」整条主题吃掉，而它自己的注释反对这么做

**这条不是轮 146 那句「要不要支持英文」的产品决定。** 轮 146 把闸门判成"按中文形状写死"，
本轮读代码读出**它自己反对这个形状**：`extractor.py:115` 的注释写着「只在壳词表里的拉丁词不能当主题：
实测过 topic=「IEEE 的方向」→ 检索回一堆 MIMO 雷达与 WLAN」，可 `:123` 的实现是
`return len(cjk) < 2 or (not cjk and latin and all(w in _BOILER_LATIN …))`——
第一句在 `cjk` 为空时已经为真，**`_BOILER_LATIN` 那半句永远轮不到**。
受害的是中文学生最普通的说法：「题目是 CRISPR 脱靶检测的深度学习模型」抽出来的候选就是 `CRISPR`，
被当壳词丢掉 ⇒ `topic` 空 ⇒ `ready_for_search` 恒假 ⇒ 只能一轮轮被反问。

**死支不靠我说，靠变异体（`g143` 修复前那段，零模型调用）**：用 `ast` 从产品源码造两条
「只留前半句」「只留后半句」的副本，与原函数在同一批 topic 上对账——
A1=0 处不同、A2=2 处不同（`GNN`、`BERT`：按第二句的口径它们不该是壳词）⇒ 第二句从不改变判定。
控制都在：`IEEE 的方向`/`ACM`/`SCI` 全部判壳（与注释的实测事故形状一致）。

**修法**（`companion/intent/extractor.py`，先写测试跑红再改）：有汉字时按原口径（CJK<2 判壳）；
一个汉字都没有时，只有「拉丁词全是水词表里的」或「什么都没剩下」才判壳。
修复前后同一台仪器复量：`topic` 被判成壳词的实义主题 2 → **0**；构造中文句里
「含英文术语且能抽出非空 topic」4/8 → **6/8**；`_BOILER_LATIN` 里 11 个水词逐条仍判壳 ✅。
剩下 2 条抽不出是**模板没命中**（「调研 X」「方向是 X」不在 `_TOPIC_PATTERNS` 四条里），
归因用产品自己的四条模式判的，不与自己重写判断混谈——这条记进待办，与本轮闸门无关。

🔴 **本轮我自己错了两处，都记下来**：
① **先改后钉**：仪器改完才冻结，导致「修复前」那一段的字节没保住（只有 `g143` 里的记录可凭，
   复算不出来）。这与轮 114/131/132 那条「复制工作副本 = 钉一份从没跑过的代码」是同一类、方向相反。
   补救：钉之前先把 sha 算出来写进证据文件头（本轮已按此重钉，sha 见 `g143` 头部）。
② **判读行写死了结论**：`A 跳过` 之后那行仍印「A1=0 且 A2=… ⇒ 第二句确为死支」，
   而 A 已不适用；另外第一版形状守卫用 `ast.walk` 取 `return`，BFS 顺序让我把变异体做到了
   内层 `return` 上，修复后重跑竟又给出 A1=3／A2=0 的莫名读数。两处都改成
   「函数体顶层恰好一条 return 且是两句 or 才算 A，否则明说这一维不适用」。

新测试 4 条（`tests2/test_phase_a_cognition.py`）：拉丁术语不该判壳、**水词逐条仍须判壳**
（样本从 `_BOILER_LATIN` 现取，不钉字面量）、混合语言标题留得住、旧期望原样保留
（"没主题就别硬查"那条不许被放宽掉）。G1 计数门第七次当场把我判红（文档 332／采集 336）。

**动了 `companion/**` ⇒ 本轮要部署**：`sync_cloud.py` → `check_cloud_drift.py`（RC=0 才算线上一致），
云端再用一条零模型调用的复量确认**部署后的那份字节**真的按新口径判（`_topic_is_shell('GNN')` 为 False、
水词为 True）——不看这个就别说"线上已修"。
'''

CLOCK_NEW = (
    "轮 147（2026-09-25 08:5x–09:2x，🔴 **轮 146 那句『按中文形状写死』其实是被自己的短路写死的：闸门"
    "注释明说只该拦拉丁水词，可 `len(cjk) < 2` 在前，`_BOILER_LATIN` 那半句永远轮不到**"
    "（`extractor.py:115` 注释 vs `:123` 实现）。死支用 ast 变异体量出来（`g143`，零模型调用）："
    "只留前半句与原函数 0 处不同、只留后半句 2 处不同（GNN／BERT 按后者口径不该判壳）。"
    "受害面是中文用户最普通的说法——『题目是 CRISPR 脱靶检测…』抽出的候选就是 CRISPR，被判壳 ⇒ topic 空 "
    "⇒ 永远被反问。先写测试跑红再改：有汉字仍按原口径，纯拉丁只有『全是水词／啥都不剩』才判壳。"
    "修复前后同一台仪器：误伤 2→0，构造句含术语抽出非空 4/8→6/8，11 个水词逐条仍判壳；"
    "剩 2 条是 `_TOPIC_PATTERNS` 模板没命中（『调研 X』『方向是 X』），用产品自己的模式判的、记作待办。"
    "新测试 4 条（含『水词逐条仍须判壳』，样本从 `_BOILER_LATIN` 现取；旧期望『没主题就别硬查』原样保留），"
    "G1 计数门第七次当场判红（文档 332／采集 336）⇒ 现 336 passed / 5 deselected。"
    "🔴 我自己两处错都记进日志：① **先改后钉**（修复前那段的仪器字节没保住，只能凭 `g143` 记录）；"
    "② 判读行写死结论 + `ast.walk` 的 BFS 顺序把变异体做到内层 return 上，A 维度因此给出莫名读数"
    "——改成「顶层恰好一条 return 且两句 or 才算 A」。动了 `companion/**` ⇒ 本轮部署，"
    "线上用零模型复量确认部署后那份字节按新口径判，没看到那条就别说已修）"
)


def crlf(path: pathlib.Path, text: str) -> bytes:
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def main() -> int:
    raw = WORK.read_bytes()
    digest = sha(raw)
    SNAP.mkdir(parents=True, exist_ok=True)
    (SNAP / WORK.name).write_bytes(raw)
    assert sha((SNAP / WORK.name).read_bytes()) == digest
    (SNAP / "README.md").write_bytes((
        "轮 147 的对照量具：主题壳词闸门 `\\_topic\\_is_shell` 的修复前／修复后（零模型调用、零网络，本机跑）。\n"
        f"读数见 `docs/evidence/g143_topic_guard_shell_fix.txt`，钉的字节 sha256=`{digest}`。\n\n"
        "钉字节的理由：这道闸门修完之后形状就变了（A 维度再也算不出来），\n"
        "「修之前它确实是死支、确实吃掉 CRISPR／PINN 这类主题」这件事只剩这台仪器能复现『修复后』那一半，\n"
        "和这份证据文件能复现判据。🔴 **修复前那一段由更早一版字节产出，那版没保住**（先改后钉，\n"
        "日志里记了这条与它的后果）；这里钉的是产出『修复后』那一段的字节。\n\n"
        "快照里的副本不能在原位复跑（`ROOT` 由自身路径深度算），复跑用 `输出/scripts/` 那份。\n\n"
    ).encode("utf-8"))
    print(f"冻结完成 {SNAP.name}｜sha={digest[:12]}")

    write_evidence(digest)

    raw_t = TEST.read_bytes()
    block = crlf(TEST, '    # 25j = 轮 147 的壳词闸门对照量具（修复前／修复后两段在同一份证据文件里）。\n'
                        '    "measure-20260925j": {\n'
                        f'        "probe_topic_guard_shapes.py":\n            "{digest}",\n'
                        '    },\n')
    if b'"measure-20260925j"' in raw_t:
        print("PINNED：25j 已登记，跳过")
    else:
        key = b'"measure-20260925i": {'
        if raw_t.count(key) != 1:
            raise SystemExit("判读：PINNED 锚 key 不是恰好 1 次 ⇒ 停手（RC=2）")
        cut = raw_t.index(b"}", raw_t.index(key))
        tail = raw_t.index(b"\n}", cut)
        TEST.write_bytes(raw_t[:tail + 1] + block + raw_t[tail + 1:])
        if digest not in TEST.read_bytes().decode("utf-8"):
            raise SystemExit("判读：PINNED 写入后 sha 不在文件里 ⇒ 停手（RC=2）")
        print("PINNED：25j 已登记（sha 由磁盘现算）")

    raw_r = RT.read_bytes()
    if G1_OLD.encode("utf-8") in raw_r:
        RT.write_bytes(raw_r.replace(crlf(RT, G1_OLD), crlf(RT, G1_NEW), 1))
        if "G1 pytest=336".encode() not in RT.read_bytes():
            raise SystemExit("判读：G1 行没改成 ⇒ 停手（RC=2）")
        print("G1 计数行：332 → 336 已更新")
    else:
        print("G1 计数行：已是新值或锚点变了 ⇒ 人工看一眼再继续")

    raw_l = LOG.read_bytes()
    if "## 轮 147" in raw_l.decode("utf-8"):
        print("ITERATION_LOG：已有轮 147，跳过")
    else:
        LOG.write_bytes(raw_l + crlf(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：轮 147 段已追加")

    anchor = "clock: 轮 146".encode("utf-8")
    raw_c = RT.read_bytes()
    if "clock: 轮 147".encode() in raw_c:
        print("clock：已是轮 147，跳过")
    elif raw_c.count(anchor) != 1:
        raise SystemExit(f"判读：clock 锚点 {raw_c.count(anchor)} 次 ⇒ 停手（RC=2）")
    else:
        new = ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 146").encode("utf-8")
        RT.write_bytes(raw_c.replace(anchor, new, 1))
        after = RT.read_bytes()
        if "clock: 轮 147".encode() not in after or after.count(anchor) != 1:
            raise SystemExit("判读：clock 自检不过 ⇒ 停手（RC=2）")
        print("clock：已推进到轮 147")
    return 0


if __name__ == "__main__":
    sys.exit(main())

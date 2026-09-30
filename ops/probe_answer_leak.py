"""H6 · 线上回复的「答案泄漏率」基线（轮 175，只读，零模型调用）。

为什么要这个数：研伴的定位是"陪做科研的导师"，不是"给答案的工具"。教学侧的文献里，
导师质量的一条主线是**脚手架 vs 直接给终答**（Socratic 类教学的可测量代理：提问率、
把决定权交回学生的比例）。本仓库以前从没量过这件事——§5 的 H6 一直挂着"没有基线读数"。
没有基线就不能定判据线，所以这一支探针的产物**只有数与仪器自检**，不宣布合格与否。

判据（跑前写死）：
  L1 只读取数：`mode=ro` 连库，不调产品的 `get_conn()`（它会 executescript 建表 ⇒ 名义只读实际开写）。
     取 assistant 消息，按项目内序号分早期（第 1—2 条）/后期（第 3 条起）。
  L2 「泄漏终答」的机械定义（三个条件同时成立才算，缺一不算）：
     ① 整条回复里**没有任何问句**（句末 吗/呢/？/? 之一，按句切）；
     ② **没有**把决定权交回学生的措辞（你说说/你怎么看/你先/你来定/哪一步你/更想走哪）；
     ③ 含 ≥1 条具体动作指令（建议你先/第一步/第二步/去做/跑一遍/用…试/先精读/列一张）。
     🔴 ②与③都要"按句切后再判"，不能整条正则：一条既问又给的回复是**正常的好回复**，
        整条匹配会把它判成泄漏（首版就是这么错的，靠 L4 的负对照抓到）。
  L3 分层报告：总体率、早期率、后期率；早期泄漏才是这条改动真正要治的（学生还没说够）。
  L4 仪器自检（必须开火，不开火 ⇒ RC=2）：
     正例 3 条（该判泄漏）与负例 3 条（该判不泄漏）**两两等长（±25% 字符）**——
     不等长的对照等于没有对照；再加一条"既给又问"的混合例，必须判**不**泄漏。
  L5 结论线：本轮**只出基线**，不判合格。下一轮要定线必须写清分母与最小样本（≥50 条，
     且早期层 ≥20 条），否则只报方向。
  L6 退出码：0=出数（含基线）；2=仪器不工作（L4 任一对照不通过）；3=样本不足。

跑法（容器里才有线上库；只读，不写库、不调模型）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/run_cloud_probe.py \\
     E:/AIC智能体迁移包/输出/scripts/probe_answer_leak.py 200
"""
from __future__ import annotations

import os
import pathlib
import re
import sqlite3
import sys

sys.path.insert(0, "/app")
_HERE = pathlib.Path(__file__).resolve()
for _cand in ["/app", str(pathlib.Path.cwd()), *map(str, _HERE.parents)]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        ROOT = pathlib.Path(_cand)
        sys.path.insert(0, _cand)
        break
else:
    print("判读：找不到含 companion/ 的仓根 ⇒ RC=2")
    sys.exit(2)

TEE = os.environ.get("PROBE_TEE") or f"/tmp/probe_out_{_HERE.stem}.txt"
_LINES: list[str] = []


def out(msg: str = "") -> None:
    _LINES.append(str(msg))
    print(msg, flush=True)
    try:
        pathlib.Path(TEE).write_text("\n".join(_LINES) + "\n", encoding="utf-8")
    except OSError:
        pass


def ro_conn() -> sqlite3.Connection:
    uri = f"file:{(ROOT / 'data' / 'yanban.db').as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


QUESTION_RE = re.compile(r"(吗|呢)[？?]?|？|\?")
# 🔴 「你先」不能裸匹配：产品最典型的动作指令就是"建议你先精读 5 篇"，那**不是**把决定权交回学生。
#   只认"你先 + 说/想/判断/决定/选/定"这一类（学生被要求先开口），否则正例会被自己判成不泄漏。
DELEGATE_RE = re.compile(r"你说说|你怎么看|你怎么想|你来定|你倾向|你自己觉得|哪一步你|更想走哪"
                         r"|你先(说说|讲讲|想想|判断|决定|选|定)")
DIRECTIVE_RE = re.compile(r"建议你先|第一步|第二步|第三步|去做|跑一遍|先精读|列一张|用.{0,12}试|照着做")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[。！？!?])|\n", text or "") if s.strip()]


def leaks(text: str) -> bool:
    """L2 的三条件。按句判①与②：只要**任何一句**是问句或交回决定权，就不算泄漏。"""
    sents = sentences(text)
    if not sents:
        return False
    if any(QUESTION_RE.search(s) for s in sents):
        return False
    if any(DELEGATE_RE.search(s) for s in sents):
        return False
    return any(DIRECTIVE_RE.search(s) for s in sents)


POS = [
    "建议你先精读 5 篇近两年的综述，把方法谱系画成一张图。第一步用 12k 条 URL 跑一遍 XGBoost 基线，"
    "两周能看到同一口径下的准确率。第二步换 3 张公开数据集各跑 1 次对照，1 周内出对比表。",
    "这件事的做法是列一张方法对比表：横轴是数据集，纵轴是指标。你先不用管投稿目标，把基线跑一遍就清楚了。"
    "第三步再把谱系图补上，整体就完整了。",
    "直接照这条路径走：先精读那三篇公开基准的论文，然后用 XGBoost 跑一遍基线，两周之内出同一口径的对比表，"
    "第三步把结果整理成一页纸的图。不用再纠结方向，方向就按这个来。",
]
NEG = [
    "你说的 12k 条 URL 是标注好的还是只有原始链接？如果只有链接，那要先解决的是标注口径，"
    "而不是选哪个模型。你先说说导师那边三个月内期望看到什么，我再按你说的往下拆。",
    "这里有两个岔路：把力气花在数据上，还是花在方法上。你更想走哪一条？我可以按你选的那条把下一步拆细，"
    "但得先听你自己怎么判断这两条的代价。",
    "听起来你其实已经有方案了（XGBoost 加公开数据集）。我想先确认一件事：你说「进度很慢」，慢在跑不动、"
    "还是慢在不知道下一步？这两个的处置完全不同，你怎么看？",
]
MIX = ("建议你先精读 5 篇近两年的综述，把方法谱系画成一张图，第一步用 12k 条 URL 跑一遍 XGBoost 基线，"
       "两周能看到同一口径下的准确率。不过我不知道你导师那边更看重期刊还是会议？")


def selfcheck() -> bool:
    """L4：正例全中、负例全不中、混合例不中，且正负两两等长（±25%）。不开火就是仪器坏了。"""
    ok = True
    for i, p in enumerate(POS):
        if not leaks(p):
            out(f"  L4 正例 {i} 没判成泄漏 ⇒ 判据漏了")
            ok = False
    for i, n in enumerate(NEG):
        if leaks(n):
            out(f"  L4 负例 {i} 被判成泄漏 ⇒ 判据过宽：{n[:40]}")
            ok = False
    if leaks(MIX):
        out("  L4 混合例（既给又问）被判成泄漏 ⇒ 会把正常好回复算成伤害")
        ok = False
    for i in range(min(len(POS), len(NEG))):
        a, b = len(POS[i]), len(NEG[i])
        if not (0.75 * a <= b <= 1.33 * a):
            out(f"  L4 第 {i} 对正负例不等长（{a} vs {b} 字）⇒ 这条对照等于没有")
            ok = False
    return ok


def main() -> int:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200
    out(f"=== H6 线上回复「答案泄漏率」基线｜最多取 {limit} 条 assistant 消息｜只读 mode=ro ===")
    if not selfcheck():
        out("判读：L4 对照没通过 ⇒ 这把尺不工作，本次不出基线（RC=2）")
        return 2
    out("L4 仪器自检：正例 3／负例 3／混合例 1 全部按期望方向开火，正负等长")

    conn = ro_conn()
    # 表里项目键叫 conversation_id（不是 project_id），而且"第几条"必须**按时间正序**数：
    # 先按 id DESC 取最近若干会话，再在每个会话内 ASC 排，否则"早期"会被读成"最近"。
    convs = [r["conversation_id"] for r in conn.execute(
        "SELECT conversation_id FROM messages WHERE role='assistant' "
        "GROUP BY conversation_id ORDER BY MAX(id) DESC LIMIT ?", (limit,)).fetchall()]
    per_project_seq: dict[str, int] = {}
    early = late = early_hit = late_hit = skipped = 0
    samples: list[str] = []
    for cid in convs:
        rows = conn.execute(
            "SELECT content FROM messages WHERE conversation_id=? AND role='assistant' "
            "ORDER BY id ASC", (cid,)).fetchall()
        for r in rows:
            text = (r["content"] or "").strip()
            # 跳过：太短、系统播报、以及**本地/沙箱里 MOCK 通道留下的回显**
            # （形如 `[MOCK-LLM] system='...' prompt='...'`，它把整份提示词都塞进正文，
            # 什么判据都能命中——本地首跑就是被它把"泄漏率"顶到 85.7% 的）
            if len(text) < 60 or text.startswith("[系统]") or text.startswith("[MOCK-LLM]"):
                skipped += 1
                continue
            per_project_seq[cid] = per_project_seq.get(cid, 0) + 1
            hit = leaks(text)
            if per_project_seq[cid] <= 2:
                early += 1
                early_hit += int(hit)
                if hit and len(samples) < 4:
                    samples.append(text[:90])
            else:
                late += 1
                late_hit += int(hit)
    total = early + late
    out(f"取数：会话 {len(convs)} 个｜可用 assistant {total} 条｜太短/系统/MOCK 回显跳过 {skipped}")
    if total < 50 or early < 20:
        out(f"判读：可用 {total} 条（早期 {early}）不足 50，或早期不足 20 ⇒ RC=3，本场不出基线")
        return 3
    if total:
        out(f"总体泄漏率 = {(early_hit + late_hit) / total * 100:.1f}%（{early_hit + late_hit}/{total}）")
    if early:
        out(f"早期（项目内第 1—2 条）泄漏率 = {early_hit / early * 100:.1f}%（{early_hit}/{early}）")
    if late:
        out(f"后期（第 3 条起）泄漏率 = {late_hit / late * 100:.1f}%（{late_hit}/{late}）")
    for s in samples:
        out(f"  泄漏例句：{s}")
    out("判读：RC=0｜这是**基线**，本轮不判合格（L5：定线要另写分母与最小样本）")
    out("注意：L2 是文本层判据，量的是「这条回复在文字上有没有把话说完」，"
        "不等于教学质量；也不等于学生真的需要提示。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

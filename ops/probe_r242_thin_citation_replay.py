"""轮 242 Step 2c：把**产品自己的** `mentor.thin_citation`（`no_citation` 那条闸门背后的函数）
拿去回放这 8 条交付版，量"闸门的认角标尺"与"仪器的认角标尺"差在哪几例上。零模型调用、零线上写入。

为什么要这一支：换版角标尺（`probe_r242_mark_forms.py`）已经证明 8 条里有 1 条交付版带合并形态
`[1, 2, 3]`，而闸门的痕迹集 `_CITE_TRACE`（`mentor.py:991`）只有 `[n]`／`【n】`／`《` 三种。
⇒ 两侧各有对方没有的形态：闸门认《篇名》而我的尺不认，我的尺认 `[1, 2, 3]` 而闸门不认。
   **差集才是分歧区**——这正是 §0.10「共用一把尺会一起瞎」的镜像面：各用一把时，得逐例量差。

预登记（跑前写死，跑完不许改口）：
  FIX 分辨力与钉现状（任一不符 ⇒ RC=2，主读数作废）：
    F1 有卡零痕迹须判缺：`thin_citation("建议你读几篇文献。", 3 张卡) is True`
    F2 单号形态须认得：`thin_citation("依据见 [2]。", 卡) is False`
    F3 全号形态须认得：`thin_citation("依据见【2】。", 卡) is False`
    F4 篇名书名号也算痕迹（闸门的现行口径）：`thin_citation("参考《A Paper》。", 卡) is False`
    F5 🔴 合并形态**现行为**判缺：`thin_citation("相关文献 [1, 2, 3]。", 卡) is True`
       这条钉的是"现状"而不是"应该"——若哪天把 `_CITE_TRACE` 加宽，这条会红，
       那就是**该同步改夹具的那一轮**（未决 32 里写明了）。
    F6 没给论文卡时不判（负向对照，证明 F5 不是"啥都判"）：`thin_citation("随便一句。", []) is False`
  主读数（三源同一格，逐样本）：
    M1 产品函数 `thin_citation(库里交付版, 该会话真 papers)` ⇒ 闸门会不会判"有卡零引用"
    M2 我的宽尺在该正文读到的角标数（`probe_r242_mark_forms.py` 同一把尺，逐字复制）
    M3 线上闸门台账 `by_rule.no_citation`（现读 `输出/_logs/r242_search_round_live.log`，不凭记忆）
    分歧格 = `M2 ≥ 1 且 M1 为 True`（仪器看得见角标、闸门看不见）——逐例印 pid 与号集。
  申报格（不算分歧）：正文只有《篇名》痕迹（M2=0 且 M1=False）——闸门认、我的尺不认，方向相反。
退出码：0=夹具全过且分歧 0｜3=分歧 ≥1｜2=夹具不过／papers 或正文取不到／日志现读不到 no_citation。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
sys.path.insert(0, str(ROOT / "code" / "yanban"))
RAW_DIR = ROOT / "输出" / "_scratch" / "tmp_r242_live"
BATCH_LOG = ROOT / "输出" / "_logs" / "r242_search_round_live.log"
LOG = ROOT / "输出" / "_logs" / "r242_thin_citation_replay.log"
NB = 8

SEQ = r"\d{1,3}(?:\s*[,，、]\s*\d{1,3})*"
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(" + SEQ + r")】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")


def marks_wide(text: str) -> list[int]:
    out = []
    for a, b, c in WIDE.findall(text):
        for part in SEP.split(a or b or c):
            if part.strip():
                out.append(int(part.strip()))
    return out


def sh(line: str) -> None:
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def ledger_no_citation() -> dict[str, int]:
    """现读批量日志：每样本那行 by_rule 里的 no_citation 次数。"""
    txt = BATCH_LOG.read_text(encoding="utf-8", errors="replace")
    out = {}
    for m in re.finditer(r"〔样本 (\d+)〕pid=(\w{12})[^\n]*\n\s+by_rule=(\{[^\n]*\})", txt):
        i, pid, raw = m.group(1), m.group(2), m.group(3)
        out["s" + i] = (json.loads(raw).get("no_citation", 0), pid)
    return out


def main() -> int:
    from companion.conversation import mentor   # 产品函数本体，不是我的转述

    cards = [{"title": f"T{i}", "abstract": "a"} for i in range(3)]
    fix = {
        "F1 有卡零痕迹判缺(须 True)": mentor.thin_citation("建议你读几篇文献。", cards) is True,
        "F2 单号形态认得(须 False)": mentor.thin_citation("依据见 [2]。", cards) is False,
        "F3 全号形态认得(须 False)": mentor.thin_citation("依据见【2】。", cards) is False,
        "F4 书名号算痕迹(须 False)": mentor.thin_citation("参考《A Paper》。", cards) is False,
        "F5 合并形态现行判缺(须 True)": mentor.thin_citation("相关文献 [1, 2, 3]。", cards) is True,
        "F6 无卡不判(须 False)": mentor.thin_citation("随便一句。", []) is False,
    }
    for k, v in fix.items():
        sh("  " + k + f" ⇒ {v}")
    if not all(fix.values()):
        sh("判读：夹具不符（含 F5 那条钉现状的）⇒ RC=2，主读数作废")
        return 2

    led = ledger_no_citation()
    if not led:
        sh("判读：批量日志里现读不到 by_rule ⇒ RC=2（第三源断了）")
        return 2

    files = sorted(RAW_DIR.glob("r242_s*.json"),
                   key=lambda x: int(re.search(r"_s(\d+)\.json", x.name).group(1)))
    if len(files) != NB:
        sh(f"🔴 原始应答 {len(files)} 份（应 {NB}）⇒ RC=2")
        return 2

    sh(f"=== 轮 242 交付版回放产品 no_citation 尺 n={NB}（零模型调用）===")
    diverge, title_only, agree_missing = [], [], []
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        reply, ps = d.get("reply") or "", d.get("papers") or []
        pid = (d.get("project_id") or "")[:12]
        key = f.stem.split("_", 1)[1]
        if not reply or not ps:
            sh(f"🔴 {key} 正文或 papers 取不到 ⇒ RC=2")
            return 2
        thin = mentor.thin_citation(reply, ps)
        mk = marks_wide(reply)
        fires, lpid = led.get(key, (None, None))
        tag = ""
        if mk and thin:
            diverge.append(f"{key} pid={pid} 宽尺={mk} 闸门判缺={thin} 台账开火={fires}")
            tag = "←分歧"
        elif not mk and not thin and ("《" in reply or "【" in reply):
            title_only.append(key)
            tag = "←只有书名号/全号"
        elif not mk and thin:
            agree_missing.append(key)
            tag = "←两把尺都说没角标"
        sh(f"〔{key}〕pid={pid} papers={len(ps)}｜闸门 thin_citation={thin}"
           f"｜宽尺角标={mk or '无'}｜台账 no_citation={fires} {tag}")
        if lpid and lpid != pid:
            sh(f"🔴 台账 pid 对不上（{lpid} vs {pid}）⇒ 归因键断")
            return 2

    sh(f"M1×M2 分歧（仪器看得见角标、闸门看不见）：{len(diverge)}/{NB}")
    for x in diverge:
        sh("  " + x)
    sh(f"申报格（正文只有《》或【】这类闸门认、宽尺不认的痕迹）：{len(title_only)}/{NB}"
       f"{'｜' + ','.join(title_only) if title_only else ''}")
    sh(f"两把尺一致说『没角标』：{len(agree_missing)}/{NB}{'｜' + ','.join(agree_missing) if agree_missing else ''}")
    if diverge:
        sh("判读：分歧 ≥1 例 ⇒ RC=3（逐例见上）")
        return 3
    sh("判读：夹具 6/6 过且无分歧 ⇒ RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

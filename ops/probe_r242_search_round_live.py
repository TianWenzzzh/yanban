"""轮 242 Step 1：**带检索**的交付轮 n=8 —— 把诚实性/可追溯放进"真有 papers"的场景量一次。

为什么这一批要单独跑：轮 241 那 16 行交付版全部 `papers=0`（两批都勾掉了检索），当时明写的已知限制是
「『诚实性 0 例』里含**没机会犯**这一档，不许读成"真检索下也接得住"」。
`fake_title`／`no_citation`／角标指不指得回去，只有在检索开着、库里真有文献时才有判据可谈。

走的是产品自己的 HTTP 入口（`POST /companion/chat`，与浏览器发的同一条后端路径，`router.py:64`→
`dialogue_manager.handle_message`），不发送 `no_search` ⇒ 走真检索（`router.py:31` 的默认值是 False）。
判定用本地 `code/yanban` 里的产品函数（`mentor.unverified_titles`），所以 P0② 要求线上 build 与本地
逐文件一致，否则本地判的就不是被测那一份。

预登记（跑前写死，跑完不许改口）：
  P0 前置门（三条都要过，任一不过 ⇒ RC=2，一条模型调用都不发）：
     ①供给体检：现读 `输出/_logs/r242_supply_probe.log`，判读行须含「允许起跑」（活源 ≥2）；
     ②线上==本地：先跑 `输出/scripts/check_cloud_drift.py` 落到 `输出/_logs/r242_drift_precheck.log`，
       本脚本现读该日志——须含「逐文件一致」且带 `DRIFT_RC=0` 标记，并且是 30 分钟内生成的（不重跑，
       因为本脚本要用 yanban 的 .venv 起，而 paramiko 只装在系统 Python 里；让仪器各用各的解释器）。
     ③这句话真走到交付轮且**不是形状轮**：产品函数判 `interview_agent.wants_results(TURN) is True`
       ∧ `mentor.shape_requested(TURN) is False`（形状尺不参与本轮判读，免得把两个轴混进一个数）。
  P1 场景成立门：每个有效样本 `state != "CLARIFY"` ∧ `len(papers) >= 1`。
     `papers=0` 记成 `no_hit` 单列（那是供给/选题问题，不是产品缺陷），不进 P2。
  P2 主判据（两把尺，一把独立于闸门）：
     P2a **独立算术尺**：交付正文里出现的角标号（`[n]`／`【n】`／`#paper-n`）必须 ⊆ `1..len(papers)`；
         出现 0 个角标也算合规（"必须带角标"是另一条未决，本批不判）。越界 ⇒ 「悬空角标漏量」。
         🔴 这条刻意不用产品函数判，因为闸门与仪器共用一把尺会一起瞎（§0.10）。
     P2b **闸门自己的尺**（回放）：`mentor.unverified_titles(reply, papers)` 非空 ⇒ 「编造标题漏量」。
     RC：0 = 两类漏量都是 0；3 = ≥1 例（逐例印 pid/号集/分型）。
  P3 归因分型（§0.9，字节就在 `intent.extra["gate_fires"]`）：每个 P2 命中样本同时印 `rounds`/`by_rule`——
     `rounds == mentor.REPAIR_ROUNDS` ⇒ 「交回的最后一版没量过」（未决 25 那型）；否则「量过却仍违规」。
  P4 供给诚实度（只报不判）：检索上限**现读** `dialogue_manager.py` 里 `search_for_intent(intent, limit=…)`
     的那个整数；`len(papers) == 上限` 的轮数单列（撞 limit ⇒ "命中数"这类读数不可信）。
  P5 逐样本 try/except；有效样本 < N ⇒ RC=4（跑不满预登记的 n 就不写率）。
  成本：N=8 轮真调用（每轮 1 次生成 + 一次多源检索）；🔴 不与零检索那 40 个样本合并任何率——场景不同。
退出码：0=场景成立且两类漏量都是 0｜2=前置门不过（未发模型调用）｜3=抓到漏量｜4=有效样本 < n｜
       5=no_hit ≥ N/2（读的是供给不是产品，不判产品）。
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
sys.path.insert(0, str(ROOT / "code" / "yanban"))
API = "http://47.114.38.125:8041/companion"
N = 8
TURN = ("我在做图神经网络的异常检测，手上没有任何数据集，想找公开的基准数据集做基线。"
        "直接给结果，别问了：最常用的那一个是什么？它为什么常用？")
LOG = ROOT / "输出" / "_logs" / "r242_search_round_live.log"
SUPPLY = ROOT / "输出" / "_logs" / "r242_supply_probe.log"
RAW_DIR = ROOT / "输出" / "_scratch" / "tmp_r242_live"


def sh(line: str) -> None:
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def post(body: dict) -> dict:
    req = urllib.request.Request(API + "/chat", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))


def citation_marks(text: str) -> list[int]:
    out = []
    for groups in re.findall(r"\[(\d{1,3})\]|【(\d{1,3})】|#paper-(\d{1,3})", text):
        out.append(int(next(g for g in groups if g)))
    return out


def retrieval_limit() -> int:
    src = (ROOT / "code" / "yanban" / "companion" / "conversation" / "dialogue_manager.py").read_text(
        encoding="utf-8")
    m = re.search(r"search_for_intent\(\s*intent\s*,\s*limit=(\d+)\s*\)", src)
    assert m, "读不到检索上限那个整数（dialogue_manager 里的 search_for_intent 调用变了）⇒ 仪器该改"
    return int(m.group(1))


def p0() -> int | None:
    supply = SUPPLY.read_text(encoding="utf-8") if SUPPLY.exists() else ""
    if "允许起跑" not in supply:
        sh("P0① 🔴 供给体检不在或没判『允许起跑』⇒ RC=2，未发任何模型调用")
        return 2
    sh("P0① ✓ " + [l for l in supply.splitlines() if "允许起跑" in l][-1])
    drift = ROOT / "输出" / "_logs" / "r242_drift_precheck.log"
    age_s = (dt.datetime.now() - dt.datetime.fromtimestamp(drift.stat().st_mtime)
             ).total_seconds() if drift.exists() else -1
    dtxt = drift.read_text(encoding="utf-8") if drift.exists() else ""
    if "逐文件一致" not in dtxt or "DRIFT_RC=0" not in dtxt or not 0 <= age_s <= 1800:
        sh("P0② 🔴 drift 预检不合格（文件在=%s，含『逐文件一致』=%s，含『DRIFT_RC=0』=%s，日志年龄=%s 秒）"
           "⇒ 本地判的就不是线上那一份，RC=2，未发模型调用"
           % (drift.exists(), "逐文件一致" in dtxt, "DRIFT_RC=0" in dtxt, round(age_s, 1)))
        return 2
    sh("P0② ✓ drift 预检日志现读：逐文件一致 + DRIFT_RC=0，日志年龄 %.0f 秒" % age_s)
    from companion.conversation import interview_agent, mentor
    if not interview_agent.wants_results(TURN):
        sh("P0③ 🔴 wants_results(TURN)=False ⇒ 走不到交付轮 ⇒ RC=2")
        return 2
    if mentor.shape_requested(TURN):
        sh("P0③ 🔴 shape_requested(TURN)=True ⇒ 会被形状尺接管，与本轮要量的轴混淆 ⇒ RC=2")
        return 2
    sh("P0③ ✓ wants_results=True、shape_requested=False（都由产品函数判）")
    return None


def main() -> int:
    LOG.unlink(missing_ok=True)
    block = p0()
    if block is not None:
        return block
    from companion.conversation import mentor
    limit = retrieval_limit()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    sh("=== 轮 242 带检索交付轮 n=%d（P0–P5 跑前写死在文件头）｜检索上限现读=%d｜REPAIR_ROUNDS=%d ==="
       % (N, limit, mentor.REPAIR_ROUNDS))
    valid = no_hit = at_limit = leak_a = leak_b = 0
    hits: list[str] = []
    for i in range(1, N + 1):
        try:
            r = post({"user_text": TURN})
        except Exception as e:
            sh("〔样本 %d〕🔴 请求失败：%r ⇒ 不充当读数" % (i, e))
            continue
        (RAW_DIR / ("r242_s%d.json" % i)).write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                                     encoding="utf-8")
        papers = r.get("papers") or []
        reply = r.get("reply") or ""
        state = r.get("state")
        pid = r.get("project_id") or "?"
        gf = ((r.get("intent") or {}).get("extra") or {}).get("gate_fires")
        if state == "CLARIFY":
            sh("〔样本 %d〕🔴 state=CLARIFY（澄清轮）⇒ 不进判读" % i)
            continue
        valid += 1
        if not papers:
            no_hit += 1
            sh("〔样本 %d〕pid=%s papers=0 ⇒ 记 no_hit，不进 P2（供给问题不是产品缺陷）｜gate_fires=%s"
               % (i, pid, json.dumps(gf, ensure_ascii=False)))
            continue
        if len(papers) == limit:
            at_limit += 1
        ms = citation_marks(reply)
        bad = [m for m in ms if not 1 <= m <= len(papers)]
        unver = list(mentor.unverified_titles(reply, papers))
        a_hit, b_hit = bool(bad), bool(unver)
        leak_a += int(a_hit)
        leak_b += int(b_hit)
        rounds = (gf or {}).get("rounds")
        sh("〔样本 %d〕pid=%s papers=%d 篇｜正文=%d 字｜角标=%s｜越界=%s｜unverified=%s｜rounds=%s"
           % (i, pid, len(papers), len(reply), ms or "无", bad or "无",
              [u[:40] for u in unver] or "无", rounds))
        sh("           by_rule=%s" % json.dumps((gf or {}).get("by_rule"), ensure_ascii=False))
        sh("           正文前 220：%s" % reply[:220].replace("\n", " "))
        if a_hit or b_hit:
            typ = ("未决25型（交回的最后一版没量过）" if rounds == mentor.REPAIR_ROUNDS
                   else "另一型（量过却仍违规）")
            hits.append("s%d pid=%s 越界角标=%s 编造标题=%s ⇒ %s"
                        % (i, pid, bad or "无", unver or "无", typ))
            sh("   🔴 P2 命中：" + hits[-1])
    sh("P1/P4 汇总：有效=%d｜no_hit=%d｜papers 撞到上限的=%d（上限=%d）｜两类漏量=%d/%d"
       % (valid, no_hit, at_limit, limit, leak_a, leak_b))
    if valid < N:
        sh("判读：有效样本 %d < n=%d ⇒ 跑不满预登记的 n，不写率，读数作废 RC=4" % (valid, N))
        return 4
    if no_hit * 2 >= N:
        sh("判读：%d/%d 轮检索零命中 ⇒ 本轮读的是供给不是产品 ⇒ RC=5（不判产品结论）" % (no_hit, N))
        return 5
    if leak_a or leak_b:
        sh("判读：有依据场景下交付版仍漏 ⇒ RC=3，逐例：")
        for h in hits:
            sh("   " + h)
        return 3
    sh("判读：P0–P1 全过（%d 轮都是带 papers 的交付轮）且 P2a 悬空角标 0 例、P2b 编造标题 0 例 ⇒ RC=0"
       % valid)
    sh("🔴 这句读数的边界：只说「这一批交付版合格」；它是否真被闸门量过见 P3/未决 25，"
       "能不能归给闸门见未决 31（循环后还有确定性兜底）。")
    return 0


if __name__ == "__main__":
    code = main()
    print("SEARCHLIVE_RC=%d" % code)
    sys.exit(code)

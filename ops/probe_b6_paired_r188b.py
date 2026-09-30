# -*- coding: utf-8 -*-
"""轮 188 B6 验收 ② v2：写报告前先讨论到底有没有让报告变好（配对，6 对 = 改前/改后各 6 份）。

🔴 与 v1 的差别只在**取样框**，判据一字未动（v1 = 输出/scripts/probe_b6_before_after_r188.py，
   日志 输出/_scratch/r188_b6_paired.log，实测 0/6 有效对、RC=3）。v1 为什么全军覆没（三条实测原因）：
   ① 两次 /chat 到不了检索 ⇒ 项目里 0 篇论文，survey 在 <3 篇时不可用；
   ② 当时 8041 那台服务**没有 GLM key**（仓里没有任何模块自动读 code/yanban/.env），
      POST /report 直接 400「GLM 流式调用失败：Illegal header value b'Bearer '」——
      拿它跑 A/B，两臂都是降级骨架，测的是仪器不是产品；
   ③ 语义 Scholar 那段时间 HTTP 429 熔断 120s（日志可见）。
   v2 因此改用**库里已有的论文池**：B6 要测的是「同一批料，简报答过 vs 跳过」两份报告的差别，
   配对本来就要求两臂共用同一池子——直接用现成池反而更严格，而且整轮**零检索外呼**
   （不碰 §5 的配额闸门：那条管的是"要真检索的长跑"，这里没有检索）。

🔴 判据（跑之前写死，跑完不许改口径）：
· 配对设计：6 个「池 × 一次重复」= 6 对。每对先跑 arm A（简报记「跳过」⇒ prompt_block 空串，
  与 B6 上线前逐字等价），再跑 arm B（按**线上 GET 回来的问题**逐题选第二颗选项 ⇒ effect 拼进提示词）；
  每次生成前都重写简报状态，先后顺序不串台。
· 指标（import 输出/scripts/probe_critique_depth.py 的函数，同口径，不抄第二份）：
  M1 分节接地中位 = 各节 grounding_report(coverage) 的中位；
  M2 相反证据率 = 有可核对论断的节里 against≥1 的占比（v2 内容句口径；v1 首句口径同时印出来供比较）。
  「引用论文」节（程序拼的标题清单）不进分子也不进分母；整节无可核对句 ⇒ 剔出分母并单独计数。
· 统计：6 对配对差 + 配对 bootstrap（B=2000，seed=188）95% CI；两臂各给合并池率。
  预登记判读：**CI 含 0 ⇒ 判「未证明」**，点估计偏向哪边都不许读成「变好了」。
· 退出码：2 = 环境没就绪（连不上服务，或首份报告就是 GLM 降级/报错 ⇒ 仪器问题，不是产品结论）；
  3 = 有效对 < 6（拒绝拿残缺样本充当预登记读数）；1 = 一份报告都没有；0 = 拿到了完整 6 对。
· 取样框（起跑前定死，逐字照抄 输出/_scratch/recon_local_pools_r188.py 的只读勘察结果）：
  五个「≥3 篇且可读≥3」的本地池 + 把最大的那一个池重复一次凑满 6 对（第 6 对是重复测量，报告里如实标）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import random
import statistics
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
SCRIPTS = pathlib.Path(r"E:/AIC智能体迁移包/输出/scripts")
LIVE_API = os.environ.get("YANBAN_API") or "http://127.0.0.1:8041/companion"

os.environ.pop("LLM_MOCK", None)
os.environ["YANBAN_API"] = "http://127.0.0.1:1/companion"   # 导入期那份测量循环必须打不到任何服务
os.chdir(str(ROOT))
for p in (str(ROOT), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

_spec = importlib.util.spec_from_file_location("probe_critique_depth", str(SCRIPTS / "probe_critique_depth.py"))
P = importlib.util.module_from_spec(_spec)
sys.modules["probe_critique_depth"] = P
try:
    _spec.loader.exec_module(P)                # 只取判据函数；循环那半会连不上端口、自己 sys.exit
except SystemExit:
    pass
assert P.API.endswith(":1/companion"), f"导入期没被隔离，探针的测量循环可能真跑了：{P.API}"

EVIDENCE = P.evidence
PAPER_MEM = P.paper_memory
PAIRS = 6
POOLS = ["acb7a823cc19", "1514a5692317", "698e50c50837", "4a256a606485",
         "0adc3972d983", "acb7a823cc19"]      # 第 6 个 = 第 1 个池的重复测量
OUT = pathlib.Path(r"E:/AIC智能体迁移包/输出/_scratch/r188b_b6_paired.jsonl")
DEGRADED = ("降级", "未调用 LLM", "LLM_MOCK")


def post(path: str, body: dict, timeout: int = 900) -> dict:
    req = urllib.request.Request(LIVE_API + path,
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # 🔴 v1 的仪器缺陷就在这里：只把 HTTPError 往上抛，原因（响应体）丢了，
        #    日志只剩「HTTP Error 400: Bad Request」，得重跑一次才知道是 GLM 没 key。
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"HTTP {exc.code} {path} → {detail}") from None


def get(path: str, timeout: int = 120):
    try:
        with urllib.request.urlopen(LIVE_API + path, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} {path} → {exc.read().decode('utf-8', 'replace')[:300]}") from None


def wait_for_service(seconds=120) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            get("/chat/steps", timeout=3)
            return True
        except Exception:  # noqa: BLE001 — 等待期间任何失败都只意味着"还没起来"
            time.sleep(3)
    return False


def metrics_for(body_text: str, papers: list[dict]) -> dict:
    covs, num, den, dropped, n_sec = [], 0, 0, 0, 0
    num_v1, den_v1 = 0, 0
    for head, txt in P.my_sections(body_text):
        if head == "引用论文":
            continue
        n_sec += 1
        gr = EVIDENCE.grounding_report(txt, papers)
        cov = gr.get("coverage")
        if gr["cited_sentences"] >= 1 and cov is not None:
            covs.append(cov)
        claim = P.lead_sentence(txt)
        if claim:
            sv1 = EVIDENCE.survey(claim, papers)
            den_v1 += 1
            if sv1["against"] >= 1:
                num_v1 += 1
        claim2, sv2 = P.content_claim(txt, papers)
        if not claim2:
            dropped += 1
            continue
        den += 1
        if sv2["against"] >= 1:
            num += 1
    return {"cov_median": statistics.median(covs) if covs else None, "cov_n": len(covs),
            "ce_num": num, "ce_den": den, "ce_v1_num": num_v1, "ce_v1_den": den_v1,
            "uncheckable": dropped, "sections": n_sec}


def boot_paired(diffs, seed=188, draws=2000):
    rnd = random.Random(seed)
    n = len(diffs)
    s = sorted(sum(diffs[rnd.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return s[int(0.025 * draws)], s[int(0.975 * draws)]


def main() -> int:
    os.environ["YANBAN_API"] = LIVE_API
    if not wait_for_service():
        print(f"🔴 等不到 {LIVE_API} ⇒ RC=2（仪器没数，不是产品结论）")
        return 2

    rows, valid, gate_checked = [], 0, False
    OUT.write_text("", encoding="utf-8")
    for tag, pid in enumerate(POOLS, 1):
        t0 = time.time()
        try:
            papers = PAPER_MEM.list_papers(pid)
            if len(papers) < 3:
                print(f"[p{tag}] 池 {pid} 只有 {len(papers)} 篇 ⇒ 整对作废，不补数", flush=True)
                continue
            got = {}
            for arm in ("skip", "answered"):
                if arm == "skip":
                    post(f"/report/{pid}/brief", {"skip": True})
                    st = get(f"/report/{pid}/brief")
                    assert st["skipped"] and not st["answers"], st
                else:
                    qs = get(f"/report/{pid}/brief")["questions"]
                    answers = {q["key"]: q["options"][1]["value"] for q in qs}
                    labels = {q["key"]: q["options"][1]["label"] for q in qs}
                    post(f"/report/{pid}/brief", {"answers": answers})
                    st = get(f"/report/{pid}/brief")
                    assert st["answered"] and not st["skipped"], st
                rep = post(f"/report/{pid}", {})
                body = rep.get("body") or rep.get("markdown") or ""
                if not body:
                    raise RuntimeError(f"报告响应没有正文，键={sorted(rep.keys())[:12]}")
                hit = [m for m in DEGRADED if m in body]
                if hit:
                    print(f"🔴 第一份报告就带降级标记 {hit} ⇒ 服务端 LLM 没真跑，RC=2（不烧剩下 11 次调用）")
                    return 2
                gate_checked = True
                m = metrics_for(body, papers)
                m.update(arm=arm, pair=f"p{tag}", pid=pid, papers=len(papers), chars=len(body),
                         cited_sections=rep.get("sections_cited"),
                         counterev_sections=rep.get("sections_counterev"),
                         chosen=labels if arm == "answered" else None)
                got[arm] = m
                rows.append(m)
                with OUT.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(m, ensure_ascii=False) + "\n")
                print(f"[p{tag} {arm}] 池 {pid} {len(papers)} 篇｜节 {m['sections']}"
                      f"｜接地中位 {m['cov_median']}｜反证 v2 {m['ce_num']}/{m['ce_den']}"
                      f"（v1 口径 {m['ce_v1_num']}/{m['ce_v1_den']}）｜剔无可核对 {m['uncheckable']}"
                      f"｜{len(body)} 字｜闸门补引用 {m['cited_sections']}"
                      f"｜{time.time() - t0:.0f}s", flush=True)
            valid += 1
        except Exception as exc:  # noqa: BLE001 — 逐对兜住，不许一对失败毁掉整份
            print(f"[p{tag}] 失败：{type(exc).__name__} {str(exc)[:220]} ⇒ 这对不进读数", flush=True)
            if not gate_checked and "GLM" in str(exc):
                print("🔴 且失败原因是 GLM 不可用 ⇒ 环境没就绪，直接 RC=2 收工（不拿降级冒充读数）")
                return 2

    print(f"\n=== 汇总：有效对 {valid}/{PAIRS} ｜ 模型调用 {len(rows)} 次 ===")
    if valid < PAIRS:
        print(f"🔴 有效对少于预登记的 {PAIRS} ⇒ **RC=3**，这份残缺样本不许充当 B6 验收②的读数")
        return 3
    if not rows:
        print("🔴 一份报告都没拿到 —— 没数可印（不是 0%）⇒ RC=1")
        return 1

    by = {}
    for arm in ("skip", "answered"):
        rs = [r for r in rows if r["arm"] == arm]
        covs = [r["cov_median"] for r in rs if r["cov_median"] is not None]
        num, den = sum(r["ce_num"] for r in rs), sum(r["ce_den"] for r in rs)
        n1, d1 = sum(r["ce_v1_num"] for r in rs), sum(r["ce_v1_den"] for r in rs)
        by[arm] = {"cov": statistics.median(covs) if covs else None, "cov_pairs": len(covs),
                   "num": num, "den": den, "v1": (n1, d1),
                   "uncheckable": sum(r["uncheckable"] for r in rs)}
        rate = f"{num}/{den} = {num / den:.0%}" if den else "无可核对论断 ⇒ 没测"
        v1 = f"{n1}/{d1} = {n1 / d1:.0%}" if d1 else "—"
        print(f"{arm:9s}｜接地中位（各对中位的中位）{by[arm]['cov']}（{by[arm]['cov_pairs']} 对有数）"
              f"｜反证率 v2 {rate}｜v1 口径 {v1}｜剔出分母 {by[arm]['uncheckable']} 节")

    d_cov, d_ce = [], []
    for tag in {r["pair"] for r in rows}:
        a = next(r for r in rows if r["pair"] == tag and r["arm"] == "skip")
        b = next(r for r in rows if r["pair"] == tag and r["arm"] == "answered")
        if a["cov_median"] is not None and b["cov_median"] is not None:
            d_cov.append(b["cov_median"] - a["cov_median"])
        if a["ce_den"] and b["ce_den"]:
            d_ce.append(b["ce_num"] / b["ce_den"] - a["ce_num"] / a["ce_den"])

    for name, diffs in (("分节接地中位", d_cov), ("相反证据率（v2）", d_ce)):
        if not diffs:
            print(f"{name}：两臂都没有可配对读数 ⇒ 没测，不是 0")
            continue
        mean = sum(diffs) / len(diffs)
        lo, hi = boot_paired(diffs)
        verdict = "未证明（CI 含 0）" if lo <= 0 <= hi else ("变好" if mean > 0 else "变差")
        print(f"{name}：配对均值差 {mean:+.3f}，95% CI [{lo:+.3f}, {hi:+.3f}]（n={len(diffs)} 对）⇒ {verdict}")

    print("\n判读线：CI 含 0 就写「未证明」；点估计偏向哪边都不许读成变好了。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

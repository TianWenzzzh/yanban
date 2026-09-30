# -*- coding: utf-8 -*-
"""轮 188 B6 验收 ②：写报告前先讨论，到底有没有让报告变好（改前/改后各 6 份，配对）。

🔴 判据先写死（跑之前定，跑完不许改口径）：
· 设计：3 个情景 × 2 次重复 = **6 对**。每对用**同一个项目、同一批论文**先后各生成一份报告：
    arm A（改前态）= 简报记为「跳过」→ prompt_block 为空（与 B6 上线前逐字等价）
    arm B（改后态）= 简报按后端返回的问题**逐题选第二颗选项** → effect 被拼进提示词
  每对内部先生成 A 再生成 B；每次生成都**先重写简报状态**，所以先后顺序不会串台。
· 指标（与 输出/scripts/probe_critique_depth.py **同口径**，直接 import 它的函数，不抄第二份）：
    M1 分节接地中位 = 各节 grounding_report(coverage) 的中位（只算库里可核对的节）
    M2 相反证据率(v2 内容句口径) = 有可核对论断的节里 against≥1 的占比
  「引用论文」这类程序拼出来的节**不进分子也不进分母**；整节无可核对句 ⇒ 从分母剔除并单独计数，
  绝不印成「该节无反证」。
· 统计：6 对做**配对**差值 + 配对 bootstrap（B=2000，seed=188）95% CI；率同时给两臂的合并池率。
  预登记判读：CI 含 0 ⇒ 判「未证明」，点估计偏向哪边都不许读成「变好了」。
· 有效样本：任一对失败就跳过它；**有效对 < 6 ⇒ 退出码 3**，拒绝把残缺样本充当预登记的那份读数。
  连不上服务 ⇒ 退出码 2。跑完两臂都一份报告都没有 ⇒ 退出码 1。
· 起跑前置：probe_provider_supply.py 必须活的源 ≥2（本轮实测 4/4，RC=0）。
"""
from __future__ import annotations

import json
import os
import pathlib
import random
import statistics
import sys
import time
import urllib.error

ROOT = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
SCRIPTS = pathlib.Path(r"E:/AIC智能体迁移包/输出/scripts")
os.environ.pop("LLM_MOCK", None)          # 这份读数必须走真模型，不是桩
os.chdir(str(ROOT))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SCRIPTS))

# 🔴 为什么用「占位端口 + 吞 SystemExit」再取函数：probe_critique_depth.py 的测量循环写在模块层，
# 直接 import 会把它整份跑一遍。所以先用手上的哨兵**占住 8041**（只 listen 不 accept ⇒ 任何 post 都
# 立刻 connection refused，3 个情景各自失败、一次模型调用都不发、也不建项目），它拿空读数后 sys.exit(1)，
# 我们抓住 SystemExit 再释放哨兵——于是拿到的是**逐字节同一份**判据函数，而不是我手抄的第二份口径。
# 哨兵释放之后才开始等真服务起来（起跑顺序由外部保证：先跑本脚本，再启服务）。
import socket  # noqa: E402

# 🔴 只 bind、**不 listen**：这样对 8041 的 connect 立刻拿到 connection refused。
#    一旦 listen，连接会进 backlog 并被接受，客户端就干等 600s 超时（第一版就栽在这里）。
# 🔴 bind 失败必须响：端口已被真服务占了的话，下面那次"空跑"会真的去生成三份报告。
_SENT = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
_SENT.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    _SENT.bind(("127.0.0.1", 8041))
except OSError as exc:
    print(f"🔴 8041 已被占用（{exc}）⇒ 先停掉那个服务再跑，RC=2（否则哨兵失效，会误发真请求）")
    sys.exit(2)
os.environ["PROBE_TEE"] = str(pathlib.Path(r"E:/AIC智能体迁移包/输出/_scratch/r188_probe_import_tee.txt"))


# 🔴 不能用 `import probe_critique_depth as P`：模块在 import 期间抛 SystemExit 时，Python 会把这个
#    半成品从 sys.modules 里摘掉，`as P` 也就从来没绑上过（第一跑就是这么炸的）。
#    自己造 module 再 exec_module，异常吞掉之后 P 仍在，函数与 CASES 都是**逐字节同一份**。
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("probe_critique_depth", str(SCRIPTS / "probe_critique_depth.py"))
P = importlib.util.module_from_spec(_spec)
sys.modules["probe_critique_depth"] = P
try:
    _spec.loader.exec_module(P)
except SystemExit:
    pass

EVIDENCE = P.evidence
PAPER_MEM = P.paper_memory
CASES = P.CASES
REPS = 2
PAIRS = len(CASES) * REPS
LIVE_API = "http://127.0.0.1:8041/companion"
P.API = LIVE_API
OUT = pathlib.Path(r"E:/AIC智能体迁移包/输出/_scratch/r188_b6_paired.jsonl")


def _cleanup_import_side_effects():
    """空跑结束：关掉探针边车的句柄、拿回 stdout、释放哨兵把端口让给真服务。

    🔴 Windows 上不能 os.remove 一个还开着的文件（第一版在这里 PermissionError 崩掉），
    所以只 close，不删——那份 tee 留在 _scratch 里当"确实空跑过"的痕迹。
    """
    handle = getattr(sys.stdout, "f", None)
    if handle is not None:
        try:
            handle.close()
        except OSError:
            pass
    sys.stdout = sys.__stdout__
    _SENT.close()


def wait_for_service(seconds=180):
    import urllib.request
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(LIVE_API + "/chat/steps", timeout=3) as r:
                json.loads(r.read().decode("utf-8"))
                return True
        except Exception:  # noqa: BLE001
            time.sleep(3)
    return False



def post(path, body, timeout=900):
    import urllib.request
    req = urllib.request.Request(LIVE_API + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def get(path, timeout=120):
    import urllib.request
    with urllib.request.urlopen(LIVE_API + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def metrics_for(body_text, papers):
    """与探针逐句同口径：返回 (接地方向的 cov 列表, v2 分子, v2 分母, 剔除节数, 节数)。"""
    covs, num, den, dropped, n_sec = [], 0, 0, 0, 0
    for head, txt in P.my_sections(body_text):
        if head == "引用论文":            # 程序拼的标题清单，不算论断
            continue
        n_sec += 1
        gr = EVIDENCE.grounding_report(txt, papers)
        cov = gr.get("coverage")
        if gr["cited_sentences"] >= 1 and cov is not None:
            covs.append(cov)
        claim2, sv2 = P.content_claim(txt, papers)
        if not claim2:
            dropped += 1                  # 整节无可核对句 ⇒ 剔出分母，不计为「无反证」
            continue
        den += 1
        if sv2["against"] >= 1:
            num += 1
    med = statistics.median(covs) if covs else None
    return {"cov_median": med, "cov_n": len(covs), "ce_num": num, "ce_den": den,
            "uncheckable": dropped, "sections": n_sec}


def boot_paired(pairs_of_diffs, seed=188, draws=2000):
    rnd = random.Random(seed)
    n = len(pairs_of_diffs)
    draws_v = sorted(sum(pairs_of_diffs[rnd.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return draws_v[int(0.025 * draws)], draws_v[int(0.975 * draws)]


def main():
    _cleanup_import_side_effects()
    print("哨兵已释放，等 8041 上的服务起来……", flush=True)
    if not wait_for_service():
        print(f"🔴 等不到 {LIVE_API} ⇒ RC=2（仪器没数，不是产品结论）")
        return 2

    rows, valid = [], 0
    OUT.write_text("", encoding="utf-8")
    for case_i, (say, follow) in enumerate(CASES, 1):
        for rep in range(1, REPS + 1):
            tag = f"c{case_i}r{rep}"
            t0 = time.time()
            try:
                pid = post("/chat", {"user_text": say})["project_id"]
                post("/chat", {"project_id": pid, "user_text": follow})
                papers = PAPER_MEM.list_papers(pid)
                if len(papers) < 3:
                    print(f"[{tag}] 论文只有 {len(papers)} 篇（survey 的 IDF 在 <3 篇时不可用）⇒ 整对作废，不补数")
                    continue
                got = {}
                for arm in ("skip", "answered"):
                    if arm == "skip":
                        post(f"/report/{pid}/brief", {"skip": True})
                        state = get(f"/report/{pid}/brief")
                        assert state["skipped"] and not state["answers"], state
                    else:
                        qs = get(f"/report/{pid}/brief")["questions"]
                        answers = {q["key"]: q["options"][1]["value"] for q in qs}
                        labels = {q["key"]: q["options"][1]["label"] for q in qs}
                        post(f"/report/{pid}/brief", {"answers": answers})
                        state = get(f"/report/{pid}/brief")
                        assert state["answered"] and not state["skipped"], state
                    rep_json = post(f"/report/{pid}", {})
                    body = rep_json.get("body") or rep_json.get("markdown") or ""
                    if not body:
                        raise RuntimeError(f"报告响应没有正文，键={sorted(rep_json.keys())[:10]}")
                    m = metrics_for(body, papers)
                    m.update(arm=arm, pair=tag, pid=pid, papers=len(papers),
                             chars=len(body), chosen=labels if arm == "answered" else None)
                    got[arm] = m
                    rows.append(m)
                    with OUT.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(m, ensure_ascii=False) + "\n")
                    print(f"[{tag} {arm}] 节 {m['sections']}｜接地中位 {m['cov_median']}"
                          f"｜反证 {m['ce_num']}/{m['ce_den']}（剔除无可核对 {m['uncheckable']}）"
                          f"｜{time.time() - t0:.0f}s", flush=True)
                valid += 1
            except Exception as exc:  # noqa: BLE001 — 逐对兜住，不许一对失败毁掉整份
                print(f"[{tag}] 失败：{type(exc).__name__} {str(exc)[:160]} ⇒ 这对不进读数", flush=True)

    print(f"\n=== 汇总：有效对 {valid}/{PAIRS} ===")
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
        num = sum(r["ce_num"] for r in rs)
        den = sum(r["ce_den"] for r in rs)
        by[arm] = {"cov_median_of_medians": statistics.median(covs) if covs else None,
                   "cov_pairs": len(covs), "ce_num": num, "ce_den": den,
                   "ce_rate": (num / den) if den else None,
                   "uncheckable": sum(r["uncheckable"] for r in rs)}
        rate = f"{num}/{den} = {num / den:.0%}" if den else "无可核对论断 ⇒ 没测"
        print(f"{arm:9s} 接地中位（各对中位的中位）{by[arm]['cov_median_of_medians']}"
              f"（{by[arm]['cov_pairs']} 对有数）｜反证率 {rate}"
              f"｜剔出分母 {by[arm]['uncheckable']} 节")

    d_cov, d_ce = [], []
    for tag in {r["pair"] for r in rows}:
        a = next(r for r in rows if r["pair"] == tag and r["arm"] == "skip")
        b = next(r for r in rows if r["pair"] == tag and r["arm"] == "answered")
        if a["cov_median"] is not None and b["cov_median"] is not None:
            d_cov.append(b["cov_median"] - a["cov_median"])
        if a["ce_den"] and b["ce_den"]:
            d_ce.append(b["ce_num"] / b["ce_den"] - a["ce_num"] / a["ce_den"])

    for name, diffs in (("分节接地中位", d_cov), ("相反证据率 v2", d_ce)):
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
    try:
        sys.exit(main())
    except SystemExit as exc:      # 黑洞 import 那次是故意的，这里只兜住真正的退出码
        raise

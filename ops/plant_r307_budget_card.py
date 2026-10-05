r"""轮 307：给「调用预算＋卡片可达」这几道新判据出真的会咬人的证明（形状沿用轮 306 那台）。

规矩（都是踩过的坑，逐条落在这个脚本里）：
  · 植入前断言锚点在被测文件里**恰好 1 次**；
  · 行尾：这几颗文件是 CRLF，锚点里的 \\n 要先按文件实际行尾换过去，否则 0 次命中会被误读成"锚点漂了"；
  · 判定＝`rc≠0 且失败数≥1`（只看 rc 会把采集期崩掉读成"植入开火"）；
  · 还原用**起跑前钉住的原始字节**写回，不比 git HEAD（本轮文件本来就带着未提交的新改动）；
  · 每枚植入后清掉被测模块的 .pyc（(mtime,size) 相同的等价改写会蒙过缓存）。
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", "code", "yanban"))
PY = os.path.join(REPO, ".venv", "Scripts", "python.exe")
TARGET = "tests2/test_call_budget.py"

# (编号, 文件, 锚点, 改成, 期望红的用例 -k)
PLANTS = [
    ("P1 检索默认不带预算（回到无限等）", "sources.py",
     'budget_s: "float | None" = 15.0', 'budget_s: "float | None" = None',
     "test_B7_sources_default_budget_is_on"),
    ("P2 外墙预算被拆掉（直接 await）", "literature_partner.py",
     "        return await asyncio.wait_for(coro, timeout=budget)",
     "        return await coro",
     "test_B5_over_budget_answers_a_parseable_failed_task_and_still_counts"),
    ("P3 预算抬过调用方那侧的 30 秒", "literature_partner.py",
     "CAPABILITY_BUDGET_S = 20.0", "CAPABILITY_BUDGET_S = 45.0",
     "test_B4_budgets_stay_under_the_callers_own_timeout"),
    ("P4 卡又广告被 ICP 拦的老地址", "partner_base.py",
     'PUBLIC_RPC_URL = "http://47.95.252.83:8031/rpc"',
     'PUBLIC_RPC_URL = "https://47.114.38.125.sslip.io/rpc"',
     "test_B6_card_advertises_the_reachable_endpoint_only"),
    ("P5 明文 http 入口又声明 mtls", "partner_base.py",
     '{"url": PUBLIC_RPC_URL, "transport": "JSONRPC", "security": []}',
     '{"url": PUBLIC_RPC_URL, "transport": "JSONRPC", "security": [{"mtls": []}]}',
     "test_B6_card_advertises_the_reachable_endpoint_only"),
    ("P6 中英混写又被判成壳（回到 len(cjk)<2）", "companion/intent/extractor.py",
     "        return len(cjk) < 2 and not has_real_latin", "        return len(cjk) < 2",
     "test_leading_punctuation_no_longer_bounces_a_normal_request"),
    ("P7 两头标点不再修", "literature_partner.py",
     "    cand = _trim_edges(cand)", "    cand = cand",
     "test_leading_punctuation_no_longer_bounces_a_normal_request"),
    ("P8 整句也照回（句子守卫被拆）", "literature_partner.py",
     '        if re.search(r"[你我他这那什么怎么吗呢？?！!]", t):', "        if False:",
     "test_a_full_sentence_is_never_echoed_as_a_candidate_topic"),
    ("E1 等价改写（pending 判据换写法，语义不变）应当不红", "sources.py",
     "            if t in pending:", "            if t in list(pending):",
     "test_B1_slow_source_does_not_sink_the_whole_search or test_B2_all_sources_over_budget_returns_fast_instead_of_hanging"),
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def run_plant(label, fname, anchor, repl, kexpr):
    path = os.path.join(REPO, fname)
    original = open(path, "rb").read()
    text = original.decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    anchor_a, repl_a = anchor.replace("\n", nl), repl.replace("\n", nl)
    n = text.count(anchor_a)
    if n != 1:
        return False, "锚点在 %s 出现 %d 次（要求恰好 1 次）⇒ 没植入，结论无效" % (fname, n)
    open(path, "wb").write(text.replace(anchor_a, repl_a, 1).encode("utf-8"))
    stem = os.path.splitext(fname)[0]
    for d, _, files in os.walk(REPO):
        for f in files:
            if f.endswith(".pyc") and f.startswith(stem):
                os.remove(os.path.join(d, f))
    target = ("tests2/test_partner_topic_channel.py"
              if label.startswith(("P6", "P7", "P8")) else TARGET)
    cmd = [PY, "-m", "pytest", "-q", target, "-k", kexpr, "-p", "no:cacheprovider"]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (p.stdout or "") + (p.stderr or "")
    m = re.search(r"(\d+) (?:failed|error)", tail)
    nfail = int(m.group(1)) if m else 0
    open(path, "wb").write(original)
    is_equiv = label.startswith("E")
    ok = (nfail == 0 and p.returncode == 0) if is_equiv else (p.returncode != 0 and nfail >= 1)
    verdict = ("未红（符合等价改写预期）" if ok else "红了（等价改写不该红）") if is_equiv \
        else ("开火" if ok else "没开火")
    detail = "rc=%s 失败/错误=%s｜还原 sha=%s ⇒ %s" % (
        p.returncode, nfail, sha(open(path, "rb").read()) == sha(original), verdict)
    return ok, detail


def main() -> int:
    if not os.path.exists(PY):
        print("🔴 找不到被测解释器 %s ⇒ PLANT_RC=2" % PY)
        return 2
    pinned = {f: open(os.path.join(REPO, f), "rb").read() for f in sorted({p[1] for p in PLANTS})}
    bad = []
    for label, fname, anchor, repl, kexpr in PLANTS:
        ok, why = run_plant(label, fname, anchor, repl, kexpr)
        print("%-44s %s" % (label, why), flush=True)
        if not ok:
            bad.append(label)
    for fname, blob in pinned.items():
        now = open(os.path.join(REPO, fname), "rb").read()
        if now != blob:
            print("🔴 %s 还原后与起跑前不等（%s vs %s）" % (fname, sha(blob), sha(now)))
            bad.append(fname + " 未还原")
        else:
            print("还原自证｜%s 逐字节等于起跑前（sha=%s）" % (fname, sha(now)))
    if bad:
        print("判读｜🔴 %d 项不达预期：%s ⇒ PLANT_RC=1" % (len(bad), "；".join(bad)))
        return 1
    print("判读｜✅ %d 枚植入各自红名下、等价改写不红、三颗文件逐字节还原 ⇒ PLANT_RC=0"
          % len([p for p in PLANTS if not p[0].startswith("E")]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

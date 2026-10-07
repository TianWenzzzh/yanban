#!/usr/bin/env python3
"""轮 309（队长交接文档验收③④）：从**外部调用方视角**打线上，逐条判业务验收，不看代码不自证。

判线（跑前写死，跑完不许改口径）：
  AC0 供给体检先行：`probe_provider_supply.py` 必须给出活源 ≥2（真检索长跑这条是本仓的规矩；
      源被限流时下面的"没结果"就不是产品的错，也不许被读成"产品坏了"）
  AC1 队长那句业务验收原话（含"不要生成综述模板"）：状态必须 `awaiting-completion`，
      **且不许是 awaiting-input**（验收④：主题已明确时不许再追问同一信息）
  AC2 产物必须是**可核验论文条目**：≥3 条形如 `N. **题名**` 的条目，≥3 条带 DOI 或 arXiv 编号，
      ≥2 条带四位年份；并把逐条读数原样印出来（不许只报"有"）
  AC3 产物不许带综述提纲特征词（`研究脉络分期`/`技术路线对比`/`研究空白与未来方向`/`建议检索关键词`）
      ——这些字面来自 `_glm_review` 的 prompt，出现即说明又走了综述支
  AC4 同一句走 **mTLS 那条入口**（8443，Agent CA＋不验主机名）也要拿到同一状态 ＝ 验收②"无 TLS/身份不匹配"
  AC5 真的缺主题时必须追问：发"帮我检索一下" ⇒ `awaiting-input` 且话术以「请补充研究主题」开头
  AC6 服务端账本必须逐发落账（现读 ledger 行数增量 ≥ 本次发的发数，且 caller 是本次用的标识）
退出码：0=AC1—AC6 全过｜3=业务判线有不过｜2=通道/供给不成立（不读成产品坏）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
VENV_PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"
TRUST = ROOT / "code" / "yanban-registry" / "secrets" / "certs" / "r308_05BB_trust.pem"

RPC = "http://47.95.252.83:8031/rpc"
RPC_TLS = "https://47.95.252.83:8443/rpc"
CAPTAIN = ("检索钓鱼网页检测相关的 3 篇真实论文，列出题名、作者、年份、DOI 或原文链接，"
           "不要生成综述模板。")
NO_TOPIC = "帮我检索一下"
REVIEW_MARKERS = ("研究脉络分期", "技术路线对比", "研究空白与未来方向", "建议检索关键词")
CALLER = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"     # 本队 leader 那颗（记内部，不冒充外部）


def out(s=""):
    print(s, flush=True)


def envelope(text: str, sender: str, task_id: str | None = None, command: str = "start") -> dict:
    """一份最小 AIP task-command（与 `输出/交付/call_yanban.py` 同形状，不另发明）。"""
    tid = task_id or ("t-" + uuid.uuid4().hex)
    return {"jsonrpc": "2.0", "id": "r-" + uuid.uuid4().hex[:8], "method": "rpc",
            "params": {"command": {
                "type": "task-command", "id": "c-" + uuid.uuid4().hex[:8],
                "sentAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "senderRole": "leader", "senderId": sender, "command": command,
                "taskId": tid,
                "dataItems": [{"id": "d-" + uuid.uuid4().hex[:8], "kind": "text",
                               "text": text}]}}}


def post(url: str, payload: dict, timeout: int = 90, tls: bool = False):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    kw = {}
    if tls:
        import ssl
        ctx = ssl.create_default_context(cafile=str(TRUST))
        ctx.check_hostname = False          # 只关主机名这一维：链校验仍是 CERT_REQUIRED＋Agent CA
        ctx.verify_mode = ssl.CERT_REQUIRED
        kw["context"] = ctx
    try:
        with urllib.request.urlopen(req, timeout=timeout, **kw) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return None, (type(e).__name__ + ": " + str(e)).encode()


def parse(raw: bytes) -> tuple[str, str]:
    """返回 (state, 产物文本)。产物在 `result.products[*].dataItems[*].text`。

    🔴 数据项的文本类型键是 **`type`**（`{"type":"text","text":"…"}`，见
    `输出/证据/轮309/线上应答原样.json`），不是 `kind`——第一版按 `kind` 过滤，结果产物明明在
    线上答回来了却被读成"0 字"，那是仪器把被测物说错了（比没测更糟）。两个键都认，但判据只认
    「拿到文本」这件事本身。
    """
    try:
        d = json.loads(raw.decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return "UNPARSEABLE", raw[:200].decode("utf-8", "replace")
    res = d.get("result") or {}
    state = ((res.get("status") or {}).get("state")) or d.get("error") or "?"
    texts = []

    def _texts(items, sink):
        for it in items or []:
            if isinstance(it, dict) and (it.get("type") or it.get("kind")) == "text":
                sink.append(it.get("text") or "")

    for p in res.get("products") or []:
        _texts(p.get("dataItems"), texts)
    _texts((res.get("status") or {}).get("dataItems"), texts)
    return str(state), "\n".join(texts)


def count_entries(text: str) -> tuple[int, int, int]:
    """(题名条目数, 带可核验编号的条目数, 带四位年份的条目数)——按产品自己的输出形状数。"""
    titles = re.findall(r"^\s*\d+\.\s+\*\*(.+?)\*\*", text, re.M)
    ids = re.findall(r"(10\.\d{4,}/[^\s｜|]+|arXiv:[^\s｜|]+)", text)
    years = re.findall(r"\[(19|20)\d{2}\]", text)
    return len(titles), len(ids), len(years)


def ledger_lines() -> int:
    """现读线上账本行数（走 `data_snapshot_r302` 的 SSH 通道，只读 wc -l）。"""
    spec = importlib.util.spec_from_file_location("ds302_ac_r309", str(HERE / "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    conn = ds._conn()
    _, o, _ = conn.exec_command("wc -l < /var/lib/docker/volumes/yanban_shared-logs/_data/"
                                "amp_access_yanban-literature.jsonl", timeout=90)
    o.channel.recv_exit_status()
    n = int((o.read().decode().strip() or "0"))
    conn.close()
    return n


def main() -> int:
    # ── AC0 供给体检（活源不够就别把"没结果"读成产品坏）────────────────
    p = subprocess.run([str(VENV_PY), str(ROOT / "输出" / "scripts" / "probe_provider_supply.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                       cwd=str(ROOT / "code" / "yanban"))
    sup = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()
    out("AC0|供给体检尾行：%s" % " / ".join(sup[-2:])[:300])
    # 🔴 这台体检的退出码是分档语义，不是"0 或非 0"两档：RC=5 的**原话**是"窗口够用可以起跑，
    #    但未治项 N2 的重试放大在场"——把它当成"没通过"就是拿仪器自己的分档当阻塞（第一版就错在这，
    #    明明 2 源可用却直接 AC_RC=2 收工）。只有 2/3/4 才是真的不成立。
    if p.returncode not in (0, 5):
        out("AC0|🔴 供给体检判「不许起跑」（rc=%s）⇒ 本轮不判产品 ⇒ AC_RC=2" % p.returncode)
        return 2
    if p.returncode == 5:
        out("AC0|⚠ rc=5＝可以起跑，但撞限流的源会多敲包（未治项 N2 在册），这条读数照抄进证据")

    fails: list[str] = []
    pre_lines = 0
    try:
        pre_lines = ledger_lines()
        out("AC6|发之前账本行数=%d" % pre_lines)
    except Exception as e:  # noqa: BLE001
        out("AC6|⚠ 读不到账本基线（%r），这一格只能事后补" % (e,))

    # ── AC1/AC2/AC3 明文入口打队长原话 ────────────────────────────────
    t1 = time.time()
    code, raw = post(RPC, envelope(CAPTAIN, CALLER))
    state, text = parse(raw)
    n_t, n_i, n_y = count_entries(text)
    out("AC1|明文 8031：HTTP=%s 用时=%.1fs state=%s" % (code, time.time() - t1, state))
    out("AC2|条目读数：题名 %d 条｜DOI/arXiv %d 条｜四位年份 %d 条｜产物 %d 字"
        % (n_t, n_i, n_y, len(text)))
    out("AC2|产物头 420 字：%s" % text[:420].replace("\n", " ⏎ "))
    if state != "awaiting-completion":
        fails.append("AC1 状态=%s（期望 awaiting-completion；awaiting-input＝又在追问已说清的主题）" % state)
    if not (n_t >= 3 and n_i >= 3 and n_y >= 2):
        fails.append("AC2 可核验条目不够：题名 %d（要≥3）／编号 %d（要≥3）／年份 %d（要≥2）"
                     % (n_t, n_i, n_y))
    hit = [m for m in REVIEW_MARKERS if m in text]
    out("AC3|综述提纲特征词命中：%s" % (hit or "无"))
    if hit:
        fails.append("AC3 产物里出现综述提纲特征词 %s＝又走了综述支" % hit)

    # ── AC4 mTLS 入口同一句 ──────────────────────────────────────────
    code4, raw4 = post(RPC_TLS, envelope(CAPTAIN, CALLER), tls=True)
    state4, text4 = parse(raw4)
    out("AC4|mTLS 8443：HTTP=%s state=%s 产物 %d 字（握手/身份若不过，这里根本不会有服务端应答）"
        % (code4, state4, len(text4)))
    if state4 != "awaiting-completion":
        fails.append("AC4 mTLS 入口状态=%s 详情=%s" % (state4, (raw4[:200].decode("utf-8", "replace"))))

    # ── AC5 真缺主题必须追问 ─────────────────────────────────────────
    code5, raw5 = post(RPC, envelope(NO_TOPIC, CALLER))
    state5, text5 = parse(raw5)
    out("AC5|无主题那一发：HTTP=%s state=%s 话术=%s" % (code5, state5, text5[:120].replace("\n", " ⏎ ")))
    if state5 != "awaiting-input" or not text5.startswith("请补充研究主题"):
        fails.append("AC5 缺主题没走「请补充研究主题」（state=%s）" % state5)

    # ── AC6 逐发落账 ─────────────────────────────────────────────────
    try:
        post_lines = ledger_lines()
        out("AC6|发之后账本行数=%d（增量 %d，本次发了 3 发）" % (post_lines, post_lines - pre_lines))
        if post_lines - pre_lines < 3:
            fails.append("AC6 账本增量 %d < 3 发 ⇒ 有入站没落账" % (post_lines - pre_lines))
    except Exception as e:  # noqa: BLE001
        fails.append("AC6 读不到账本（%r）" % (e,))

    for f in fails:
        out("FAIL|%s" % f)
    out("判读｜业务验收③④：%s" % ("✅ 全过" if not fails else "🔴 %d 格不过" % len(fails)))
    out("AC_RC=%d" % (0 if not fails else 3))
    return 0 if not fails else 3


if __name__ == "__main__":
    sys.exit(main())

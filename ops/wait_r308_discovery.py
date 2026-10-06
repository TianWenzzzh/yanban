r"""轮 308c：等平台审核生效——只读轮询**公开 discovery**，直到我们那颗 aic 的 endPoints 里出现新 mTLS 地址。

为什么要有它：`register_r308.py` R5 submit 完是 `manual-approval`（PENDING）；生效前 discovery 仍把
老机死路 `https://47.114.38.125.sslip.io/rpc` 发给照卡来的人，而"已提交，等生效"（R6 判 RC=4）不是失败。
生效时刻不可预知 ⇒ 需要一条能后台跑、跑完自己报信的轮询器，别让人每三分钟问一次。

判据（跑前写死，跑完不许改口径）：
  W0 现读 AIC（`code/yanban/literature_partner.py` 的 `PARTNER_AIC`）与目标地址
     （`code/yanban/partner_base.py` 的 `PUBLIC_AIP_TLS_URL`），不在本文件抄字面量；读不到 ⇒ RC=2。
  W1 每轮跑一次 `wutong_probe.py`（**与 R6 同一支仪器**，落一份证据件），只取我们那颗 aic 的
     `endPoints[].url`；取不到证据件 ⇒ 本轮记"读数缺失"不判红（通道抖一下不许装成线上状态）。
  W2 判据：目标地址出现在 endPoints 里 ⇒ 判绿 RC=0 收工（判定行现数"比了几条"）；同时申报老机死路还在不在。
  W3 顺带只读查 `agent list --json` 里 1.5.0 的审核状态（PENDING/APPROVED），仅用于诊断"卡在哪一级"；
     查不到不判红（CLI 侧通道与 discovery 生效是两件事）。
  W4 超时（默认 90 分钟；`YANBAN_WAIT_MIN` 改分钟，`YANBAN_WAIT_POLL` 改轮询秒数，默认 180s）⇒ RC=4，
     并明写"到点仍未生效"＋最后一轮的审核状态（不把超时读成失败——人工审核可能就是要那么久）。
退出码：0=已生效｜4=超时仍未生效｜2=仪器不成立（常量读不到/探针起不来）。
只读承诺：本文件不写任何远端状态；CLI 只调 `agent list`（只读子命令），不打印 token/口令。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
CLI = os.path.join(PKG, "code", "ACPs-community", "acps-cli", ".venv", "Scripts", "acps-cli.exe")
CONFIG = os.path.join(PKG, "code", "yanban-registry", "acps-cli.toml")
PROBE = os.path.join(HERE, "wutong_probe.py")
TARGET_VERSION = "1.5.0"
OLD_HINT = "47.114.38.125"          # 老机那条已下线的死路（只用于申报，不参与判绿）


def out(s=""):
    print(s, flush=True)


def _utf8_stdout():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass


def read_constants():
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    aic = re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)
    pb = open(os.path.join(REPO, "partner_base.py"), encoding="utf-8").read()
    tls = re.findall(r'^PUBLIC_AIP_TLS_URL\s*=\s*"([^"]+)"', pb, re.M)
    if not aic or not tls:
        out("W0|🔴 现读 PARTNER_AIC / PUBLIC_AIP_TLS_URL 失败 ⇒ WAIT_R308_RC=2")
        raise SystemExit(2)
    return aic[0], tls[0]


def probe_once(aic):
    """跑一支 wutong_probe，返回 (endPoints 列表或 None, 证据件路径或 '')。None＝本轮读数缺失。"""
    env = dict(os.environ, PYTHONUTF8="1")
    p = subprocess.run([sys.executable, PROBE], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300, env=env)
    m = re.search(r"证据已落盘：(\S+\.json)", p.stdout or "")
    if not m:
        return None, ""
    path = m.group(1).strip()
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None, path
    for a in d.get("agents") or []:
        if a.get("aic") == aic:
            return [u for u in (a.get("endPoints") or [])], path
    return [], path


def approval_status():
    """只读查 1.5.0 的状态；查不到返回 '（查不到）'，不判红。"""
    try:
        p = subprocess.run([CLI, "--config", CONFIG, "agent", "list", "--json"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120, cwd=os.path.dirname(CONFIG))
    except Exception as e:  # noqa: BLE001
        return "（CLI 起不来：%s）" % type(e).__name__
    if p.returncode != 0:
        return "（agent list rc=%s）" % p.returncode
    txt = (p.stdout or "") + (p.stderr or "")
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return "（无 JSON）"
    try:
        d = json.loads(m.group(0))
    except Exception:  # noqa: BLE001
        return "（JSON 解析失败）"
    items = d if isinstance(d, list) else next(
        (d[k] for k in ("data", "rows", "agents", "items", "list", "records")
         if isinstance(d.get(k), list)), [])
    for r in items:
        if str(r.get("version")) == TARGET_VERSION:
            return str(r.get("approval_status") or r.get("status"))
    return "（没有 %s 这条）" % TARGET_VERSION


def main() -> int:
    _utf8_stdout()
    aic, tls_url = read_constants()
    host_hint = tls_url.split("//", 1)[-1].split("/", 1)[0]     # 47.95.252.83.sslip.io:8443
    minutes = float(os.environ.get("YANBAN_WAIT_MIN", "90") or 90)
    poll = float(os.environ.get("YANBAN_WAIT_POLL", "180") or 180)
    deadline = time.time() + minutes * 60
    out("W0｜aic=…%s｜目标地址=%s｜超时=%d 分钟｜轮询=%d 秒" % (aic[-18:], tls_url, minutes, poll))

    n = 0
    while True:
        n += 1
        t0 = time.time()
        eps, ev = probe_once(aic)
        if eps is None:
            out("W1｜第 %d 轮｜读数缺失（探针没落证据件）⇒ 本轮跳过" % n)
        else:
            hit_new = any(host_hint in (u or "") for u in eps)
            hit_old = any(OLD_HINT in (u or "") for u in eps)
            out("W1｜第 %d 轮｜endPoints %d 条｜含新地址=%s 含老机死路=%s"
                % (n, len(eps), hit_new, hit_old))
            if hit_new:
                status = approval_status()
                out("W3｜%s 审核状态=%s" % (TARGET_VERSION, status))
                for u in eps:
                    out("     · %s" % u)
                out("判读｜✅ discovery 已切到新地址（比了 %d 条 endPoints，%s 在册）⇒ WAIT_R308_RC=0"
                    % (len(eps), TARGET_VERSION))
                return 0
        if time.time() >= deadline:
            status = approval_status()
            out("W4｜到点（%d 分钟）discovery 仍未出现新地址｜%s 审核状态=%s" % (minutes, TARGET_VERSION, status))
            out("判读｜⏳ 超时仍未生效——若状态是 PENDING 就是还在审核队列里；若 APPROVED 则 discovery 刷新有延迟，"
                "再跑一次本台即可 ⇒ WAIT_R308_RC=4（不是失败）")
            return 4
        sleep_s = max(5.0, poll - (time.time() - t0))
        time.sleep(sleep_s)


if __name__ == "__main__":
    raise SystemExit(main())

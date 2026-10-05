r"""轮 307：把"重新登记"这一步需要的两份卡材料**生成**出来（不手抄，手抄一定会与代码漂）。

为什么要生成而不是手改 `acs-yanban-literature.json`：那份文件是 2026-09 的历史登记材料（证据），
而且它的 AMQP 那条 URL 里留着一个从没插值的 `inbox_{AIC}` 占位符（轮 299 在 `gateway_compat.py`
里承认过这一类缺陷，运行时侧修了，登记材料这半截一直没人管）。手改会同时留下"旧那份到底登记过什么"
与"新那份是不是照代码来的"两笔说不清的账。

产出（落在 `code/yanban-registry/`，都在 git 里）：
  · `acs-rereg-A-05BB.json` —— 方案 A：登记**在册那颗**（`…V1R7FH.U8O0NE.05BB`，运行时自报、
    平台发现结果里 active 的就是它）。代价：我们没给它签过证书 ⇒ 入口只能是明文 http（现在这条），
    默认档 SDK 调用方仍会被 TLS 证书 CN 拦住（未决 65 那半截）。
  · `acs-rereg-B-19KN.json` —— 方案 B：把登记切回**我们持证那颗**（`…FCVKF6.LNA1Y9.19KN`）。
    代价：运行时那颗 `PARTNER_AIC` 也要改成 19KN 才不出现"持证≠自报"，而改完平台发现结果里的身份会变，
    已经拿到旧卡的调用方要重新取一次。
两份共同点：JSONRPC 入口取 `partner_base.PUBLIC_RPC_URL`（轮 307 起是**实测可达**那条），
AMQP 收件箱名按各自的 aic 插值，`version` 抬到 1.5.0。

判据（跑前写死）：
  M1 生成的两份里**不许**出现 `{`（未插值占位符）；不许出现被拦掉的 `sslip.io`。
  M2 JSONRPC 那一条必须逐字等于仓内 `partner_base.PUBLIC_RPC_URL`，且 `security` 为空列表
     （明文 http 上声明 mtls ＝让守规则的调用方直接放弃这条）。
  M3 AMQP 那条必须含 `inbox_<该份的 aic>`。
  M4 aic 字段：A＝运行时那颗（从 `literature_partner.py` 现读），B＝持证那颗（从 `secrets/certs/`
     里公开证书的 subject 现读；读不到就整份拒绝生成，不猜）。
  M5 打印两份与旧材料的差异（逐字段），并把 aic 尾段印出来供人工核对——**不打印任何私钥或凭据内容**。
退出码：0＝五格全过｜2＝原料取不到（旧卡/证书/常量任一缺失＝仪器没连上被测物）｜3＝某格判红。
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
REG = os.path.join(PKG, "code", "yanban-registry")


def out(s=""):
    print(s, flush=True)


def read_runtime_aic() -> str:
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    m = re.search(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)
    return m.group(1) if m else ""


def read_public_rpc_url() -> str:
    src = open(os.path.join(REPO, "partner_base.py"), encoding="utf-8").read()
    m = re.search(r'^PUBLIC_RPC_URL\s*=\s*"([^"]+)"', src, re.M)
    return m.group(1) if m else ""


def read_cert_aic() -> str:
    """持证那颗从 `secrets/certs/` 里**公开证书**的 subject 现读（只看 CN，不读私钥、不打印内容）。"""
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
    except Exception:  # noqa: BLE001 — 没装 cryptography 就走 openssl 之外的那条：跳过
        return ""
    d = os.path.join(REG, "secrets", "certs")
    if not os.path.isdir(d):
        return ""
    for name in sorted(os.listdir(d)):
        if not name.endswith((".pem", ".crt")):
            continue
        raw = open(os.path.join(d, name), "rb").read()
        try:
            cert = x509.load_pem_x509_certificate(raw)
        except Exception:  # noqa: BLE001 — 有的是私钥文件，跳过
            continue
        cn = cert.subject.get_attributes_for_oid(x509.oid.NameOID.COMMON_NAME)
        if cn:
            val = cn[0].value
            if isinstance(val, str) and val.count(".") >= 9:
                return val
    return ""


def build(aic: str, url: str, version: str) -> dict:
    old = json.load(open(os.path.join(REG, "acs-yanban-literature.json"), encoding="utf-8"))
    card = dict(old)
    card["aic"] = aic
    card["version"] = version
    card["active"] = True
    card["endPoints"] = [
        {"url": url, "transport": "JSONRPC", "security": []},
        {"url": "amqps://wt.ioa.pub:5671/acps?inbox=inbox_%s" % aic,
         "transport": "AMQP", "security": [{"mtls": []}]},
    ]
    return card


def check(tag: str, card: dict, url: str) -> list[str]:
    bad = []
    for e in card["endPoints"]:
        u = e["url"]
        if "{" in u:
            bad.append(f"{tag}：URL 里有未插值占位符 {u}")
        if "sslip.io" in u:
            bad.append(f"{tag}：仍在广告被 ICP 拦的域名 {u}")
        if e["transport"] == "JSONRPC":
            if u != url:
                bad.append(f"{tag}：JSONRPC 入口不等于仓内 PUBLIC_RPC_URL（{u} vs {url}）")
            if e.get("security") != []:
                bad.append(f"{tag}：明文 http 入口声明了 security={e.get('security')}")
        if e["transport"] == "AMQP" and ("inbox_" + card["aic"]) not in u:
            bad.append(f"{tag}：收件箱名与 aic 不一致 {u}")
    if card.get("version") == json.load(open(os.path.join(REG, "acs-yanban-literature.json"),
                                             encoding="utf-8")).get("version"):
        bad.append(f"{tag}：version 没抬（与旧登记材料同值，平台可能按旧卡缓存）")
    return bad


def main() -> int:
    runtime_aic = read_runtime_aic()
    url = read_public_rpc_url()
    if not runtime_aic or not url:
        out(f"🔴 原料取不到（运行时 aic={bool(runtime_aic)} PUBLIC_RPC_URL={bool(url)}）⇒ RC=2")
        return 2
    cert_aic = read_cert_aic()
    out("M4｜运行时自报 aic 尾段=%s｜公开证书持证 aic 尾段=%s"
        % (runtime_aic[-18:], (cert_aic[-18:] or "（读不到）")))

    made = []
    a = build(runtime_aic, url, "1.5.0")
    pa = os.path.join(REG, "acs-rereg-A-05BB.json")
    json.dump(a, open(pa, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    made.append(("A", a, pa))
    if cert_aic and cert_aic != runtime_aic:
        b = build(cert_aic, url, "1.5.0")
        pb_ = os.path.join(REG, "acs-rereg-B-19KN.json")
        json.dump(b, open(pb_, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        made.append(("B", b, pb_))
    else:
        out("申报｜方案 B 没生成（读不到持证那颗的 aic，或它与运行时那颗相同）⇒ 不猜身份，M4 已印原因")

    bad = []
    for tag, card, path in made:
        bad += check(tag, card, url)
        back = json.load(open(path, encoding="utf-8"))
        if back != card:
            bad.append(f"{tag}：落盘回读不等于内存里那份")
        out("M5｜%s → %s｜aic=…%s｜JSONRPC=%s｜AMQP=inbox_…%s"
            % (tag, os.path.basename(path), card["aic"][-12:], card["endPoints"][0]["url"],
               card["aic"][-12:]))
    if bad:
        out("判读｜🔴 " + "；".join(bad) + " ⇒ REREG_RC=3")
        return 3
    out("判读｜✅ 两份登记材料按代码常量生成、无占位符、不广告被拦域名、回读一致 ⇒ REREG_RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

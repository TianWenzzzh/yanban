#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""轮 316 验收探针：从**公网 mTLS 通道**验主题抽取是否修好。

用法（在 code/team-repo/ops/ 下）：
    PYTHONPATH=../../ACPs-community/acps-sdk python probe_r316_topic.py

它做三件事：
1. 读 TLS 对端证书的 CN，与在册 AIC 逐字比对（证书错位是另一类事故）；
2. 用平台默认档那种**身份绑定**客户端真发几个任务，检查抽出来的是不是真主题；
3. 打印一条表：输入 → 抽出的主题 → 送库查询 → 判定。

判定标准：抽出的主题必须等于输入里的关键词；出现「相关」「论文」「检索」「主题」
这类泛化尾巴即判失败（那正是本轮要修的缺陷）。
"""
import asyncio
import os
import re
import ssl
import sys
import tempfile
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "..", "ACPs-community", "acps-sdk"))

from acps_sdk.aip import AipRpcClient, TaskState, TextDataItem  # noqa: E402

PARTNER_URL = "https://47.95.252.83:8443/rpc"
AIC = "1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO"
LEADER = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"
CERTS = os.path.join(REPO, "..", "yanban-registry", "secrets", "certs")

# (输入, 期望抽出的主题)
# 🔴 轮 317 追加了英文那几行：主题抽取的正则原本全是中文关键词驱动，英文术语一条都不认
#    （"multi-agent systems" 被截成 "multi"、或落到"论文""相关"这类泛化尾巴），
#    而 Leader 的任务原文里真主题就躺在引号里 ⇒ 这几条是那个缺陷的回归钉子。
CASES = [
    # ── 英文（轮 317）──
    ('请用学术检索能力检索你补充的研究主题"multi-agent systems"。主题是一个名词短语就行',
     "multi-agent systems"),
    ("请用学术检索能力检索 multi-agent systems", "multi-agent systems"),
    ("search for papers on multi-agent systems", "multi-agent systems"),
    ("请检索 multi-agent systems 相关的论文 3 篇", "multi-agent systems"),
    ("multi-agent systems", "multi-agent systems"),
    ("主题：钓鱼网站，请检索相关论文 3 篇", "钓鱼网站"),
    ("请检索「钓鱼网站」主题的论文 3 篇", "钓鱼网站"),
    ("研究主题是钓鱼网站，请找 3 篇论文", "钓鱼网站"),
    ("检索主题为钓鱼网站的相关文献 3 篇", "钓鱼网站"),
    ("请就钓鱼网站这一主题检索 3 篇论文", "钓鱼网站"),
    ("检索钓鱼网站主题的论文 3 篇", "钓鱼网站"),
    ("检索钓鱼网站相关的论文 3 篇", "钓鱼网站"),
    ("检索多智能体协作的文献 3 篇", "多智能体协作"),
    ("请用学术检索能力检索主题：钓鱼网站", "钓鱼网站"),
]

GENERIC = ("相关", "论文", "文献", "检索", "搜索", "主题", "资料", "文章", "方面")


def _norm_pem(path):
    data = open(path, "rb").read().replace(b"\r\n", b"\n")
    fd, p = tempfile.mkstemp(suffix=".pem")
    os.write(fd, data)
    os.close(fd)
    return p


def _trust_chain():
    for name in ("r308_05BB_trust.pem", "trust-bundle.pem"):
        p = os.path.join(CERTS, name)
        if os.path.exists(p):
            return _norm_pem(p)
    raise SystemExit(f"找不到信任链：{CERTS}")


def check_cert():
    import socket
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection(("47.95.252.83", 8443), timeout=15) as s:
        with ctx.wrap_socket(s) as ss:
            der = ss.getpeercert(binary_form=True)
    tmp = os.path.join(tempfile.gettempdir(), "yb_peer.pem")
    open(tmp, "w").write(ssl.DER_cert_to_PEM_cert(der))
    d = ssl._ssl._test_decode_cert(tmp)
    cn = None
    for item in d["subject"]:
        if isinstance(item[0], (tuple, list)):
            for k, v in item:
                if k == "commonName":
                    cn = v
        elif item[0] == "commonName":
            cn = item[1]
    ok = cn == AIC
    print(f"[证书] CN = {cn}")
    print(f"[证书] 与在册 AIC 逐字一致：{ok}    有效期至 {d['notAfter']}")
    return ok


async def call(client, question):
    sid, tid = f"r316-{uuid.uuid4()}", f"r316-{uuid.uuid4()}"
    t0 = time.monotonic()
    task = await client.start_task(session_id=sid, task_id=tid, user_input=question)
    while task.status.state in (TaskState.Accepted, TaskState.Working):
        if time.monotonic() - t0 > 60:
            raise TimeoutError("超过 60 秒")
        await asyncio.sleep(0.3)
        task = await client.get_task(task_id=tid, session_id=sid)
    text = "".join(it.text for p in (task.products or [])
                   for it in (p.dataItems or []) if isinstance(it, TextDataItem))
    topic = re.search(r"主题「(.*?)」", text)
    query = re.search(r"送库查询：`([^`]*)`", text)
    return (topic.group(1) if topic else "",
            query.group(1) if query else "",
            len(text),
            time.monotonic() - t0)


async def main():
    cert_ok = check_cert()
    ctx = ssl.create_default_context(cafile=_trust_chain())
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    client = AipRpcClient(partner_url=PARTNER_URL, leader_id=LEADER, ssl_context=ctx,
                          identity_binding_enabled=True, expected_partner_aic=AIC)
    bad = 0
    print()
    print(f"{'输入':40s} {'抽出的主题':18s} {'判定':6s} 耗时")
    print("-" * 96)
    try:
        for q, expect in CASES:
            try:
                topic, query, n, dt = await call(client, q)
            except Exception as e:
                print(f"{q[:38]:40s} {'ERR':18s} {'失败':6s} {type(e).__name__}: {str(e)[:40]}")
                bad += 1
                continue
            generic = topic in GENERIC
            ok = (topic == expect) and not generic
            bad += 0 if ok else 1
            mark = "通过" if ok else "失败"
            print(f"{q[:38]:40s} {topic[:16]:18s} {mark:6s} {dt:.2f}s")
            if query:
                print(f"{'':40s}   └ 送库查询：{query[:60]}")
    finally:
        await client.close()

    print("-" * 96)
    print(f"证书一致：{cert_ok}    主题抽取：{len(CASES) - bad}/{len(CASES)} 通过")
    if bad or not cert_ok:
        print("⇒ 仍有缺陷，槽位修复可能没上线")
        sys.exit(1)
    print("⇒ 全部通过：线上已含轮 316 的槽位主题抽取")


if __name__ == "__main__":
    asyncio.run(main())

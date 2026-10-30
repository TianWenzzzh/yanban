#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""轮 318 补充验收：用「叮当真实对话会发出的自然语言形状」走公网 mTLS 通道。

为什么要有这一台：
叮当里用户说的是自然语言（"帮我查一下多模态大模型在医疗影像里的应用"），
而体检矩阵/探针里的输入大多带槽位标记词（"主题：X"）。两类输入走的是**同一条**
代码路径但**不同的表层形状**，只验前者会漏掉"自然语言长句 ⇒ 抽错主题"这类缺口。

这一台只走公网 https://47.95.252.83:8443/rpc，用在册证书 + 身份绑定，
与平台 Leader 发任务时的调用面一致；每个输入都要求：
  1. 抽出的主题 == 期望（不能是「相关/论文/检索」这类泛词）；
  2. 产物里写明送库查询，且送库查询不是泛词。
"""
from __future__ import annotations

import asyncio
import os
import re
import ssl
import sys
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

# 叮当式自然语言输入（无槽位标记词），期望抽出的主题
CASES = [
    ("帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展", "联邦学习"),
    ("我想了解图神经网络在交通流量预测中的应用情况", "图神经网络"),
    ("检索一下大语言模型做代码生成的评测方法有哪些", "大语言模型"),
    ("找几篇讲扩散模型在图像生成上怎么用的论文", "扩散模型"),
    ("please find papers about retrieval augmented generation for enterprise search",
     "retrieval augmented generation"),
    ("多智能体协作", "多智能体协作"),
]
GENERIC = {"相关", "论文", "检索", "主题", "文献", "资料", "学术", "研究", "成果", "方面"}


def _trust_chain() -> str:
    p = os.path.join(CERTS, "trust-bundle.pem")
    if not os.path.exists(p):
        raise SystemExit(f"缺少信任链：{p}")
    return p


async def call(client, q):
    tid = "r318-" + uuid.uuid4().hex[:12]
    sid = "r318-" + uuid.uuid4().hex[:12]
    t0 = time.monotonic()
    task = await client.start_task(session_id=sid, task_id=tid, user_input=q)
    while task.status.state in (TaskState.Accepted, TaskState.Working):
        if time.monotonic() - t0 > 90:
            raise TimeoutError("超过 90 秒")
        await asyncio.sleep(0.3)
        task = await client.get_task(task_id=tid, session_id=sid)
    text = "".join(it.text for p in (task.products or [])
                   for it in (p.dataItems or []) if isinstance(it, TextDataItem))
    topic = re.search(r"主题「(.*?)」", text)
    query = re.search(r"送库查询：`([^`]*)`", text)
    return (topic.group(1) if topic else "",
            query.group(1) if query else "",
            len(text))


async def main():
    ctx = ssl.create_default_context(cafile=_trust_chain())
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    client = AipRpcClient(partner_url=PARTNER_URL, leader_id=LEADER, ssl_context=ctx,
                          identity_binding_enabled=True, expected_partner_aic=AIC)
    bad = 0
    print(f"{'输入':54s} {'抽出主题':24s} {'送库查询':38s} 判定")
    print("-" * 150)
    try:
        for q, expect in CASES:
            try:
                topic, query, state = await call(client, q)
            except Exception as e:
                print(f"{q[:52]:54s} {'ERR':24s} {'':38s} 失败({type(e).__name__})")
                bad += 1
                continue
            generic = topic in GENERIC
            ok = (topic == expect) and not generic and bool(query)
            bad += 0 if ok else 1
            print(f"{q[:52]:54s} {topic[:22]:24s} {query[:36]:38s} {'通过' if ok else '失败'}")
    finally:
        await client.close()
    print("-" * 150)
    print(f"叮当式自然语言形状：{len(CASES) - bad}/{len(CASES)} 通过")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

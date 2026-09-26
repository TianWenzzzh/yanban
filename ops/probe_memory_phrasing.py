"""首轮回复质量探针：全新项目的第一句话，不该出现「假称记得」「断在半空的编号」「全角角标」。

用法：python 输出/scripts/probe_memory_phrasing.py [base_url] [样本数]
退出码 0 = 三类缺陷一例都没有；非 0 = 有（打印命中原文）。
"""
from __future__ import annotations

import re
import sys

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://47.114.38.125:8041").rstrip("/")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 3
API = f"{BASE}/companion"

FIRST_SAYS = [
    "我想做多模态钓鱼网站检测，第一次做科研，深度学习学过一点，目标三个月内发一篇 SCI",
    "帮我把多智能体协作的文献梳理成综述提纲，我已经在看二十来篇",
    "我在准备毕业论文，想做医学图像分割，实验室只有两块 3080",
]
# 只有「指称更早对话」的说法才算假记忆；本轮之内的「你提到」是合理复述
FALSE_MEMORY = re.compile(r"(?:你?之前(?:曾)?(?:提到|说过|讲过|说到)|上次(?:你)?(?:说|提到|讲)"
                          r"|记得你(?:说|提到)|我们?之前(?:聊|谈|讨论)过?)")
EMPTY_NUM = re.compile(r"(?:\s*\d+\.)+\s*$")


def main() -> int:
    hits = num_hits = fw_hits = 0
    with httpx.Client(timeout=200.0) as c:
        for i in range(N):
            say = FIRST_SAYS[i % len(FIRST_SAYS)]
            pid = c.post(f"{API}/project", json={"name": f"首轮质量探针{i}"}).json()["project_id"]
            r = c.post(f"{API}/chat", json={"user_text": say, "project_id": pid}).json()
            reply = r.get("reply", "")
            found = FALSE_MEMORY.findall(reply)
            snap = c.get(f"{API}/project/{pid}").json()
            turns = len([m for m in snap.get("messages", []) if m["role"] == "user"])
            empty_num = bool(EMPTY_NUM.search(reply))
            fullwidth = "［" in reply or "］" in reply
            print(f"[{i + 1}] {'首轮' if turns == 1 else f'第{turns}轮'} "
                  f"假记忆={bool(found)} 空编号={empty_num} 全角角标={fullwidth} 命中词={found}")
            print(f"    {reply[:130]}")
            hits += bool(found)
            num_hits += empty_num
            fw_hits += fullwidth
    print(f"VERDICT={'RED' if hits + num_hits + fw_hits else 'GREEN'} "
          f"假记忆 {hits}/{N}、空编号 {num_hits}/{N}、全角角标 {fw_hits}/{N}")
    return 1 if hits + num_hits + fw_hits else 0


if __name__ == "__main__":
    sys.exit(main())

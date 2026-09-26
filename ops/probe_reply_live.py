"""线上单轮体检：真检索 + 真回复，看离题滤除与「摘要要点」是否真的落到回复里。

容器内跑：python /tmp/probe_reply_live.py
比整套盲评快得多，用来在长跑前先确认新链路没被自己滤空。
"""
import json
import re
import sys
import time
import urllib.request

API = "http://127.0.0.1:8041/companion"

CASES = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我手上有一批高光谱遥感图像，想找发 IEEE 的方向，但没有 GPU，只有一台轻薄本",
]


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(API + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    for say in CASES:
        t0 = time.time()
        first = post("/chat", {"user_text": say})
        pid = first["project_id"]
        # 第二轮：信息补齐后才真正走检索
        second = post("/chat", {"project_id": pid, "user_text": "目标一年发 SCI，要近两年的英文文献，开放获取优先"})
        el = time.time() - t0
        reply = second.get("reply") or ""
        papers = second.get("papers") or []
        titles = [p.get("title", "") for p in papers]
        print(f"--- {say[:22]}… （{el:.1f}s，状态 {second.get('state')}）")
        it = second.get("intent") or {}
        print(f"    intent.topic={it.get('topic')!r} current_focus={it.get('current_focus')}"
              f" extra={ {k: v for k, v in (it.get('extra') or {}).items() if k != 'raw_update'} }")
        print(f"    滤除 off_topic_dropped={second.get('off_topic_dropped')} "
              f"low_relevance={second.get('low_relevance')} 推荐 {len(papers)} 篇")
        for t in titles[:6]:
            print(f"      · {t[:96]}")
        print(f"    回复 {len(reply)} 字｜数字 {len(re.findall(r'[:：]?[0-9]+', reply))} 处｜"
              f"角标 {len(re.findall(r'\[[0-9]+\]', reply))} 个｜降级={reply.startswith('[降级]')}")
        print(f"    回复前 200 字：{reply[:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

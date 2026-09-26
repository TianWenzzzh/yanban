"""G5 复测：字数预算抬到 450—700、max_tokens 1300 之后，流式还跟得上吗。

本地直连线上实例测三件事：首字延迟 TTFB、整段完成耗时、流是否在 45s 服务端超时前收干净。
（夜里 G5 的 0.55—1.08s 是在 150—350 字预算下测的，那一档已经不代表现在的 build。）

用法：python 输出/scripts/probe_stream_latency.py [轮数]
"""
import json
import sys
import time
import urllib.request

BASE = "http://47.114.38.125:8041/companion"

CASES = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪",
]


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(r.read().decode("utf-8"))


def stream(pid: str, text: str) -> tuple[float, float, int, int, bool]:
    req = urllib.request.Request(f"{BASE}/chat/stream",
                                 data=json.dumps({"project_id": pid, "user_text": text}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    ttfb = None
    deltas = chars = 0
    done = False
    with urllib.request.urlopen(req, timeout=240) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload.startswith("{"):
                try:
                    ev = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                if "text" in ev:
                    deltas += 1
                    chars += len(ev["text"])
                    if ttfb is None:
                        ttfb = time.time() - t0
                if ev.get("error"):
                    print(f"    流内报错：{str(ev)[:160]}")
                done = done or ev.get("done") is True or "reply" in ev
    return ttfb or -1, time.time() - t0, deltas, chars, done


def main() -> int:
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    rows = []
    for i in range(rounds):
        for say in CASES:
            first = post("/chat", {"user_text": say})
            pid = first["project_id"]
            ttfb, total, deltas, chars, done = stream(pid, "目标一年发 SCI，要近两年的英文文献，开放获取优先")
            rows.append((ttfb, total, deltas, chars, done))
            print(f"  TTFB {ttfb:5.2f}s｜整段 {total:6.1f}s｜delta {deltas} 段｜{chars} 字｜收流={'是' if done else '否'}")
    ok = [r for r in rows if r[4]]
    print(f"\n样本 {len(rows)}｜收流成功 {len(ok)}/{len(rows)}"
          f"｜TTFB 中位 {sorted(r[0] for r in rows)[len(rows)//2]:.2f}s"
          f"｜整段中位 {sorted(r[1] for r in rows)[len(rows)//2]:.1f}s"
          f"｜最长 {max(r[1] for r in rows):.1f}s")
    print("判读：整段贴近或超过 45s 就是 `ask_stream` 的 timeout=45 会先掐断，得改超时或收预算。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

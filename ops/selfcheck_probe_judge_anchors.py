"""本地自检 probe_judge_anchors.py：用替身评委跑通整条代码路径。

为什么要它：探针要在云端连着跑 ~250 次模型调用（一个多小时），如果里面有个 KeyError
或字段名对不上，损失的是整段测量窗口。先用一个"永远判长的那条赢"的替身把
items_of/judge 的调用契约走一遍，再上云。

用法：python 输出/scripts/selfcheck_probe_judge_anchors.py
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROBE = HERE / "probe_judge_anchors.py"
ANCHORS = HERE / "anchor_pairs.json"


def main() -> int:
    if not ANCHORS.exists():
        print(f"缺少 {ANCHORS}，先跑 build_anchor_pairs.py", file=sys.stderr)
        return 2
    data = json.loads(ANCHORS.read_text(encoding="utf-8"))
    stub = '''"""替身 blind_eval：judge 永远判更长的那份条目清单赢，items_of 直接按行切。"""


def items_of(reply):
    lines = [l.strip()[:40] for l in (reply or "").splitlines() if len(l.strip()) > 8]
    return lines[:4]


def judge(say, x_items, y_items):
    sx, sy = sum(len(i) for i in x_items), sum(len(i) for i in y_items)
    return ("X" if sx >= sy else "Y"), "stub"
'''
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        (t / "blind_eval.py").write_text(stub, encoding="utf-8")
        (t / "anchor_pairs.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        (t / "probe_judge_anchors.py").write_text(PROBE.read_text(encoding="utf-8"), encoding="utf-8")
        # 探针写死了容器里的 /tmp 与 /app 路径，这里用同一个临时目录当 /tmp 的替身
        src = (t / "probe_judge_anchors.py").read_text(encoding="utf-8")
        src = src.replace('"/app"', repr(str(t)))
        src = src.replace('"/tmp/anchor_pairs.json"', repr(str(t / "anchor_pairs.json")))
        src = src.replace('"/tmp"', repr(str(t)))
        (t / "probe_judge_anchors.py").write_text(src, encoding="utf-8")
        done = json.loads((t / "anchor_pairs.json").read_text(encoding="utf-8"))
        done["anchors"] = done["anchors"][:3]
        done["real_pairs"] = done["real_pairs"][:3]
        (t / "anchor_pairs.json").write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, str(t / "probe_judge_anchors.py")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(r.stdout[-1500:])
        # 崩掉与"判分不达标"必须分开：SyntaxError 这类不会打印 Traceback 头，
        # 所以看该出现的读数行有没有出现，而不是看 stderr 里有没有某个词。
        if "锚点判对率" not in r.stdout:
            print("[探针没跑完，属于崩溃而非判分不达标]\n" + (r.stderr or "")[-900:], file=sys.stderr)
            return 2
        if r.stderr.strip():
            print("[stderr]", r.stderr.strip()[-500:])
        print(f"探针退出码 {r.returncode}（1 只表示锚点判对率未达 90%，链路本身是通的）")
        return 0 if r.returncode in (0, 1) else r.returncode


if __name__ == "__main__":
    raise SystemExit(main())

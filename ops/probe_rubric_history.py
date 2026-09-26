"""把六维评分卡重放到历史回复上，得到轮 52 之前的「改前基线」分布。

这些数不经评委、零模型调用，是判断「先规划再写」到底改了哪一维的唯一可靠对照。
用法（在 code/yanban 下）：python ../../输出/scripts/probe_rubric_history.py <转储文件> [...]
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
import statistics
import sys

sys.path.insert(0, str(pathlib.Path.cwd()))
from companion.conversation import mentor  # noqa: E402

MARKER = "=== PAIRS_JSON ==="


def load(p):
    t = pathlib.Path(p).read_text(encoding="utf-8", errors="replace")
    return json.loads(t.split(MARKER, 1)[1].strip().splitlines()[0])


def main():
    files = sys.argv[1:]
    if not files:
        print(__doc__)
        return 2
    tot = collections.Counter()
    rows = [r for f in files for r in load(f)]
    lens = []
    for r in rows:
        text = str(r.get("yanban", ""))
        titles = [{"title": t, "abstract": ""} for t in re.findall(r"《([^》]{10,120})》", text)]
        for k, ok in mentor.reply_rubric(text, user_text=str(r.get("say", "")), papers=titles).items():
            tot[k] += ok
        lens.append(len(text))
    n = len(rows)
    print(f"历史回复 n={n}（轮 42—50 各 build 合并，长度中位 {statistics.median(lens):.0f} 字）")
    print("逐维检出率（改前基线；轮 52 之后要看 timeline / decision 是否抬起来）：")
    for k in mentor.RUBRIC_KEYS:
        print(f"  {k:<13} {100 * tot[k] / n:>3.0f}%（{tot[k]}/{n}）")
    print("""
两处已知失真，读的时候必须带着：
  evidence：转储里没有当轮候选论文的摘要，重建的记录只剩标题，数字一律查不到 → 这里的 0% 是工具限制，
            不是产品缺陷；云端探针拿真 papers 跑，那一列才是有效读数。
  constraint：100% 说明判据太松（学生原话里几乎总能碰上几个共同词）。收紧为「命中学生自己给的
            约束词表（算力/时间/数据/水平/截止）」才算数，这一轮先如实标出来不收。""")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

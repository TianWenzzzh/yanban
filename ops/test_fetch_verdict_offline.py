"""离线验 fetch_probe_output 的新收尾判据：JSON 走「解析 + 条数」，文本仍走收尾行。

用真夹具（g96a 那 50 条）和真边车文本各喂一遍，含三个负向：条数不符、没声明条数、JSON 被截断。
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fetch_probe_output as F     # noqa: E402

FIX = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\evidence\g96_citegap_fixture.json")
# 文本这一路要拿**直接从边车取回**的那份测：g96b 是人工整理过的证据（收尾行被后面的注解挤到中间），
# 拿它当边车样本会让"完整"与"被掐掉"两条判反——正是本轮测出来的第一件事。
SIDECAR = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\evidence\g96a_citegap_online.txt")

CASES = [
    ("JSON 完整且声明条数对", FIX.read_bytes(), True, 50, 0),
    ("JSON 完整但没声明条数（不许判完整）", FIX.read_bytes(), True, None, 4),
    ("JSON 条数不符（要 60 只有 50）", FIX.read_bytes(), True, 60, 4),
    ("JSON 被截断（半份文件）", FIX.read_bytes()[:300], True, 50, 2),
    ("边车文本以收尾行结束", SIDECAR.read_bytes(), False, None, 0),
    ("边车文本被掐掉最后 5 行", b"\n".join(SIDECAR.read_bytes().splitlines()[:-5]), False, None, 4),
]


def main() -> int:
    n_rows = len(json.loads(FIX.read_bytes()))
    print(f"真夹具 g96_citegap_fixture.json 实际 {n_rows} 条\n")
    bad = 0
    for name, body, is_json, want, expect in CASES:
        rc, why = F.verdict(body, is_json, want)
        ok = rc == expect
        bad += not ok
        print(f"{'✅' if ok else '❌ 期望 RC=' + str(expect)} {name} → RC={rc}｜{why[:78]}")
    print(f"\n{'全部符合预期' if not bad else str(bad) + ' 条不符合预期'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

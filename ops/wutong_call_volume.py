"""梧桐「调用量」这一项的读表器：把 AMP access 日志数成一个能对外说的数。

为什么要单独一台：日志里混着**自队调用**与**外部智能体调用**，而官方那句附加分要的是
"被别的智能体调用的次数"。直接 `wc -l` 会把自测算成分数——这类"把自家流量读成受欢迎程度"
的错误在本项目已经犯过（线上库里 754 个项目全是自造流量那次）。

口径（跑前写死，打印时逐条说明）：
  V1 外部 = caller AIC 含平台前缀 `BUPT`（平台分配的正式 AIC 才带），或 caller 是别的服务名；
     内部 = caller ∈ {yanban-leader, leader, a2a-client} 或 AIC 含自指派段 `.1.1.YNBAN1`。
     🔴 未登录平台时无法核对对方身份，这里只按 AIC 命名空间判，报告里必须把这条口径写出来。
  V2 按日期分组（官方说"从公告发出之后开始计算"，所以日期是唯一切片）。
  V3 按被调方分组，并点名"注册在平台上的那个智能体"（literature）有没有被调到。
  V4 一条记录都没有 ⇒ 打印 RC=3 并明写"没有证据，不等于没有调用"（可能是审计路由还没上线）。

用法：容器内 `python wutong_call_volume.py`（默认 /app/logs）；
     本机 `python wutong_call_volume.py --dir 输出/证据/amp_logs`。
"""
import argparse
import collections
import glob
import json
import os
import sys

INTERNAL_NAMES = {"yanban-leader", "leader", "a2a-client"}
SELF_PREFIX = ".1.1.YNBAN1"


def classify(caller: str) -> str:
    if not caller or caller == "?":
        return "未知"
    if caller in INTERNAL_NAMES or SELF_PREFIX in caller:
        return "内部"
    return "外部" if "BUPT" in caller.upper() else "未知"


def selfcheck() -> int:
    """手算四例先过一遍：分错一类就会把自家流量数成"受欢迎程度"（本项目犯过同型错）。"""
    cases = [
        ("yanban-leader", "内部"),                                  # 名字写死的自队调用
        ("1.2.156.3088.1.1.YNBAN1.REV001.1.0000", "内部"),           # 自指派命名空间（没走平台）
        ("1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB", "外部"),   # 平台分配的正式 AIC
        ("", "未知"), ("some-other-client", "未知"),
    ]
    bad = 0
    for caller, want in cases:
        got = classify(caller)
        if got != want:
            print(f"SELF-FAIL caller={caller!r}: 期望 {want} 实得 {got}")
            bad += 1
    if bad:
        print("判读：分桶自检未过 ⇒ RC=1，不出调用量数")
        return 1
    print(f"selfcheck：{len(cases)} 例分桶与手算一致（内部/外部/未知 三态都能落对）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="/app/logs")
    ap.add_argument("--since", default="", help="只统计该日期(YYYY-MM-DD)之后的记录（公告日）")
    ap.add_argument("--selfcheck", action="store_true")
    args = ap.parse_args()
    if args.selfcheck:
        return selfcheck()

    files = sorted(glob.glob(os.path.join(args.dir, "amp_access_*.jsonl")))
    if not files:
        print(f"判读：{args.dir} 下没有任何 amp_access_*.jsonl ⇒ RC=3（没有证据，不等于没有调用）")
        return 3
    by_day: collections.Counter = collections.Counter()
    by_class: collections.Counter = collections.Counter()
    by_callee: collections.Counter = collections.Counter()
    ext_rows = []
    total = skipped = 0
    for p in files:
        for line in open(p, encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue
            ts = (d.get("timestamp") or "")[:10]
            if args.since and ts and ts < args.since:
                continue
            total += 1
            b = d.get("body") or {}
            cls = classify(((b.get("caller") or {}).get("aic")) or "")
            by_class[cls] += 1
            by_day[ts or "?"] += 1
            by_callee[((b.get("callee") or {}).get("serviceName")) or "?"] += 1
            if cls == "外部":
                ext_rows.append((ts, ((b.get("caller") or {}).get("aic")),
                                 ((b.get("callee") or {}).get("serviceName"))))
    print(f"读取 {len(files)} 个文件｜计入 {total} 条｜解析失败 {skipped} 条"
          + (f"｜切片 since={args.since}" if args.since else "｜未做日期切片"))
    print("\nV1 按调用方类别：", dict(by_class.most_common()))
    print("   口径：外部=caller AIC 含平台前缀 BUPT；内部=yanban-leader/leader/a2a-client 或自指派段 .1.1.YNBAN1；其余=未知")
    print("\nV2 按日期：")
    for k in sorted(by_day):
        print(f"   {k}  {by_day[k]}")
    print("\nV3 按被调方：")
    for k, v in by_callee.most_common():
        print(f"   {k:22s} {v}")
    lit = [r for r in ext_rows if (r[2] or "").startswith(("yanban-literature", "literature"))]
    print(f"\n注册在梧桐上的那个智能体（literature）被外部调用 {len(lit)} 次")
    for r in ext_rows[:12]:
        print("   外部调用：", r[0], r[1], "→", r[2])
    if not ext_rows:
        print("判读：外部调用 0 次 ⇒ RC=0（这是当前事实，不是故障）；要涨这个数需要**别的团队的注册智能体**发起调用")
        return 0
    print(f"判读：外部调用 {len(ext_rows)} 次 ⇒ RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""梧桐「调用量」这一项的读表器：把 AMP access 日志数成一个能对外说的数。

为什么要单独一台：日志里混着**自队调用**与**外部智能体调用**，而官方那句附加分要的是
"被别的智能体调用的次数"。直接 `wc -l` 会把自测算成分数——这类"把自家流量读成受欢迎程度"
的错误在本项目已经犯过（线上库里 754 个项目全是自造流量那次）。

口径（跑前写死，打印时逐条说明）：
  V1 外部 = caller AIC 含平台前缀 `BUPT`（平台分配的正式 AIC 才带），或 caller 是别的服务名；
     内部 = caller ∈ {yanban-leader, leader, a2a-client} **或 caller 命中"自家 AIC 集合"**
     （集合从运行时现读：`partners.toml` 里的 aic 字段 ∧ `leader_card.LEADER_AIC`，见 self_aics()）；
     自测 = caller 命中 `selftest_callers.txt`（轮 306 加，🔴 判定排在外部之前，
        因为自测时填过含 BUPT 的自编 AIC；单列这一档就是为了让"外部"那个数不被自家测试冒充）；
     未知 = 其余（🔴 别的团队的自指派段也会落这里，所以"未知"不许被并进"内部"，也不许当外部）。
     🔴 未登录平台时无法核对对方身份，这里只按 AIC 命名空间判，报告里必须把这条口径写出来。
     🔴 轮 300 实测的旧洞：旧尺只认 `.1.1.YNBAN1`，而 leader 那颗是 `…1.1.LDR001…` ⇒
     一次自测调用（P2/P3）被数进「未知」而不是「内部」，读起来像"来了三个不明来源的调用方"。
     方向安全性检查过：这条修法**只会把未知挪进内部**，永不调高「外部」；反过来把非 BUPT 整片判成
     内部会吞掉别的团队的真实调用 ⇒ 所以按"现读的自家集合"点名，不按段式规律放宽。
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
import re
import sys

INTERNAL_NAMES = {"yanban-leader", "leader", "a2a-client"}
SELF_PREFIX = ".1.1.YNBAN1"      # 兼容旧读数：伙伴那几颗都带这一段
TOML_CANDIDATES = ("/app/partners.toml", "partners.toml",
                   "E:/AIC智能体迁移包/code/yanban/partners.toml")
SELFTEST_CANDIDATES = ("/app/selftest_callers.txt", "selftest_callers.txt",
                       "E:/AIC智能体迁移包/code/yanban/selftest_callers.txt")


def self_aics():
    """自家 AIC 集合从运行时现读，不抄字面量（轮 300：leader 那颗 LDR001 不在旧尺里）。
    取到多少算多少，一个都没取到就返回空集合并打印申报——空集只会把自队读成「未知」，
    方向上不会调高「外部」，所以宁可少认不可多认。"""
    s = set()
    for p in TOML_CANDIDATES:
        if os.path.exists(p):
            try:
                s |= set(re.findall(r'aic\s*=\s*"([^"]+)"',
                                    open(p, encoding="utf-8", errors="replace").read()))
            except Exception as e:
                print("  · partners.toml 读失败 %s: %s" % (p, type(e).__name__))
            break
    for mod, attr in (("/app", "leader_card"), ("", "leader_card")):
        try:
            if mod and mod not in sys.path:
                sys.path.insert(0, mod)
            import importlib
            m = importlib.import_module(attr)
            s.add(getattr(m, "LEADER_AIC"))
            break
        except Exception:
            continue
    return {x for x in s if x}


def classify(caller: str, mine=None, selftest=None) -> str:
    if not caller or caller == "?":
        return "未知"
    # 🔴 自测档排在外部判定**之前**：交付件自测时填过一颗 BUPT 段的自编 AIC
    # （`1.2.156.3088.1.BUPT.TESTTEAM.…`，轮 306 实测），按 V1 的"含 BUPT 即外部"会直接把
    # 自家测试读成"来了个外部团队"。名单见仓内 `selftest_callers.txt`。
    if selftest and caller in selftest:
        return "自测"
    if caller in INTERNAL_NAMES or SELF_PREFIX in caller:
        return "内部"
    if mine and caller in mine:
        return "内部"
    return "外部" if "BUPT" in caller.upper() else "未知"


def selftest_ids():
    """自测名单现读，取不到就返回空集合（空集合只会让自测落回原档，不会把外部数调低）。"""
    for p in SELFTEST_CANDIDATES:
        if os.path.exists(p):
            ids = set()
            for ln in open(p, encoding="utf-8", errors="replace"):
                ln = ln.strip()
                if ln and not ln.startswith("#"):
                    ids.add(ln.split()[0])
            return ids
    print("  · 没读到 selftest_callers.txt（路径候选全 miss）⇒ 自测档为空，"
          "名单里的流量会落回原档；报外部数前要确认这一点")
    return set()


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
    # 🔴 轮 300 新增三例：自家集合命中/未命中，以及"别人团队的自指派段不许被吞进内部"
    LDR = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"
    OTHER = "1.2.156.3088.1.9999.SOMECOLLEGE.XXXX.0001"
    for caller, want, m, why in [
            (LDR, "未知", set(), "自家集合取不到时宁可落「未知」——不许放宽成整片自指派段"),
            (LDR, "内部", {LDR}, "命中现读的自家集合（旧尺把 leader 那颗读成未知，轮 300 实测）"),
            (OTHER, "未知", {LDR}, "别的团队的自指派段不许被并进「内部」，否则真外部调用会被吞")]:
        got = classify(caller, m)
        if got != want:
            print("SELF-FAIL(自家集合档) caller=%r 期望 %s 实得 %s｜%s" % (caller[:34], want, got, why))
            bad += 1
    # 🔴 自测档三例（轮 306）：自测名单必须排在外部判定之前，且**永不**把自测读成外部
    FAKE_BUPT = "1.2.156.3088.1.BUPT.TESTTEAM.XXXX1111.2222"
    REAL_BUPT = "1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB"
    for caller, want, st, why in [
            (FAKE_BUPT, "自测", {FAKE_BUPT}, "含 BUPT 的自编测试 AIC 落在自测档，不许进外部"),
            (FAKE_BUPT, "外部", set(), "名单取不到时它退回原口径＝外部（所以要申报名单是否读到，别静默）"),
            (REAL_BUPT, "外部", {FAKE_BUPT}, "真实在册那颗不许被自测名单顺手吞掉")]:
        got = classify(caller, None, st)
        if got != want:
            print("SELF-FAIL(自测档) caller=%r 期望 %s 实得 %s｜%s" % (caller[:40], want, got, why))
            bad += 1
    if bad:
        print("判读：分桶自检未过 ⇒ RC=1，不出调用量数")
        return 1
    print(f"selfcheck：{len(cases) + 6} 例分桶与手算一致（内部/外部/未知/自测 四态都能落对，含自测名单两侧）")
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
    migrated: collections.Counter = collections.Counter()
    mine = self_aics()
    st = selftest_ids()
    print("S0｜自家 AIC 集合现读 %d 颗（来源＝partners.toml 的 aic 字段 ∧ leader_card.LEADER_AIC；"
          "伙伴那几颗走 `.1.1.YNBAN1` 段规则，不在这个集合里）尾段=%s"
          % (len(mine), sorted(x[-13:] for x in mine)))
    print("S0｜自测名单现读 %d 颗（来源＝selftest_callers.txt）⇒ 这些 caller 单列「自测」，不计入外部"
          % len(st))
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
            caller = ((b.get("caller") or {}).get("aic")) or ""
            cls = classify(caller, mine, st)
            # 🔴 口径变更的迁移对账（跑前写死的方向）：新尺**只许**把「未知」改判成「内部」，
            #    任何一条从 未知/内部 迁进「外部」都＝把自家或不明流量读成加分项 ⇒ 当场判红。
            old = classify(caller)
            if old != cls:
                migrated[(old, cls)] += 1
            by_class[cls] += 1
            by_day[ts or "?"] += 1
            by_callee[((b.get("callee") or {}).get("serviceName")) or "?"] += 1
            if cls == "外部":
                ext_rows.append((ts, ((b.get("caller") or {}).get("aic")),
                                 ((b.get("callee") or {}).get("serviceName"))))
    print(f"读取 {len(files)} 个文件｜计入 {total} 条｜解析失败 {skipped} 条"
          + (f"｜切片 since={args.since}" if args.since else "｜未做日期切片"))
    print("\nV1 按调用方类别：", dict(by_class.most_common()))
    print("   口径：外部=caller AIC 含平台前缀 BUPT；内部=yanban-leader/leader/a2a-client 或自指派段 .1.1.YNBAN1"
          "或命中现读的自家 AIC 集合；其余=未知（别的团队的自指派段也落这里，不并入内部）")
    bad_dir = {k: v for k, v in migrated.items() if k[1] == "外部" and k[0] != "外部"}
    print("\nV1b 口径迁移（旧尺→新尺，只申报改判过的条数）：",
          {"%s→%s" % (a, b): n for (a, b), n in migrated.most_common()} or "无一条改判")
    if bad_dir:
        print("🔴 有条目被**改判进「外部」**（%s）＝把自家/不明流量读成加分项 ⇒ 这台判红，读数作废" % bad_dir)
        return 1
    print("   方向自证：没有任何一条迁进「外部」（外部=%d 只可能不变或少）⇒ 这次改口径不会把分数读高" % by_class.get("外部", 0))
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

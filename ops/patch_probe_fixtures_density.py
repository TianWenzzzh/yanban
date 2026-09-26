"""把探针自检的 G—K 五条夹具换成"按 P1'' 判"的版本，并补 O/P 两条新夹具（按行锚点splice，不猜空白）。

为什么用脚本而不是编辑器的全文替换：这些行里同时有中英文、嵌套引号与对齐空格，
一次 `old_string` 逐字节匹配失败就是白跑一轮；锚点子串 + 行号定位是**可断言**的，
锚点对不上就 RC=2 停手，不会把文件改成半对半错。
"""
from __future__ import annotations

import pathlib
import py_compile
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROBE = ROOT / "输出" / "scripts" / "probe_plan_ab.py"

# 起点=G 那条 run 行；终点=K 的 chk 收尾行（含）。用子串认，不用整行匹配。
START = 'chk("G 两臂逐对相同'
END = 'rc == 0 and "case 7：A 违规 0 vs B 违规 5" in out'
NEW = '''    # 密度口径（P1''）下，"谁赢"由每百字接地句数决定 ⇒ 夹具必须同时钉住长度，
    # 否则 H/I 会被长度对照误判（这正是 O/P 两条要分开钉的原因）。
    rc, out = run([x for c in range(1, 21) for x in (row("A", 1, c, plan=True), row("B", 1, c))])
    chk("G 两臂逐对相同 ⇒ RC=3 且印「不出 p 值」", rc == 3 and "不出 p 值" in out, f"RC={rc}")
    rc, out = run([x for c in range(1, 21) for x in (
        row("A", 0, c, plan=True, grounded=4, cited=4, post_len=400),
        row("B", 2, c, grounded=1, cited=1, post_len=800))])
    chk("H A 每百字接地更多（且更短）⇒ 判「提高了每百字接地句数」",
        rc == 0 and "提高了每百字接地句数" in out, f"RC={rc}")
    rc, out = run([x for c in range(1, 21) for x in (
        row("A", 0, c, plan=True, grounded=1, cited=1, post_len=800),
        row("B", 0, c, grounded=4, cited=4, post_len=400))])
    chk("I B 更高 ⇒ 判「这一维更低」且写明不许外推", rc == 0 and "不许外推" in out, f"RC={rc}")
    rc, out = run([row("A", 0, c, plan=True) for c in range(1, 13)]
                  + [row("B", 2, c) for c in range(1, 4)])   # A 有 12 条，B 只回来 3 条 ⇒ 只 3 对
    chk("J 成对不足 10 ⇒ 未测（不许拿 3 对定论）", rc == 3 and "未测" in out, f"RC={rc}")
    # K：B 行**倒序**入表、且 case 7 单独给一个值 ⇒ 只有"按 case 配对"才可能印出 case 7 的那一对
    rc, out = run([x for c in range(1, 21) for x in (
        row("A", 0, c, plan=True, grounded=4, cited=4, post_len=400),
        row("B", 5 if c == 7 else 1, c, grounded=1, cited=1, post_len=800))])
    chk("K 配对按 case 不靠顺序（B 倒序也配得对）",
        rc == 0 and "case 7：A 违规 0 vs B 违规 5" in out, f"RC={rc}")
    # O：可用对被剔到下限之下 ⇒ 只许记「未测」，不许记"规划层没用"（P1'' 独有的失效模式）
    rc, out = run([x for c in range(1, 21) for x in (
        row("A", 0, c, plan=True, grounded=4, cited=4, post_len=400),
        row("B", 0, c, grounded=1, cited=1, post_len=800, cards=0 if c <= 6 else 1))])
    chk("O 可用对被剔到 <16 ⇒ 未测（不是没差别）",
        rc == 3 and "未测" in out and "剔掉 6 对" in out, f"RC={rc}")
    # P：密度差与长度**完全同向** ⇒ 拒绝归因给规划层（轮 73/77 的胜率就是被长度反向驱动的）
    rc, out = run([x for c in range(1, 21) for x in (
        row("A", 0, c, plan=True, grounded=4, cited=4, post_len=900),
        row("B", 0, c, grounded=1, cited=1, post_len=400))])
    chk("P 密度与长度同向 100% ⇒ 拒绝归因、记未决",
        rc == 3 and "归因给规划层" in out and "100%" in out, f"RC={rc}")
'''


def main() -> int:
    lines = PROBE.read_text(encoding="utf-8").splitlines()
    i0 = [i for i, ln in enumerate(lines) if START in ln]
    i1 = [i for i, ln in enumerate(lines) if END in ln]
    if len(i0) != 1 or len(i1) != 1:
        print(f"锚点不唯一（G {i0}／K {i1}）⇒ 停手，别按猜的行号改")
        return 2
    # G 的两行是 run(...) + chk(...)，所以起点要回退一行取 run
    start = i0[0] - 1
    end = i1[0] + 1
    if 'rc, out = run([x for c in range(1, 13) for x in (row("A", 1' not in lines[start]:
        print(f"起点行不是 G 的 run：{lines[start][:60]!r} ⇒ 停手")
        return 2
    print(f"替换 {start + 1}—{end} 行（{end - start} 行）⇒ 新 {len(NEW.splitlines())} 行")
    out = lines[:start] + NEW.rstrip("\n").splitlines() + lines[end:]
    PROBE.write_text("\n".join(out) + "\n", encoding="utf-8")
    try:
        py_compile.compile(str(PROBE), doraise=True)
    except Exception as e:      # noqa: BLE001 - 语法不过就还原，别把坏文件留在盘上
        PROBE.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"编译不过，已还原：{e}")
        return 2
    print("已替换并编译通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())

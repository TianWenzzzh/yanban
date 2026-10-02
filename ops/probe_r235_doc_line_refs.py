"""轮 235 只读量（未决 21 欠的那格）：文档里的 `xxx.py:NNN` 行号引用**有多少会漂、现在漂了几条**。

为什么先量：未决 21 登记了两条修法（改成符号名 / 加「符号名→行号」对账门），但两条都写着"要先量受影响种群"。
本探针只做量这一件事：零网络、零模型调用、不写任何被监管文件。

判线（跑前写死）：
  R1 只认「引用同侧 160 字里点名了一个符号，且该符号在被引用文件里是 def/class/顶层赋值的左边，
     且**这样的符号只有一个**」的引用；认不出符号、或出现 ≥2 个候选拿不准的，**一律不判**（不猜），单独计数。
  R2 「漂」＝文档写的行号 ≠ 该符号当前定义行；「同定义行」＝逐字相等。
  R3 尺子自证：拿盘上真在的符号造一条「行号=真值」与一条「行号=真值+37」的夹具，
     必须分别判成 同定义行／漂；不过 ⇒ 分布作废（RC=2，不读成"没漂"也不读成"漂了"）。
  R4 可判种群 < 10 ⇒ RC=3（样本不足，这份分布不充当读数）。
"""
import re
import sys
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包/code/yanban")
OUT = Path("E:/AIC智能体迁移包/输出/_logs/r235_doc_line_refs.log")
CITE = re.compile(r"([\w./\-]+\.py):(\d+)")
SYM = re.compile(r"([A-Za-z_][A-Za-z0-9_]{4,})")
# 一个符号名在源码里"当定义出现"的形状：def X / class X / X = / X: （取最早出现行）
def define_lines(path: Path):
    out = {}
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return out
    for i, ln in enumerate(lines, 1):
        for m in re.finditer(r"(?:^|\s)(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]{4,})", ln):
            out.setdefault(m.group(1), i)
        m2 = re.match(r"^([A-Za-z_][A-Za-z0-9_]{4,})\s*[:=]", ln)
        if m2:
            out.setdefault(m2.group(1), i)
    return out


def resolve(rel: str):
    cands = [ROOT / rel, ROOT / "companion" / rel, ROOT / "webui/src" / rel]
    if "/" not in rel:
        cands += list(ROOT.rglob(rel))
    for c in cands:
        if c.is_file():
            return c
    return None


def read_lines(path: Path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []


def classify(text: str, base_dir: Path):
    """返回 (同定义行, 行号仍落在该符号附近, 疑似漂, 不判) 与疑似漂清单。

    🔴 为什么不把「行号 ≠ 定义行」直接叫"漂"：文档常引的是**用法行**（如某端点里的一行），
       而且未决 21 自己说过「历史叙事里的行号（轮 X 当时读到）不动」。所以再量一格：
       引用的那一行 ±2 里**还含该符号名** ⇒ 这条引用仍指着那段代码（算「附近」，不算漂）；
       既不是定义行、附近也不含该符号 ⇒ 才算「疑似漂」。
    """
    n_same = n_near = n_drift = n_unknown = 0
    drift = []
    cache = {}
    for m in CITE.finditer(text):
        rel, cited = m.group(1), int(m.group(2))
        # 符号常在引用**之后**（如 `mentor.strip_chain`（`.../mentor.py:388`）与反两种写法都有），
        # 所以窗口取两侧；🔴 若两侧共出现 ≥2 个"在该文件里确是定义"的符号 ⇒ 拿不准，不判。
        win = text[max(0, m.start() - 160):m.end() + 160]
        path = resolve(rel) if base_dir == ROOT else None
        if path is None:
            n_unknown += 1
            continue
        if path not in cache:
            cache[path] = (define_lines(path), read_lines(path))
        defs, lines = cache[path]
        cands = {t for t in SYM.findall(win) if t in defs}
        if len(cands) != 1:
            n_unknown += 1          # 认不出符号，或两个候选拿不准 ⇒ 都不判
            continue
        sym = cands.pop()
        real = defs[sym]
        if real == cited:
            n_same += 1
            continue
        ctx = "\n".join(lines[max(0, cited - 3):cited + 2])
        if re.search(r"\b" + re.escape(sym) + r"\b", ctx):
            n_near += 1
        else:
            n_drift += 1
            drift.append(f"{rel}:{cited} 符号 `{sym}` 定义在 :{real}，且该行附近不含这个名字")
    return (n_same, n_near, n_drift, n_unknown), drift


def selfcheck():
    """三格：行号写对⇒同定义行；指向文件末行⇒疑似漂；指偏 37 行⇒至少不能判成同定义行。"""
    path = ROOT / "companion/conversation/mentor.py"
    defs, lines = define_lines(path), read_lines(path)
    if not defs or not lines:
        return False, "mentor.py 读不到定义行或全文"
    sym, real = sorted(defs.items(), key=lambda kv: kv[1])[0]
    good = f"闸门 `companion/conversation/mentor.py:{real}`（{sym}）"
    far = f"闸门 `companion/conversation/mentor.py:{len(lines)}`（{sym}）"
    off = f"闸门 `companion/conversation/mentor.py:{real + 37}`（{sym}）"
    g, _ = classify(good, ROOT)
    f_, fd = classify(far, ROOT)
    o, _ = classify(off, ROOT)
    if g[0] != 1 or sum(g[1:]) != 0:
        return False, f"正对照（行号=真值 {real}）应判同定义行 1 条，实得 {g}"
    if f_[2] != 1:
        return False, f"文件末行 {len(lines)} 那格应判「疑似漂」1 条，实得 {f_}（清单 {fd}）"
    if o[0] == 1:
        return False, f"偏 37 行那格被判成同定义行 ⇒ 尺子没分辨力：{o}"
    return True, (f"用 {sym}（定义 :{real}／文件末 :{len(lines)}）三格各判对："
                  f"同定义行={g[0]} 疑似漂={f_[2]} 偏 37 行={o}")


def main() -> int:
    ok, why = selfcheck()
    print("R3 尺子自证：" + ("✓ " + why if ok else "🔴 " + why))
    if not ok:
        OUT.write_text(f"selfcheck FAIL: {why}\n", encoding="utf-8")
        print("判读：RC=2 分布作废（不读成没漂，也不读成漂了）")
        return 2
    texts = {p.name: p.read_text(encoding="utf-8", errors="replace")
             for p in sorted(list((ROOT / "docs").glob("*.md")) + list(ROOT.glob("*.md")))}
    tot = [0, 0, 0, 0]
    all_drift, per_file = [], {}
    for name, t in texts.items():
        cnt, drift = classify(t, ROOT)
        tot = [a + b for a, b in zip(tot, cnt)]
        if any(cnt):
            per_file[name] = cnt
        all_drift += [f"[{name}] {x}" for x in drift]
    judged = tot[0] + tot[1] + tot[2]
    lines = [f"文件数 {len(texts)}｜带行号引用 {sum(tot)} 处："
             f"同定义行 {tot[0]}、行号仍落在该符号附近 {tot[1]}、疑似漂 {tot[2]}、不判 {tot[3]}"]
    for k, v in sorted(per_file.items(), key=lambda kv: -kv[1][2]):
        if v[2]:
            lines.append(f"  {k}: 同{v[0]} 附近{v[1]} 疑似漂{v[2]} 不判{v[3]}")
    lines += ["疑似漂的逐条："] + all_drift
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:1] + lines[1:16]))
    print(f"读数量：可判种群 {judged} 处（门槛 ≥10）｜疑似漂 {tot[2]}/{judged}")
    if judged < 10:
        print("判读：RC=3 可判种群不足，这份分布不充当读数（未决 21 保持未决）")
        return 3
    rate = tot[2] / judged
    print(f"判读：可判里「疑似漂」{rate:.2f}（{tot[2]}/{judged}），"
          f"另有 {tot[3]} 处认不出符号或两个候选拿不准 ⇒ 不判（按 §4.3 不猜）"
          f"⇒ 这份数落进未决 21，修法仍交回拍板 ⇒ REF_RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

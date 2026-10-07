#!/usr/bin/env python3
"""轮 309：证明 `tests2/test_sources_relevance_r309.py` 那八条判线真的会咬人（五植入＋一等价改写）。

每枚植入只改 `sources.py` 一处，跑那五条要求**它判红且红在名下**，然后按字节写回原始件；
等价改写（换个写法、语义不动）必须照绿——否则判线认的是字面而不是语义。
退出码：0=四枚都符合预期，3=有枚不符。
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(c for c in [HERE, *HERE.parents] if (c / "输出" / "scripts").is_dir())
SRC = ROOT / "code" / "yanban" / "sources.py"
PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"
TARGET = "tests2/test_sources_relevance_r309.py"


def run() -> tuple[int, str]:
    p = subprocess.run([str(PY), "-m", "pytest", TARGET, "-q", "-p", "no:cacheprovider"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(ROOT / "code" / "yanban"), timeout=600)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def patch(old: str, new: str) -> bytes:
    raw = SRC.read_bytes()
    text = raw.decode("utf-8")
    assert text.count(old) == 1, "锚点命中 %d 次（期望 1）：%r" % (text.count(old), old[:60])
    SRC.write_bytes(text.replace(old, new, 1).encode("utf-8"))
    return raw


def check(name: str, want_red: bool, rc: int, out: str, needles: tuple[str, ...] = ()) -> str | None:
    red = rc != 0
    failed_tests = [l.split("::")[-1] for l in out.splitlines() if l.startswith("FAILED ")]
    if red != want_red:
        return "%s：期望 %s，实际 rc=%d，红在 %s" % (name, "红" if want_red else "绿", rc, failed_tests)
    if want_red:
        if needles and not any(n in " ".join(failed_tests) for n in needles):
            return "%s：红了但没红在名下（期望含 %s，实际 %s）" % (name, needles, failed_tests)
        print("%s|红在：%s" % (name, " ".join(failed_tests)[:150]), flush=True)
    else:
        print("%s|绿 rc=0" % name, flush=True)
    return None


def main() -> int:
    pristine = SRC.read_bytes()
    problems: list[str] = []
    try:
        rc, out = run()
        if rc != 0:
            print("基线就没绿，先修用例：rc=%d %s" % (rc, out[-500:]), flush=True)
            print("PLANT_RC=3", flush=True)
            return 3
        print("基线|%s" % (next((l for l in out.splitlines() if " passed" in l), "没读到计数行")
                           + " rc=0"), flush=True)

        # P1 拆掉英译：送库查询退回中文原词
        raw = patch("    en = await _english_query(topic) if _needs_en_translation(topic) else topic",
                    "    en = topic")
        rc, out = run()
        problems.append(check("P1 拆掉英译", True, rc, out, ("english", "relevance_r309")))
        SRC.write_bytes(raw)

        # P2 拆掉相关性尺子：滤除那一步变 no-op
        raw = patch("        kept = filter_relevant(items, tokens)", "        kept = list(items)")
        rc, out = run()
        problems.append(check("P2 拆掉相关性滤除", True, rc, out, ("off_topic", "dropped")))
        SRC.write_bytes(raw)

        # P3 译成后把中文原词一起送库（产品注释点名的混源形状）
        raw = patch("    query = en if translated else topic",
                    "    query = (en + ' ' + topic) if translated else topic")
        rc, out = run()
        problems.append(check("P3 原词与译文一起送库", True, rc, out, ("english",)))
        SRC.write_bytes(raw)

        # P4 拆掉同篇双号的归一（把题名长度门限抬到永远不满足）
        raw = patch("        if len(key) >= 12:", "        if len(key) >= 999:")
        rc, out = run()
        problems.append(check("P4 拆掉题名归一去重", True, rc, out, ("two_dois",)))
        SRC.write_bytes(raw)

        # P5 拆掉"裁到调用方要的数"那一步（多取少裁 ⇒ 要 3 篇列 6 篇）
        raw = patch("    listed = uniq[:max(limit, 1)]", "    listed = uniq")
        rc, out = run()
        problems.append(check("P5 拆掉条数裁剪", True, rc, out, ("overfetch",)))
        SRC.write_bytes(raw)

        # E1 等价改写：语义不动，只换个写法
        raw = patch("    translated = bool(en) and en != topic",
                    "    translated = en != topic and bool(en)")
        rc, out = run()
        problems.append(check("E1 等价改写", False, rc, out))
        SRC.write_bytes(raw)

        problems = [p for p in problems if p]
        for p in problems:
            print("PROBLEM|%s" % p, flush=True)
        same = SRC.read_bytes() == pristine
        print("RESTORED|逐字相等=%s" % same, flush=True)
        print("PLANT_RC=%d" % (0 if not problems and same else 3), flush=True)
        return 0 if (not problems and same) else 3
    finally:
        if SRC.read_bytes() != pristine:
            SRC.write_bytes(pristine)
            print("FINALLY|已按原始字节写回", flush=True)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""轮 309：证明 `selftest_r309_shipper_routes.py` 那六格判线**真的会咬人**。

形状：每枚植入都对上报器做一次「改一行」的补丁，跑一次离线自测要求它判红（RC=3 且 FAIL 行落在
被植入的那一格），随后按字节写回**改动前保存的原始字节**，再跑一次要求它回到绿。
六枚（五植入 + 一等价改写）：
  P1 路由表去掉心跳 ⇒ 心跳文件一条都不转 ⇒ V4（同代新文件从 0 起转）该红
  P2 S1b 关掉（换代也把老文件从 0 起转）⇒ V3 该红（会把 50 行历史心跳灌出去）
  P3 未知前缀也塞进 amp.access ⇒ V2 该红（污染「被调用次数」口径，正是要拦的形状）
  P4 位点不续传（每次从 0 起）⇒ V4 的「已转发的行不许重发」该红
  P5 心跳放宽回整族 `amp_heartbeat_*` ⇒ V6 该红（内部合成号会进平台共享的 alive 读模型）
  E1 等价改写（给条件加括号）⇒ 必须照绿：证明判线认的是语义不是字面
退出码：0=五枚全部符合预期，3=有枚不符（植入没开火 / 等价改写把门弄红 / 还原没回到原字节）。
"""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve()


def _root(p: pathlib.Path) -> pathlib.Path:
    for cand in [p, *p.parents]:
        if (cand / "输出" / "scripts").is_dir():
            return cand
    raise SystemExit("找不到仓库根")


ROOT = _root(HERE.parent)
SHIP = ROOT / "输出" / "scripts" / "amp_ship_r308c.py"
SELF = ROOT / "输出" / "scripts" / "selftest_r309_shipper_routes.py"
PY = ROOT / "code" / "yanban" / ".venv" / "Scripts" / "python.exe"


def run_selftest() -> tuple[int, str]:
    proc = subprocess.run([str(PY), str(SELF)], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def patch(old: str, new: str, *, count: int = 1) -> bytes:
    """对上报器做一次字面替换，返回**改动前**的原始字节（调用方负责写回）。"""
    raw = SHIP.read_bytes()
    text = raw.decode("utf-8")
    hits = text.count(old)
    assert hits == count, "锚点命中 %d 次（期望 %d）：%r" % (hits, count, old[:60])
    SHIP.write_bytes(text.replace(old, new, count).encode("utf-8"))
    return raw


def restore(raw: bytes) -> None:
    SHIP.write_bytes(raw)
    assert SHIP.read_bytes() == raw, "🔴 还原后的字节与保存的原始字节不一致"


def check(name: str, want_red: bool, rc: int, out: str) -> str | None:
    got_red = rc == 3 and "SHIPSELF|FAIL" in out
    if got_red != want_red:
        return "%s：期望 %s，实际 rc=%d 输出末行=%r" % (
            name, "红" if want_red else "绿", rc, out.strip().splitlines()[-1:])
    if want_red:
        fail_lines = [l for l in out.splitlines() if l.startswith("FAIL|")]
        print("%s|红在：%s" % (name, " / ".join(x[:70] for x in fail_lines)), flush=True)
    else:
        print("%s|绿（rc=0）" % name, flush=True)
    return None


def main() -> int:
    pristine = SHIP.read_bytes()
    try:
        return _run(pristine)
    finally:
        # 任何中途异常（锚点不唯一、子进程崩）都不许把植入留在线上那份文件里
        if SHIP.read_bytes() != pristine:
            SHIP.write_bytes(pristine)
            print("FINALLY|发现文件与进来时不一致，已按原始字节写回", flush=True)


def _run(pristine: bytes) -> int:
    rc, out = run_selftest()
    if rc != 0:
        print("基线就没绿，先修自测本身：rc=%d\n%s" % (rc, out[-800:]), flush=True)
        print("PLANT_RC=3", flush=True)
        return 3
    print("基线|SHIPSELF|OK rc=0", flush=True)

    problems: list[str] = []

    # P1：路由表去掉心跳
    raw = patch('"amp_access:amp.access,amp_heartbeat_yanban-literature:amp.heartbeat"',
                '"amp_access:amp.access"')
    rc, out = run_selftest()
    problems.append(check("P1 去掉心跳路由", True, rc, out))
    restore(raw)

    # P5：心跳放宽回整族 `amp_heartbeat_*`（＝把「只转在册那颗」这条决定拆掉）⇒ V6 该红
    raw = patch("amp_heartbeat_yanban-literature:amp.heartbeat", "amp_heartbeat:amp.heartbeat")
    rc, out = run_selftest()
    problems.append(check("P5 心跳放宽回整族", True, rc, out))
    restore(raw)

    # P2：S1b 关掉——换代也把老文件从 0 起转
    raw = patch("off = size if stale_gen else 0", "off = 0")
    rc, out = run_selftest()
    problems.append(check("P2 关掉 S1b", True, rc, out))
    restore(raw)

    # P3：未知前缀塞进 amp.access（定位「return topic」之后第一个 return None，避开行尾差异）
    before = SHIP.read_bytes().decode("utf-8")
    assert before.count("return topic") == 1, "topic_for 的锚点不唯一"
    idx = before.index("return topic")
    tail_idx = before.index("    return None", idx)
    original = SHIP.read_bytes()
    SHIP.write_bytes((before[:tail_idx] + '    return "amp.access"' +
                      before[tail_idx + len("    return None"):]).encode("utf-8"))
    rc, out = run_selftest()
    problems.append(check("P3 未知前缀也转", True, rc, out))
    restore(original)

    # P4：位点不续传（每次从 0 起 ⇒ 已转发的行重发）
    raw = patch("""                off = st["files"].get(name)""",
                """                off = None
                _ = st["files"].get(name)""")
    rc, out = run_selftest()
    problems.append(check("P4 位点不续传", True, rc, out))
    restore(raw)

    # E1：等价改写必须静默
    raw = patch("off = size if stale_gen else 0", "off = size if (stale_gen) else 0")
    rc, out = run_selftest()
    problems.append(check("E1 等价改写", False, rc, out))
    restore(raw)

    problems = [p for p in problems if p]
    for p in problems:
        print("PROBLEM|%s" % p, flush=True)
    final_sha = hashlib.sha256(SHIP.read_bytes()).hexdigest()[:12]
    print("RESTORED|sha8=%s size=%d" % (final_sha, SHIP.stat().st_size), flush=True)
    print("PLANT_RC=%d" % (0 if not problems else 3), flush=True)
    return 0 if not problems else 3


if __name__ == "__main__":
    sys.exit(main())

"""轮 153 的仪器自检：证明「放行线只许一处定义」这条判据真的会咬人。

两场植入 + 一场正对照，全部在真文件上做、做完按字节还原（还原后逐字节比对，不留残余）：
  P1 抄第二遍：把 ready_for_search 里的 `line` 换成硬编码 0.52/0.05 —— 默认值下行为一模一样，
     只有「参数化放行线两扇门必须同答案」那条会红。这正是轮 153 要防的漂移形状。
  P2 常量与显示脱钩：把 meta_event 的 ready_threshold 改成钉死 0.52 —— 改常量时卡片就会说谎，
     要红在「meta 带的线必须等于 search_threshold(这份意图)」那条。
  C1 正对照：只改 SEARCH_THRESHOLD 常量（0.52→0.47），**期望全绿**——
     证明测试取的是签名/常量而不是字面量；若这里红了，说明我自己抄了第二份。
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
CLAR = ROOT / "companion/intent/clarification.py"
DMGR = ROOT / "companion/conversation/dialogue_manager.py"
PY = str(ROOT / ".venv/Scripts/python.exe")


def patch(path: pathlib.Path, old: str, new: str) -> bytes:
    raw = path.read_bytes()
    o, n = old.replace("\n", "\r\n").encode("utf-8"), new.replace("\n", "\r\n").encode("utf-8")
    assert raw.count(o) == 1, f"{path.name} 锚点命中 {raw.count(o)} 次（要恰好 1 次）"
    path.write_bytes(raw.replace(o, n))
    return raw


def clear_pyc() -> int:
    """🔴 植入后必须让字节码缓存失效：`.pyc` 的校验键是（源文件 mtime 秒, 字节长度）。

    首跑时 C1 把 `0.52` 换成 `0.47`——**长度一模一样**，同一秒内 Python 继续吃旧 `.pyc`，
    那场「全绿」其实测的是没被改过的模块（P1/P2 是多行替换、长度变了，才是真植入）。
    症状后来在运行时暴露：文件里写着 0.52，`cl.SEARCH_THRESHOLD` 读出来是 0.47。
    """
    n = 0
    for pyc in (ROOT / "companion").rglob("*.pyc"):
        pyc.unlink()
        n += 1
    return n


def run() -> tuple[int, str]:
    clear_pyc()
    r = subprocess.run([PY, "-m", "pytest", "tests2/test_progress_meta.py", "-q", "--no-header", "-p", "no:cacheprovider"],
                       capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
    return r.returncode, (r.stdout or "").replace("\r\n", "\n")


def red_names(out: str) -> list[str]:
    return [ln.split("::")[1].split()[0] for ln in out.splitlines() if ln.startswith("FAILED")]


def main() -> int:
    bad = []

    print("=== P1 把放行线抄第二遍（硬编码 0.52/0.05）⇒ 期望红 ===")
    orig = patch(CLAR, "    line = search_threshold(intent, threshold)\n    if line is None:\n        return True, c\n    return c >= line, c",
                 "    if enough_facts(intent):\n        return True, c\n"
                 "    if intent.research_stage == \"unknown\":\n        return c >= 0.52 + 0.05, c\n    return c >= 0.52, c")
    rc, out = run()
    names = red_names(out)
    print(f"  RC={rc} 红在：{names}")
    if rc == 0 or not names:
        bad.append("P1 植入后测试全绿 ⇒ 这条判据是装饰")
    CLAR.write_bytes(orig)

    print("\n=== P2 meta 的线钉成字面量 ⇒ 期望红 ===")
    orig2 = patch(DMGR, '"ready_threshold": search_threshold(it),', '"ready_threshold": 0.52,')
    rc, out = run()
    names2 = red_names(out)
    print(f"  RC={rc} 红在：{names2}")
    if rc == 0 or not names2:
        bad.append("P2 植入后测试全绿 ⇒ meta 与产品函数脱钩没人管")
    DMGR.write_bytes(orig2)

    print("\n=== C1 正对照：只改常量 0.52→0.47 ⇒ 期望全绿（证明没抄第二份）===")
    orig3 = patch(CLAR, "SEARCH_THRESHOLD = 0.52", "SEARCH_THRESHOLD = 0.47")
    clear_pyc()
    # 先自证植入真的进了被测进程：长度相同的植入最容易被 .pyc 骗过去
    probe = subprocess.run([PY, "-c", "import sys;sys.path.insert(0,'.');"
                                   "from companion.intent import clarification as c;print(c.SEARCH_THRESHOLD)"],
                           capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
    got = (probe.stdout or "").strip()
    print(f"  运行时读到的常量: {got}（要 0.47，否则这场什么都没测）")
    if got != "0.47":
        bad.append(f"C1 植入没进运行时（读到 {got}）⇒ 那场「全绿」不算正对照")
    rc, out = run()
    print(f"  RC={rc} 红在：{red_names(out)}")
    if rc != 0:
        bad.append("C1 只改常量就把测试改红 ⇒ 测试里钉了字面量，派生是假的")
    CLAR.write_bytes(orig3)

    print("\n=== 还原核对 ===")
    for p, o in ((CLAR, orig), (DMGR, orig2), (CLAR, orig3)):
        print(f"  {p.name} 现字节 == 植入前字节：{p.read_bytes() == o}")

    if bad:
        for b in bad:
            print("判读：" + b + "（RC=2）")
        return 2
    print("判读：两条植入各红在正确的测试上、正对照全绿、文件已逐字节还原（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

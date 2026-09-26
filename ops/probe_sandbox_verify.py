"""沙箱隔离的验收探针：跑**一条真回复**，然后要求「沙箱里真出现了行」且「生产库一字未动」。

判据（跑前写死）：
  V1 沙箱 `projects` 行数 ≥1 ⇒ 写入路径真的执行过（这是正对照：没有它，"生产库没变"
     可能只是因为这条链路根本没写任何东西，那种绿是假的）。
  V2 生产库五张表行数与跑前**逐项相等** ⇒ 隔离成立。任何一项涨了就是漏了一个落点。
  V3 沙箱目录里确实换了四个落点（打印 before/after 对照，不靠嘴说）。
  V4 调产品自己的 `knowledge.upsert_note`（`report.py:380` 用的就是它）⇒ 沙箱里必须真出现 `.md`，
     且生产 `/app/data/knowledge` 的文件清单一字未动（轮 121 那次检索 0 篇 ⇒ 这条当时没被检验）。
  收尾行以「判读：」开头；V1/V2/V3 任一不满足 ⇒ RC=2（这是仪器/隔离问题，不是"没问题"）。

跑法：PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \
        输出/scripts/probe_sandbox_verify.py 输出/scripts/sandbox_data.py
"""
from __future__ import annotations

import pathlib
import shutil
import sqlite3
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for _cand in ["/app", "/tmp", str(_HERE), str(pathlib.Path.cwd())]:
    if (pathlib.Path(_cand) / "companion").is_dir():
        sys.path.insert(0, _cand)
        sys.path.insert(0, str(_HERE))
        break
else:
    print("判读：找不到含 companion/ 的根 ⇒ 仪器没连上被测物，不出数（RC=2）")
    sys.exit(2)

from sandbox_data import PROD_DB, counts, isolate    # noqa: E402

SANDBOX = pathlib.Path("/tmp/probe_sandbox_verify")
CASE = "我第一次做科研，想做多模态钓鱼网站检测，深度学习"


def main() -> int:
    try:
        before = counts(PROD_DB)
    except (OSError, sqlite3.Error) as e:
        print(f"判读：跑前读不到生产库（{type(e).__name__}: {e}）⇒ RC=2，读不到不等于没变")
        return 2
    print(f"跑前生产库 {PROD_DB}：{before}", flush=True)
    shutil.rmtree(SANDBOX, ignore_errors=True)

    import llm
    if getattr(llm, "LLM_MOCK", False):
        print("判读：LLM_MOCK=1 下这条链路不会真写库，隔离验不出东西 ⇒ RC=2")
        return 2

    paths = isolate(SANDBOX)
    print("V3 落点对照：")
    for k in paths["after"]:
        print(f"  {k:<11} {paths['before'][k]}  →  {paths['after'][k]}")

    from companion.conversation import dialogue_manager as dm
    turn = dm.handle_message(CASE, None)
    pid = turn.get("project_id")
    text = turn.get("reply") or turn.get("text") or ""
    print(f"这条回复：项目 {pid}｜长度 {len(text)} 字", flush=True)

    try:
        after = counts(PROD_DB)
        sb = counts(SANDBOX / "yanban.db")
    except (OSError, sqlite3.Error) as e:
        print(f"判读：跑后读库失败（{type(e).__name__}: {e}）⇒ RC=2")
        return 2
    print(f"跑后生产库：{after}")
    print(f"跑后沙箱库：{sb}")

    # V4：知识库落点必须被**真写过**——轮 121 那次跑检索 0 篇 ⇒ 一条 md 都没落，
    # "路径改了"于是没升级成"写了也不会落到生产"。这里直接调产品自己那个
    # `knowledge.upsert_note`（`report.py:380` 用的就是它），零模型调用地把这条落点验掉。
    import companion.knowledge as kn
    prod_kb = pathlib.Path("/app/data/knowledge")

    def kb_md() -> list[str]:
        return sorted(p.relative_to(prod_kb).as_posix() for p in prod_kb.rglob("*.md")) if prod_kb.is_dir() else []

    kb_before = kb_md()
    note = kn.upsert_note(pid, "沙箱隔离验收（探针写入）",
                          "V4：这条笔记只为证明 KB 落点真被写过、且没落在生产目录。", tags=["probe"])
    md = sorted(p.relative_to(SANDBOX).as_posix() for p in (SANDBOX / "knowledge").rglob("*.md"))
    kb_after = kb_md()
    print(f"V4 沙箱知识库：写了「{note}」md {len(md)} 个 {md[:2]}｜生产 KB md {len(kb_before)} → {len(kb_after)} 个")

    if sb["projects"] < 1:
        print("判读：V1 红——沙箱里一条项目都没有 ⇒ 写入路径根本没执行，"
              "所以「生产库没变」是空跑出来的假绿，不算验过隔离（RC=2）")
        return 2
    diff = {k: (before[k], after[k]) for k in before if before[k] != after[k]}
    if diff:
        print(f"判读：V2 红——生产库被写了 {diff} ⇒ 还有落点没指向沙箱，别把这套用于长跑（RC=2）")
        return 2
    if not md or kb_before != kb_after:
        print(f"判读：V4 红——沙箱 md {len(md)} 个、生产 KB md {len(kb_before)} → {len(kb_after)}："
              "知识库这条落点要么没真写、要么写进了生产目录（RC=2）")
        return 2
    print(f"判读：隔离成立（V1 沙箱 {sb['projects']} 个项目、V2 生产库五表零变化、"
          f"V3 四落点已改、V4 产品 upsert_note 真写了 {len(md)} 个 md 而生产 KB 一字未动）"
          f"⇒ 后续探针都带 sandbox_data.isolate()，线上库不再涨垃圾项目（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

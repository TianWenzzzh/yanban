"""轮 121 补记：把 g103（V4）的闭合写进日志，并收窄时钟上那条已经过时的限制。

为什么另起一段补记而不改原文：轮 121 那段里的「限制 1」在当时是**真话**——那一跑检索 0 篇，
KB 落点确实没被写过。抹掉它会连带删掉"我们曾经没验到"这条有用信息；补记才符合留痕的用法。
时钟不一样：它是"现状"文件，留着过时限制会误导下一轮 ⇒ 就地改，且锚点必须唯一。
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from land_r119_readout import crlf_append, crlf_patch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
LOG = YB / "docs" / "ITERATION_LOG.md"
STATE = YB / "docs" / "RUNTIME_STATE.md"
G103 = YB / "docs" / "evidence" / "g103_sandbox_verify_v4.txt"

OLD_CLOCK_CLAIM = ("🔴 两处限制没做满：这一跑检索 0 篇 ⇒ 知识库/矩阵/PDF 三条落点只验到「改了」"
                   "没验到「写了也不落到生产」；且沙箱是空库 ⇒ 与 g100 不同面，#25 重跑必须写明开没开沙箱、"
                   "不得与 g100 直接对照。")


def main() -> int:
    t = G103.read_text(encoding="utf-8")
    md_line = [ln for ln in t.splitlines() if ln.startswith("V4 沙箱知识库")]
    v4 = [ln for ln in t.splitlines() if ln.startswith("判读：隔离成立") and "V4" in ln]
    if not md_line or not v4:
        print("g103 里没有 V4 的读数 ⇒ 补记不写（说明那次跑其实没验到 KB）")
        return 2
    before_after = [ln for ln in t.splitlines() if ln.startswith(("跑前生产库", "跑后生产库"))]
    if len({ln.split("：", 1)[1] for ln in before_after}) != 1:
        print("跑前/跑后生产库计数不同 ⇒ V2 其实没过，别写闭合")
        return 2
    print(f"复算通过：V2 两次计数相同；{v4[0][:60]}…")
    # 先验时钟锚点再一次到位，**再动日志**：否则日志补记成功、时钟改写失败，就得手工判断哪半截已落盘
    if STATE.read_text(encoding="utf-8").count(OLD_CLOCK_CLAIM) != 1:
        print(f"时钟锚点不是恰好 1 处（实得 {STATE.read_text(encoding='utf-8').count(OLD_CLOCK_CLAIM)}）"
              f"⇒ 整段不写，先看是不是那两句已经改过了")
        return 2

    crlf_append(LOG, ["", "### 轮 121 补记（同日 06:2x）：限制 1 已闭合（g103，加了一条 V4）", "",
                      "轮 121 那条「KB 落点只验到路径改了、没验到写了也不落到生产」现在验完了："
                      "`probe_sandbox_verify.py` 加了 V4——**调产品自己的 `knowledge.upsert_note`**"
                      "（`report.py:380` 落笔用的就是它，不是另写一个文件），要求"
                      "「沙箱里真出现 `.md`」且「生产 `/app/data/knowledge` 文件清单一字节未动」。", "",
                      "```", *md_line, *before_after, v4[0], "```", "",
                      "- **V4 过了**：沙箱 md 1 个（`knowledge/74a1c4f9a2d3/沙箱隔离验收（探针写入）.md`），"
                      "生产 KB **53 → 53**；生产库五表又一次逐项相等（754/2349/754/3414/3715）。"
                      "这同时是**第二次独立复验 V2**（不同进程、不同项目 id 也一样不动生产库）。",
                      "- 剩下没真写的只有**矩阵与 PDF** 两条落点；顺带看清它们在生产里的默认值是 "
                      "`/app/companion/data/matrix`、`/app/companion/data/papers/pdf`"
                      "（不是真数据目录 `/app/data/`）⇒ 这两条**本来就不是线上污染源**，"
                      "沙箱化只是让它们别在容器里乱长文件。",
                      "- 轮 121 原文**不删**：那一句在当时是真话，删了会把「我们曾经没验到」这条信息一起抹掉。",
                      "- 仍然在的限制只剩一条：沙箱是**空库** ⇒ 与 g100 不同数据面，#25 重跑必须在判读里写明"
                      "开没开沙箱，不得与 g100 直接对照。"])

    crlf_patch(STATE, [(OLD_CLOCK_CLAIM,
                        "🔴 限制已由 g103 收窄到一条：**加 V4 直接调产品 `knowledge.upsert_note`** ⇒ "
                        "沙箱真落 1 个 md、生产 KB **53→53**、生产库五表二次逐项相等；"
                        "矩阵/PDF 两条虽没真写，但它们生产默认值指向 `/app/companion/data/…`（不是真数据目录）"
                        "⇒ 本来就不是污染源。**仍在的一条**：沙箱是空库 ⇒ 与 g100 不同数据面，"
                        "#25 重跑必须写明开没开沙箱、不得与 g100 直接对照。")])
    print("补记完成：轮 121 段追加 V4 闭合 + 时钟限制收窄")
    return 0


if __name__ == "__main__":
    sys.exit(main())

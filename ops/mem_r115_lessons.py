"""轮 115 的两条教训并入既有记忆（不新开文件、不重写既有条目）。"""
import pathlib
import sys

MEM = pathlib.Path(r"C:/Users/天问/.qoder-cn/memory")

A = MEM / "feedback-measure-before-gate.md"
A_SEC = """

## 判据与护栏都要问"这台池子让不让闸门出手"（2026-09-23 轮 115 实测）

- 🔴 **率判据必须两侧都预登记最小分母**。我写了"33% → ≤10%"，线是跑前写死的、也真达标了（7%，2/30），
  但**基线那一侧只有 6 条**——2/6 vs 2/30 的 Fisher 双侧 p=0.121，这个降幅**根本判不出显著**。
  拿 n=6 定一条 ≤10% 的率判据，等于写了一条永远证伪不了的判据。
  正解：预登记时同时写"基线分母 ≥ N 才允许立这条判据"，不足就先补基线，**不要先写判据**。
- 🔴 **反弹护栏必须在"闸门真会开火"的池子上量**。同一条 `no_citation` 闸门：
  一把尺（走 HTTP 打产品、50 条回复）看得到 33%→7%，另一把尺（探针内 `repair()` 级、48 条）
  它 **0 次开火**——因为那台探针的情景多数当轮没有论文卡（provider 熔断后只剩一个源在供给）。
  于是 `too_long`/长度/调用次数全过 = **"闸门没代价"这个结论是在它没出手的地方量的**。
  规矩：新闸门上线时，"它开火了几次"必须和被量到的护栏读数同印在同一台仪器上；
  印 0 次就当场写明"代价未测"，**不许把 0 开火读成"不会误伤"**。
- 🔴 **起数小时级长跑之前，先读仪器自己打印的规模行**。我把 `probe_gate_yield_v2.py` 的参数当"总条数"
  传了 48，实际是 `48 轮 × 4 情景 × 2 轮对话 = 384 条`（≈6 小时），而**它首行就自报了上限**。
  第 61 条时发现（本地管道块缓冲，前两分钟看不到那行）→ `docker top` 取宿主 PID 杀掉重跑。
- **被杀的长跑不等于零读数**：逐样本行还原器（`parse_gate_yield_lines.py`）能从
  `[k] 长度…｜闸门前…｜闸门后…` 复原触发率/长度/残留违规，**唯独"平均模型调用次数"复原不了**
  （只在收尾合计里）→ 还原器必须自己声明"这份判不了 R4"，别让它冒充完整跑批。
  它自己也要有负测：拿别的探针的输出喂它，必须 RC=2 说"一条都没还原出来"。

**Why:** 这一轮的三处都是"读数漂亮但证据不足"的形状——分母不对称、池子让闸门空转、参数按印象传。
**How to apply:** 立率判据时先问"基线那条臂有几条"；量护栏时先问"这台池子里闸门会不会开火"；
起长跑时先读第一行自报规模。参见 [[feedback-verify-current-state]]、[[local-env-quirks]]。
"""

B = MEM / "local-env-quirks.md"
B_LINE = """
- 🔴 **给 CRLF 文档追加内容，次序只能是"先 `\\r\\n`→`\\n` 归一、改完再统一 `\\n`→`\\r\\n`"**：
  反过来（在还是 CRLF 的串上直接 `replace("\\n","\\r\\n")`）会把每个原行尾变成 `\\r\\r\\n`，
  实测一次改坏 3468 行。判据：写完必须 `count(b"\\r") == count(b"\\n")`；
  证明"只是追加、没动旧内容"用**旧内容是新内容的严格前缀**（`new.startswith(old)`）而不是肉眼看 diff。
  ⚠️ 断言要放在**写盘之前**——我那版把 CR 断言写在 write_bytes 之后，文件已经坏了才报错。
"""


def patch(path: pathlib.Path, marker: str, add: str, at_end: bool) -> None:
    t = path.read_text(encoding="utf-8")
    assert marker not in t, f"{path.name} 里已经有这段了，别写两遍"
    if at_end:
        new = t.rstrip("\n") + "\n" + add
    else:
        anchor = "\n**Why:** 这两条都是"
        assert t.count(anchor) == 1, f"{path.name} 锚点命中 {t.count(anchor)} 次"
        new = t.replace(anchor, add + anchor, 1)
    assert new.count(marker) == 1
    path.write_text(new, encoding="utf-8", newline="\n")
    back = path.read_text(encoding="utf-8")
    assert marker in back
    print(f"{path.name}: 行数 {len(t.splitlines())} → {len(back.splitlines())}")


def main() -> int:
    patch(A, "判据与护栏都要问", A_SEC, at_end=True)
    patch(B, "给 CRLF 文档追加内容", B_LINE, at_end=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())

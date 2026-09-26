"""追加轮 115 的**跑前预登记**到 docs/ITERATION_LOG.md（这份文档的 blob 是 CRLF，按二进制写回去）。"""
import pathlib
import sys

LOG = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/ITERATION_LOG.md")

TEXT = """

## 轮 115（2026-09-23 08:2x）：**引用密度闸门**上线前的预登记（判据先写死，之后不许回头看数再改）

### 这一轮动的是什么

`mentor.violations()` 新增一条 `no_citation`：手里给了论文卡、整条回复却一处来源都没挂 → 重采样一次，
纠正语点名"至少两处把判断落到具体论文上，宁可少说一句判断"。口径 `\\[\\d{1,2}\\]|【\\d{1,2}】|《`
与 `llm`/`evidence` 认的同一套（换口径会让闸门和产品各认一遍，白烧一次调用）。

**为什么这条值得开**：`SYSTEM` 第 4 条本来就要求写 `[n]` 角标，而 g92 夹具重放里**有论文卡的 6 条回复
有 2 条一个痕迹都没有（33%）**；抽出来看的那 2 条都是真缺陷——学生问"找个还没人做的点"，
手里 8 张卡，回复让 ta 自己去 Web of Science 读 5 篇。措辞要求已经写了、模型三成不听，
所以缺的是 enforcement，不是再多写一句提示词。

### 预登记判据（g96 跑之前写死；任一超标即**回退这条闸门**，不留给看完数再商量）

主指标（这条闸门存在的理由）：
- **M1 有卡回复的零引用率 33% → ≤10%**。口径与基线同一个脚本（`probe_cite_density_baseline.py`），
  分母 = 当轮论文卡非空的回复数。**分母 < 6 时只报读数、不判达标**（33% 那格在 n=6 上是 2 条，
  少 1 条就掉到 17%，这个粒度上下不得结论）。

反弹护栏（"格式约束本身有代价"这条经验要求的，全部对着 g90b 的基线）：
- **R1 `too_long` 触发率 ≤ 2%**（g90b 实测 2%，轮 113 收紧后为 0）。
- **R2 回复长度中位数增幅 ≤ 15%**。挂角标会自然加长，但它是**替换**判断而不是**追加**判断才算合规。
- **R3 `no_substance` 与 `fake_title` 的触发率都不得升高**。`fake_title` 是这条闸门最坏的失败模式：
  模型被逼着硬引，就地去编一个标题。它一涨就是**证伪信号**，不需要看主指标。
- **R4 平均模型调用次数 ≤ 2.40**（g90b 为 2.10；这条闸门每轮至多多烧 1 次重采样，2.40 已经留了余量）。

判读规则（预先写死，免得临场解释）：
- M1 达标且 R1—R4 全过 → 闸门留下。
- M1 达标但任一 R 超标 → 闸门**当场回退**，把超标那一条的读数写进日志。理由：反弹成本落在
  用户能看见的两处（长度、编造标题），比"引用多了"更贵。
- M1 未达标（分母够） → 闸门回退，并记"提示词+重采样这条路径对该缺陷无效"，转去查取数面。
- 分母不够 → 记"未测出"，**不许写成达标**，也不许据此回退（下一轮换池子补测）。

### 顺带查实的一处仪器完整性问题（不影响本轮任何计数）

`tests2/test_dialogue_llm.py` 里有 **24 个测试函数各存在两份定义**（HEAD~6 就如此，不是本轮引入）。
逐字节比对后：**23 对完全相同**（纯死重量），只有 `test_provider_cooldown_tiers_and_result_cache`
两份不同——**后定义的那份是超集**（多出"限流按连击翻倍"那条断言），
而 Python 保留后定义，所以被遮蔽的是旧的那半份，**没有任何断言在静默失效**。
再验一层：`pytest --collect-only -q` 在该文件收到 108 项、重名只出现 1 次 → 重复**不虚增** G1 的 253。
所以本轮不删（删 490 行测试不属于这一轮的目标，且改了也不动计数）。
复现这条核对（下次怀疑计数时用）：
`python -c "读文件→按 def test_ 切块→Counter 找重名→逐块比字节"` + `pytest --collect-only -q | grep -c <名字>`。

### 本轮验证

- G1（仓内 `.venv`，`PYTHONUTF8=1`）：**258 passed / RC=0**，比轮 114 的 253 多出 5 条——
  就是这条闸门的新用例：空卡不开火（负测）、三种引用形态都算挂上、与 `no_substance` 不互相吞、
  以及**两条方向相反的 repair 接线**（该重采样的真重采样、不该重采样的**一次调用都不烧**）。
"""


def main() -> int:
    raw = LOG.read_bytes()
    crlf = b"\r\n" in raw
    body = TEXT.replace("\n", "\r\n").encode("utf-8") if crlf else TEXT.encode("utf-8")
    assert not raw.endswith(body[:40]), "已经追加过了，别写两遍"
    LOG.write_bytes(raw + body)
    back = LOG.read_bytes()
    assert back.endswith(body), "回读不等于写入"
    print("CRLF=%s｜追加 %d 字节｜文件现有 CR=%d LF=%d" % (
        crlf, len(body), back.count(b"\r"), back.count(b"\n")))
    ctrl = [i for i, ch in enumerate(back.decode("utf-8")) if ord(ch) < 9]
    print("控制字符（<9）位置数：", len(ctrl))
    return 0


if __name__ == "__main__":
    sys.exit(main())

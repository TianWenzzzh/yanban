"""轮 106 落笔：把 P0 的复现读数与本轮改动写进 docs/ITERATION_LOG.md（追加，不改历史小节）。

单独写脚本而不是用 heredoc：中文 + 反引号 + 竖线表格塞进 shell 引号里必出错，
本冲刺已因此写坏过文件。行尾按文件既有口径（正文尾行是 LF）对齐。
"""
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
LOG = REPO / "docs" / "ITERATION_LOG.md"

SECTION = """

## 轮 106 — P0 查清：情景 3 不是「吞了 8 篇」，是闸门根本没让它查；检索诊断现在无条件落库

**根因（本地确定性复现，不依赖线上）**：`probe_gate_skip_local.py` 拿 g69b 那两句原话跑产品路径，
把每一轮的闸门读数打出来——

| 轮 | conf | ready | 反问非空 | still_clarifying | 引擎被调 | 入库 |
|---|---|---|---|---|---|---|
| 1 | 0.231 | False | 是 | 是 | **0 次** | 0 |
| 2 | 0.231 | False | 是 | 是 | **0 次** | 0 |

conf 0.231 = 权重总和 13.0 里只拿到 `topic` 的 3.0，**第二句一个字都没涨**：
「有两年历史数据」「15 分钟采样」「想赶在明年春天投一篇」「找一个还没人做的点」
四条事实规则通道全没接住，`research_stage` 停在 unknown。于是 `run_search` 第一行早退，
**引擎从未被调用**。g69b 那句「同进程直调引擎 8 篇全带摘要」与它并不矛盾——那 8 篇是探针自己调出来的，
产品一次都没查。吞在闸门，不在去重、不在熔断、不在相关性过滤。

**比想象更深一层**：`intent/extractor.py` 的 docstring 写着「双通道」，实际除 `topic` 有
`llm_topic` 兜底外**根本不存在第二条通道**，所以线上（非 MOCK）结构化意图同样只吃规则。
这不是 MOCK 才有的假象，也不必去改置信度阈值就能解释。

**本轮三处改动**：
1. `dialogue_manager` 新增 `_diagnose()`，`run_search` 两条路径都**无条件**写并**落库**：
   早退轮 `search_skipped / search_confidence / search_missing`，检索轮
   `search_engine_returned / search_stored / search_error / search_exc_type`。
   原先引擎写的 `query_variants`、`provider_outage` 只停在内存里，这条路径上没有任何一处
   调 `save_intent`，所以探针 `load_intent` 回来永远是 `{}`——g69b 拿不到读数就是这个原因。
2. `paper_memory.save_many` 返回**真正插入的条数**。原先 `return len(papers)`，
   去重吃掉多少看不见，「入库 0」和「入库 8」在调用方眼里是同一个数。
3. `extractor` 规则补覆盖面：`还没人做的 / 没人做过 / 研究空白 / 创新点` → `stage=topic_selection` 与
   `user_goal`；`N 年（历史）数据`、`N 分钟采样` → `dataset`；`明年春天 / 春季 / 上半年` 并入原有
   `experiment_time` 一档。**只补学生原话说过的映射，不新增推断、不下调任何阈值、不改「反问轮不检索」这条轮 40 的结论**。

**修后实测（同一探针、同两句原话、同机同网络）**：

| 轮 | conf | ready | still_clarifying | 引擎返回 | 真入库 | state |
|---|---|---|---|---|---|---|
| 1 | 0.577 | True | 否 | 8 | 8 | SCREEN |
| 2 | 0.577 | True | 否 | 8 | **0** | SCREEN |

第 2 轮的 `returned=8 / stored=0` 正是过去最缺的那一格：去重把 8 篇全认成已有，现在看得见。
落库的 extra 也回来了：`query_fallback=True, off_topic_dropped=4, query_variants=1,
provider_outage='arxiv,semantic_scholar', search_engine_returned=8, search_stored=8`。
⚠ 顺手记一条新线索，不据此下结论：本机真实网络下 `query_fallback=True`（英译那步回退），
与 g69b 云端「英译成功」不一致，属取数侧待查。

**负向自检（五条变异逐条改回旧写法，问的是「修复没生效时测试会不会照样绿」）**：
删掉检索后落库调用 → 3 failed；删掉反问轮落库调用 → 1 failed；`save_many` 退回 `len(papers)` → 2 failed；
去掉 `user_goal` 新规则 → 4 failed；只写内存不落库 → 4 failed。**五条全红，还原后 7 passed**（`g70b`）。

**没做完的（照实记）**：
- 轮 105 那张表的**归因还没拆**：`g68` 的 54% 是「摘要阶梯 + 引用闸门」合并效果，
  要靠线上一跑 `sections_cited` 才分得开；`has-abstract` 第一档偏 Elsevier/Springer 的年份分布也还没量。
  本轮改动**尚未部署**，线上复现与拆归因排在部署之后（`probe_zero_papers` + `probe_critique_depth`）。
- 闸门策略本身没动：conf 0.52/0.57 的阈值、以及「反问轮不检索」都保持原样。
  如果线上复现显示仍有情景出不来，再单独评估阈值，不和本轮的覆盖面修补混在一起。

**已知污染（按用户 2026-09-23 决定：本轮不清理，只记）**：探针在生产实例累计建了 380+ 垃圾项目
（原始 146），任何以「项目数」为分母的读数都带着这一层。

验证：G1 **238 passed / 5 deselected / 0 failed**，RC=0（基线 231 + 本轮新增 7 条，无回归）。
新增测试 `tests2/test_search_diagnostics.py` 一律走 `prepare_context` / `run_search` / `prepare_turn`
产品入口，且 `test_clarifying_turn_leaves_a_trace` 先断言样本**真的**被判成反问轮才继续——
防的就是轮 104 那种「绿的是函数，不是链路」。
证据：`g70_gate_skip_before.txt`、`g70_gate_skip_after.txt`、`g70b_negative_selfcheck.txt`。
"""

raw = LOG.read_bytes()
crlf = raw.count(b"\r\n")
bare_lf = raw.count(b"\n") - crlf
print(f"日志现状：CRLF={crlf} 裸LF={bare_lf} 尾字节={raw[-24:]!r}")
text = SECTION.replace("\r\n", "\n").replace("\n", "\r\n") if bare_lf == 0 else SECTION
LOG.write_bytes(raw + text.encode("utf-8"))
after = LOG.read_bytes()
print(f"追加后：字节 {len(raw)} → {len(after)}；尾字节={after[-40:]!r}")

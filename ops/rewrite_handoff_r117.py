"""改写 team-repo/docs/HANDOFF.md 的轮 117 段（那一段是本轮中途写的，现在有三处已过期）。

只替换"轮 117 标题 → 下一个 ## 之前"这一段，其它历史段一字不动。
文件是 CRLF：读用 read_bytes().decode()，写用 write_bytes + 显式 \r\n（`write_text` 会把整份翻行）。
"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\team-repo\docs\HANDOFF.md")

SECTION = """## 2026-09-24（01:5x 写，03:2x 改）· AI-S · 轮 117：**仪器自己会假绿的三种形状**，每种配了一条命令

**产品代码仍零改动**（`companion/**` 一字未改，线上 build 仍 `329ff71`；`check_cloud_drift.py` 于 03:2x 复验 **RC=0**：逐文件一致）。
G1 复跑 **260 passed / 5 deselected / RC=0（61.46s）**。这轮全部是量具。

**仪器这一代（`tools/snapshots/measure-20260923h`，同轮重冻过一次）**：
① 逐样本行加「（前置 N）」与「｜接地 g/c」两列；② 代价汇总拆两档：**实质回复（前置 ≥200 字）**／
**过场句（<200 字）**；③ `--cases <池子.json>` 吃轮 116 从线上库 harvest 的靶子池（31 行 → 去重 19 个提问），
找不到文件就 **RC=2**，绝不静默退回内置情景。

### 三种"只会长绿"的形状（都当场抓到，不是推演）
1. **汇总打印平时一次都不执行**（`main()` 在 `LLM_MOCK=1` 下直接退出）⇒ 补 `--selfcheck`（现 **11 项**）。
   但第一版自检自己假绿：把两档切分线 200 改成 0，样例照样全绿（样例全在 ≥200 那一侧）。
   ⇒ "改坏必须红"成命令：`mutate_tier_selfcheck.py`，现 **M1—M9 全被抓到**、逐条断言红在该抓的那一项。
2. **键名读错会静默变 0**：g98 首跑印出「接地 3/0」（结构不可能）—— 我把分母键写成 `cited`，
   产品返回的是 `cited_sentences`，而 `.get("cited", 0)` 把 `KeyError` 降级成了 0。当场停跑、修仪器、
   补 J（直接调产品断言两个键存在）/K（不变量必须喊）两道守卫，M8/M9 拿这次事故本身当夹具。
   随后审了**全部** `grounding_report` 消费者：其余都按下标读键 ⇒ **g92 的 77%、g68 的 7/13、g93 的中位 0.80 仍成立**，
   不必重跑。规矩：**从产品字典读"分母/计数"不许带默认值**。
3. **"没比对"被印成"比对通过"**：还原器对旧行格式（没有前置列）报"无从还原"并**返回 0**，
   只看返回值就会对着 g97 印「Q5 对账 ✅」。⇒ `one()` 现在把"比对了几个档"交出来，`main()` 算三态
   `ok / mismatch / not-comparable`，只有 `ok` 往下判；并补两条**走 `main()` 的 CLI 级反例**
   （只测 `judge()` 等于跳过要验的那一步）。

### 判 g98 只有一条命令
`parse_gate_yield_lines.py --judge <证据文件>` —— Q0—Q6（轮 117 跑前写死在 yanban `docs/ITERATION_LOG.md`）
由机器判并印结论：**留下 / 收窄到 ≥200 字 / 回退 / 先修闸门 / 判不了**。判分器自己有 `test_judge_g98_offline.py`
**11/11** 条分支用例。任何一档分母 <8 一律记「未测」，**未测不是通过**。
跑前的离线守卫也成了一条：`pre_run_checks.py`（py_compile 全扫 148 个文件 + 自检 + 变异 + 两个离线测试）。
长跑中途核对：`probe_ps_check.py` 印 进程数／**已跑秒数**／逐样本条数／最后一行／边车 mtime
（"活着"与"活着但停在最后一条"是两件事）。

🆕 顺手修掉镜像脚本一个真缺陷：`data/yanban.db` 是**已跟踪**的（旧 docstring 说 data 不镜像，那句是错的），
所以每轮探针攒的垃圾项目都会被拷进 `code/team-repo` 等着被提交，这条规矩一直靠我记性执行。
现在它进 SKIP 名单、拷完自动 `git restore` 回 HEAD、还原不掉就 RC=2 点名。负测真跑过：故意写脏 ⇒ 脚本自己还原干净。

**g98 现状（03:2x）**：跑到 31/76，**67 秒/条**，预计 04:1x 收尾；边车正常增长、接地列已是 `g/c` 正常形状。
⚠️ 中途看到个别样本"闸门后仍留 `no_quantity`"——**部分样本不判**，收尾由脚本统计。

**接手的人要知道的三件事**：
1. 靶子池里混着追问短句（"不太会调参"5 字），当首轮提问喂会走 CLARIFY —— 那正是"过场句档"该抓的东西，**不是脏数据**，别清洗。
2. 判完 g98 之后：**这台判分器要另起一个快照目录冻结并 pin**（已 pin 的 h 不动，改已 pin 快照＝伪造"当时跑的就是这份"）。
3. `输出/scripts/` 整个目录不在任何 git 仓里（迁移包根不是工作树）；仪器跨机存活的唯一办法是快照进仓 + `tests2/test_measure_snapshot.py` 钉 sha256。

**下一步**：g98 出数 → 判"留下／收窄／回退"；P2 净贡献 A/B（任务 #14）仍等部署窗口，**探针在跑期间绝不部署**。

"""


def main() -> int:
    t = PATH.read_bytes().decode("utf-8")
    start = t.index("## 2026-09-24（01:5x）")
    end = t.index("## 2026-09-24（00:4x）")
    assert start < end, "两段标题顺序不对，别乱切"
    new = t[:start] + SECTION.replace("\n", "\r\n") + t[end:]
    assert new.count("\r") == new.count("\n") and "\r\r\n" not in new, "换行被写坏了"
    assert new.endswith(t[-200:]), "尾部被吃掉，停"
    PATH.write_bytes(new.encode("utf-8"))
    print(f"HANDOFF 轮 117 段已重写：旧段 {end - start} 字 → 新段 {len(SECTION)} 字｜"
          f"全文 CR {new.count(chr(13))} == LF {new.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

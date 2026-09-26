"""轮 119：把 A/B 的预登记判据写进日志（跑前落盘，跑完不许改口径）。"""
import pathlib
import sys

LOG = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
HEAD = "## 轮 119 · P2 净贡献换路：容器内进程级 A/B（掐掉规划层的两条产出路径）——判据跑前写死"

SECTION = """

## 轮 119 · P2 净贡献换路：容器内进程级 A/B（掐掉规划层的两条产出路径）——判据跑前写死

**为什么换路**：P2 原来那两把尺都要 LLM 评委（判断题 g85 0/3、配对裁决 g86 2/3），而评委没过锚点对体检
（轮 109 起就判"没有可用量具"）。这一轮不改评委，改成**只用量具**：规划层的贡献 = 有规划 vs 没规划，
在同一台 build、同一批料、同一个进程里对比。

**仪器**：`输出/scripts/probe_plan_ab.py`（线上跑，每条回复即时 flush + 容器边车
`/tmp/probe_out_probe_plan_ab.txt`；单条抛错只丢那一条）。

🔴 **打桩必须打在两条路上**：同步 `ask()` 走 `mentor.make_plan`（`mentor.py:889`），
线上流式路径走 `mentor.plan_prefix`（`mentor.py:985`）。**只掐 `make_plan` 会漏掉流式那条**，
两臂其实都带规划 ⇒ 量出来的是幻影差（这正是轮 113 那条"复刻产品逻辑的探针在产品换形后会印幻影读数"的形状）。
所以 B 臂两个都换成返回 None，并由 S1 逐条核对"`repair(plan=…)` 收到的 plan 为假"。

### 预登记判据（跑前写死；每条都绑定这台仪器真会打印的字段）

- **S1 打桩有效性**：B 臂中 `计划=有` 的条数必须为 0。不为 0 ⇒ 印「打桩没咬到，读数无效」，**RC=2**。
- **S2 对照有效性**：A 臂规划产出率 ≥ 50%（g96/g97 实测约一半）。不足 ⇒ 「这批料本身不产生规划」，**RC=2**（换料）。
- **S3 分母**：按 case 编号配对的成对数 ≥ **10** 才允许谈显著；不足 ⇒ 只印逐对原行，判「未测」，**RC=3**。
- **P1 主判据（唯一决策量）**：两臂**闸门前违规条数**（`mentor.violations` 的 10 道键里有几条为真）做配对符号检验：
  - A 更少的对数 > B 更少的对数 **且** 双侧精确 p < 0.05 ⇒ 判「规划层买到了合规」⇒ 保留，代价一起写；
  - B 更少且 p < 0.05 ⇒ 判「在**这一维**上更差」⇒ 撤它的候选成立，但只否证这一维，不许外推到延迟/长度；
  - 判不出 ⇒ **未决**，**不得**读成"没差别"也不许读成"有用"（RC=3）。
  - 平局剔除；**若无不等对 ⇒ 显式印「不出 p 值」**（分母为 0 的 p=1.0000 会被读成"极其显著"，同族错犯过两次）。
- **P2 代价（只记录、不参与判定）**：每臂模型调用合计（`spy_chat` 计数）、长度中位、带卡子集接地 `grounded/cited`。

**自检与负测（已跑，全绿/全红在正确位置）**：`--selfcheck` **13/13**；
三条 CLI 负测各判 RC=2（不带 `--cases`／`--cases` 光杆／池子文件不存在）。
其中两项**是被自己的夹具抓住的**：① 期望写成"4 对全好 ⇒ p<0.1"，实际精确 p=0.125（4/0 的双侧精确检验就是 2/16）；
② "成对不足 10"的夹具原本造出了 10 对（3 对好 + 7 对平），走的是"未决"不是"未测"分支。
🔴 欠一条：这台还没有配套的 `mutate_*` 变异守卫（`mutate_tier_selfcheck.py` 那一类）——已登记，别把 13/13 当保险。

**料**：沿用 g98 的线上靶子池 `docs/evidence/g98_cite_pool.json`（去重后 19 个真实提问），取前 12 个 ⇒ 24 条回复上限。
**已知代价**：这 24 条会在容器里各建一个项目，继续堆进那笔"探针垃圾项目"欠账（轮 118 已 ~76 条）。
**两臂逐情景交替**（case i 先 A 后 B）：检索供给随 provider 熔断状态抖，隔二十分钟的两批料不同口径。
"""


def main() -> int:
    text = LOG.read_bytes().decode("utf-8")
    if HEAD in text:
        print("轮 119 预登记已在，不重复追加")
        return 2
    before = text.count("\n")
    LOG.write_bytes((text + SECTION.replace("\n", "\r\n")).encode("utf-8"))
    chk = LOG.read_bytes().decode("utf-8")
    n = SECTION.count("\n")
    ok = (chk.count("\r") == chk.count("\n") and "\r\r\n" not in chk
          and chk.count("\n") == before + n and chk.startswith(text))
    print(f"append {'OK' if ok else 'FAIL'}｜行 {before} → {chk.count(chr(10))}（+{n}）｜"
          f"CR {chk.count(chr(13))} LF {chk.count(chr(10))}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

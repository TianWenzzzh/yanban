"""轮 116：把预登记段追加进 docs/ITERATION_LOG.md（纯 append + 先归一换行再落盘）。

两道自检都对着本仓库踩过的坑：
1) `new.startswith(old)` —— 证明这次只往尾巴上加，没有改写历史轮次的字；
2) 落盘前把 \\n 统一成 \\r\\n 并断言 CR 数 == LF 数 —— 本文件是 CRLF，
   先写后归一会把已有的 \\r\\n 变成 \\r\\r\\n（轮 115 就是这么把 3468 行搞坏的）。
"""
from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """

## 轮 116（2026-09-23 15:2x）：**先把分母补上**——给 `no_citation` 的代价配一台看得见它的仪器

### 这一轮动的不是产品，是量具

轮 115 留下的三条不粉饰结论里，最重的一条是「护栏测了个空」：`no_citation` 在 g96b 那 48 条里
0 次开火，而**那台探针印不出卡数**，所以 0 既可能是"这批回复本来就没论文卡"，也可能是"闸门坏了"。
本轮改仪器到能分辨为止，然后才允许自己谈这条闸门的代价。

- `tools/snapshots/measure-20260923g/`：新一代 `probe_gate_yield_v2.py`
  （逐样本多印 `｜卡 N｜`、情景表加第 5 条「我们实验室在做光伏功率预测…」、汇总自报带卡分母，
  带卡 < 8 时**只许印「读不出代价」**）+ `parse_gate_yield_lines.py`（卡数字段可选，向后兼容旧证据）。
- `tools/snapshots/measure-20260923f/`：**事后补钉**轮 115 那两台真正跑过的仪器。字节是从云端容器
  `/tmp` 取回的（工作副本跑完之后又各自改过，复制工作副本等于钉一份从没跑过的代码 —— 同一个形状
  轮 114 已在 measure-20260923d 记过一次，这次是第二次发生，差别只这回来得及救）。
  取回双向核过：容器 `sha256sum` == 本地落地后自算 == 钉住的值；并 `diff 容器版 工作副本`
  确认差异只有本轮那几处，没夹带别的。
- 新测试 `test_every_snapshot_on_disk_is_pinned`：扫磁盘上每个 `measure-*` 目录，凡未登记进
  `PINNED` 或目录里有没钉哈希的 `.py` 就红。**为什么**：原来两条测试都只遍历 `PINNED`，
  于是「冻结脚本建了目录、人忘了登记哈希」这种半完成状态**不会让任何测试变红**——
  正是「人工维护的那一层不进 sha」那一类事故。
  负测做过两次（造一个未登记的 `measure-99999999z/`、往 g 目录塞一个未钉的 `.py`），
  各自红在该红的那条断言上，随后清理干净复跑 3 passed。

### 产品代码本轮零改动

`mentor.py` 一个字没动。线上 build 仍是 `329ff71`（轮 115 部署的那版，闸门已在内）。

### 预登记判据（现在写死，跑完只许对着它读，不许回头改线）

**量什么**：g97 = `probe_gate_yield_v2.py` 在**带论文卡的回复**上量 `no_citation` 的开火率与代价。

- **N0（先决：分母）**　带卡回复 ≥ 8 条 ⇒ 下面的率才算可读；< 8 条 ⇒ **本轮不产结论**，
  闸门保留（轮 115 的 M1 不受影响），记「代价仍未测」并继续改供给/情景，不硬给数。
- **N1（开火即有效）**　闸门开火的那些样本，重采样后 `no_citation` 仍为真的 **不超过 2/8**；
  若开火样本 ≥ 4 条且**全部没修好** ⇒ 判纠正语无效，回退这条闸门。
  （轮 115 只有 5 条单测能证明它会开火，线上一条没有——这条就是补那一步。）
- **N2（长度代价）**　带卡样本的回复长度中位数，闸门后相对闸门前**下降不超过 15%**。
  线为什么这么定：轮 115 线上 R2 是 +6%，15% 比它松，但足以咬到"为了挂角标把话砍没了"。
- **N3（接地不得变差）**　带卡池上引用句接地率（产品 `grounding_report` 同一口径）
  **≥ 72%**（轮 115 大 n 地板 77%，往下留 5 个百分点）。低于这条 ⇒ 判"闸门把模型推去挂
  撑不住的角标"，这是它最坏的一种失效，**回退**。
- **N4（成本）**　平均模型调用次数 ≤ 2.3（轮 115 R4 = 2.00，g90b = 2.10）。
- **N5（不再犯轮 115 的预登记缺陷）**　本轮每个率**两侧都写明分母**；任何 n < 8 的率只作定性描述，
  不写阈值、不写"达标"。这条是规矩不是读数，但它同样要有负向检查——
  如果汇总里出现"某率"而旁边没有分母，本轮就当作仪器没修好来处理。

**回退条件**：N1—N4 任一在「带卡 ≥ 8」的池上超标 ⇒ 当场 `git revert` 那条 feat 提交（`329ff71`），
不留给"看完数再商量"。**继续条件**：全部在线内，或 N0 判「未测」。

### 起长跑之前的只读体检（先跑，通过了才起 g97）

1. `probe_gate_yield_v2.py` 传 `1`（≈ 1 × 5 情景 × 2 = 10 条，约 2 分钟）：确认逐样本行真的印出
   `｜卡 N｜`、汇总真的印出「带论文卡的回复 X/N」，且容器里 `/tmp/probe_gate_yield_v2.py` 的
   `sha256sum` 等于 `measure-20260923g` 钉住的那条（`f24bc80b…`）—— 不等就说明上传路上被改过，
   那这份快照钉住的将是一份没跑过的代码，先停下来查。
2. **起 g97 = 传 `5`（上限 5 × 5 × 2 = 50 条，约 1 小时）后必须先读它自报的「探针上限」那一行再走开**
   —— 轮 115 我按 `48` 起，跑成 384 条 ≈ 6 小时，那是我自己读漏了首行。
3. 探针在容器里写边车 `/tmp/probe_gate_yield_v2.txt`；每轮跑完照惯例登记它新建的项目 id（不清理）。
"""


def main() -> int:
    old_bytes = PATH.read_bytes()
    old = old_bytes.decode("utf-8")
    assert "\r\r\n" not in old, "文件里已有 \\r\\r\\n，先修好再追加（轮 115 的 repair_log_eol 可用）"
    cr, lf = old.count("\r"), old.count("\n")
    assert cr == lf, f"本文件应是纯 CRLF，现在 CR={cr} LF={lf}，先查换行为何不齐"

    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\r\n", "\n").replace("\n", "\r\n")
    new = body.encode("utf-8")
    assert body.startswith(old.rstrip("\r\n")), \
        "追加后的前缀与「去掉尾巴的原文」不一致：这不是纯 append，停"
    assert len(body) > len(old.rstrip("\r\n")), "没加上任何东西"
    text = new.decode("utf-8")
    assert text.count("\r") == text.count("\n"), \
        f"换行归一失败：CR={text.count(chr(13))} LF={text.count(chr(10))}"
    assert "\r\r\n" not in text, "出现 \\r\\r\\n"
    PATH.write_bytes(new)
    print(f"纯 append 完成：{len(old_bytes)} → {len(new)} 字节（+{len(new) - len(old_bytes)}），"
          f"行数 {old.count(chr(10))} → {text.count(chr(10))}，CR==LF 已断言")
    print(f"新段落标题：{[l for l in SECTION.splitlines() if l.startswith('## ')][0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

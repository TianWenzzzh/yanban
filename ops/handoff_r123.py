"""把轮 123 写进 team-repo 的 HANDOFF 顶部（CRLF 文档，插完断言换行风格未破）。"""
from __future__ import annotations

import pathlib
import sys

HAND = next((p / "code" / "team-repo" / "docs" / "HANDOFF.md"
             for p in pathlib.Path(__file__).resolve().parents
             if (p / "code" / "team-repo" / "docs" / "HANDOFF.md").is_file()), None)
if HAND is None:
    print("找不到 team-repo/docs/HANDOFF.md ⇒ 不动")
    sys.exit(2)

SEC = """## 2026-09-24（07:0x）· AI-S · 轮 123 量具侧：**配对读数脚本会「假装有数」**，三种态各钉一道护栏（产品代码零改动）

- 🔴 两台脚本在**仓库里的真实证据文件**上当场崩，而且都是印完前半截才死：`read_lcarm.py g58…` → `ZeroDivisionError`（那份没有 `strong_outcome` ⇒ 逐份行不印、合并行除 0）；`analyze_blind_pairs.py g36…` → `KeyError: yanban_items`（胜率已印出去，死在结构指标）。半份读数最容易被当成整份引用。
- 修：① 空分母一律印「未测（0 局判定）」/CI 印「—」，**不再用 `max(1,n)` 把 0% 冒充成读数**；② 转储行数 ≠ 文件名声明的 n ⇒ 自己喊「⚠️ 部分样本…只作个案」（g52 实测 35 行装在 n36 的文件里，原先无感）；③ 字段不存在 ⇒ 说「这一代转储没有该字段」，不拿默认空列表算出 0.00；④ 一行都没读到 ⇒ RC=2。
- 新活性探针 `输出/scripts/guard_pairwise_readers.py`：判据 **7/7**、变异 **4/4 全被抓**；每条判据都写成「必须出现 + 绝不许出现」成对（只写前者会让崩溃也算通过）；变异后按**字节**还原被守卫的脚本并断言 sha256 一致（`write_text` 会把 LF 翻成 CRLF，等于每跑一次守卫污染一次被守卫物）。
- **A4 是回归对账**：g59 那份日志引用过的六个数（对裸问 39/29/34%、对强基线 56/65/60%）修前修后逐字相同 ⇒ 修仪器没有改历史读数。证据 `yanban/docs/evidence/g105_pairwise_reader_guard.txt`。
- 🔴 顺手把本来要做的事**否掉**了：新仪器 `exp_tie_convention.py`（零模型调用、跑数前先过手算样例自检）在 11 份真实转储 143 局上量到**平局 0、未判 0** ⇒ 「剔平局 / 含平局 / 含未判」四种分母取法给出同一个数（最大口径差 0.0pp），所以**统一口径不立项**，已引用的胜率一个都不必重算。
- 已知限制：`lc_winrate.py` / `probe_citation_effect.py` 的空分母本来就诚实印「0 对」，故未进判据，但它们对**部分样本**同样无感；「文件名里的 n 就是预登记 n」只在带 n 的命名下成立（`g36_blind_before.txt` 不触发告警 ≠ 正确）。
- G1 **260 passed / 5 deselected / RC=0**（本轮没动被测物，这正是应有的样子）；`companion/**` 一字未动 ⇒ 不部署、不触发 drift。#25 起跑仍等用户点头。

"""

HDR = "# 交接日志（HANDOFF）"


def crlf(t: str) -> bytes:
    return t.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


orig = HAND.read_bytes().decode("utf-8")
if "轮 123" in orig:
    print("HANDOFF 已有轮 123 ⇒ 不重复插")
    sys.exit(2)
if orig.count(HDR) != 1:
    print(f"标题出现 {orig.count(HDR)} 次 ⇒ 拒改")
    sys.exit(2)
i = orig.index(HDR) + len(HDR)
new = orig[:i] + "\r\n\r\n" + SEC.rstrip("\n") + "\n\n" + orig[i + len("\r\n\r\n"):]
HAND.write_bytes(crlf(new))
b = HAND.read_bytes()
ok = b.count(b"\r\n") == b.count(b"\n")
print(f"HANDOFF：{len(orig.splitlines())} → {len(new.splitlines())} 行｜CRLF 未破={ok}")
sys.exit(0 if ok else 1)

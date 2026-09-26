"""轮 123 落盘：把「配对读数脚本的三种态」写进 ITERATION_LOG 与 RUNTIME_STATE 时钟。

为什么要脚本而不是手改：这两份文档是 CRLF，Windows 下 `Path.write_text` 会把整份文件
翻成 CRLF↔LF 混合，diff 会变成全文件重排。这里只 append/替换指定锚点，写完当场断言
「CR 数 == LF 数」，不等就还原并退出非 0。锚点出现次数不是 1 也直接拒改（防止把
一段话改到别处的同形文字上）。
"""
from __future__ import annotations

import pathlib
import sys

DOCS = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban" / "docs"
if not DOCS.is_dir():                      # 脚本可能被挪进快照目录
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "code" / "yanban" / "docs").is_dir():
            DOCS = p / "code" / "yanban" / "docs"
            break
LOG = DOCS / "ITERATION_LOG.md"
STATE = DOCS / "RUNTIME_STATE.md"

SECTION = """

## 轮 123（2026-09-24 早）：配对读数脚本自己会「假装有数」——三种态各钉一道护栏

**只动量具，`companion/**` 一字未改 ⇒ 不需要部署。** 起因是两件小事撞在一起：想统一四台配对读数
脚本的分母口径，以及想知道「评委会不会判平局」。量完的结果是**前一件事不立项、后一件事把两台
仪器当场崩在真实证据文件上**。

### ① 先测量：四把尺在 11 份真实转储上给出同一个数（负结果，照记）

新仪器 `exp_tie_convention.py`（零模型调用，跑数前先过手算样例自检：4 胜 2 负 1 平 1 未判 ⇒
三个率必须分别是 66.7%/57.1%/50.0%）。它按「剔平局 / 含平局 / 全部行（含未判）」三种分母并排算，
**故意不印 p、不印谁赢**：

- 全部 11 份、143 局：**平局 0、未判 0** ⇒ 最大口径差 **0.0 个百分点**。
- ⇒ `read_lcarm` / `analyze_blind_pairs` / `lc_winrate` / `probe_citation_effect` 这四台
  在这批数据上本来就是同一个数，日志里引用过的 17%/22%/33%/39%/56% **一个都不需要重算**；
  「统一口径」这件事按轮 113 的规矩**不能记成缺陷，也就不能顺手去『修』**。
- 但同一次扫描白捡到一个真问题：**g52 的文件名写着 n36，转储里只有 35 行**，
  而**没有任何一台仪器会喊出来**——这就是「样本没跑完照样出聚合」在配对仪器上的形态。

### ② 修之前：两台脚本在仓库里的真实证据文件上当场崩，且都是**印完前半截才死**

- `read_lcarm.py g58…txt` → `ZeroDivisionError`（第 40 行「合并」那行）。g58 没有
  `strong_outcome` 这个键 ⇒ `recs` 空列表，逐份那几行什么都不印，合并行照样除 0。
  长跑读数会被切成半份，而**半份最容易被人当成整份引用**。
- `analyze_blind_pairs.py g36…txt` → `KeyError: 'yanban_items'`（第 88 行）。那代转储还没这个字段，
  胜率那行已经印出去了，然后死在结构指标上。
- 夹具另复现两条：只有一份重复 ⇒ `recs[1]` IndexError；分母 0 ⇒ `wins / max(1, decided)` **印成
  「胜率 0%」**——0% 会被读成「一局没赢」，真相是「压根没判」。

### ③ 修之后：`guard_pairwise_readers.py` 把三种态各钉一道，并配四条变异证明它们真会红

| 态 | 判据 | 修完的印法 |
| --- | --- | --- |
| 空分母 | A1/B3 | 「未测（0 局判定）」，CI 印「—」，绝不印 0% |
| 部分样本 | B2 | 「⚠️ 部分样本：转储 35 行 ≠ 文件名声明 n=36 ⇒ 只作个案」 |
| 字段不存在 | B1 | 「（这一代转储没有 yanban_items 字段 ⇒ 不印）」，不拿默认空列表算出 0.00 |
| 没读到任何行 | A3 | RC=2 ＋「什么都没读到，不等于胜率为 0」 |

- 判据 **7/7 绿**，变异 **4/4 被抓**（M1 把空分母改回 `max(1,n)` 掩盖 ⇒ 只有 A1 红；
  M2 拆「只有一份重复」护栏 ⇒ A2 红；M3 拆部分样本告警 ⇒ B2 红；M4 缺字段改成返回 0.00 ⇒ B1 红）。
- 🔴 变异守卫**自己**踩过的两个坑这次提前避掉：判据用「必须出现 + 绝不许出现」成对写
  （只写「必须出现」会让崩溃也算通过），源文件变异后按**字节**还原并断言 sha256 与还原前一致
  （手改或 `write_text` 会把 LF 翻成 CRLF，等于每跑一次守卫就污染一次被守卫物）。
- **A4 是回归对账**：g59 那份日志引用过的六个数（39/29/34%、56/65/60%）必须逐字不变，
  否则「修仪器」就会变成「改历史读数」。修完六数全同。
- G1 **260 passed / 5 deselected / RC=0**（与轮 122 同数——本轮没动被测物，这正是应有的样子）。

### 已知限制（不粉饰）

- 覆盖只到 `read_lcarm.py` / `analyze_blind_pairs.py` 两台。`lc_winrate.py` 与
  `probe_citation_effect.py` 的空分母分支本来就诚实印「0 对」，所以没进判据；
  但它们对**部分样本**同样无感——下一轮要么一起纳入，要么明说不管。
- 「文件名里的 n 就是预登记样本量」只在 `…_n36.txt` 这类命名下成立；`g36_blind_before.txt`
  这种不带 n 的文件，告警分支**根本不触发**（不触发 ≠ 正确）。
- 「评委从不出平局」是**这批数据**的实测事实（143 局），不是评委代码禁止了平局。

"""

CLOCK_OLD = "clock: 轮 1-122 预登记（2026-09-24 06:2x，"
CLOCK_NEW = ("clock: 轮 1-123（2026-09-24 07:0x，🆕 **配对读数脚本的三种态修完，产品代码零改动**："
             "`read_lcarm.py` 在真实文件 g58 上 ZeroDivisionError、`analyze_blind_pairs.py` 在 g36 上 "
            "KeyError，两处都是**印完前半截才死**（半份读数最容易被当整份引用）。新增 "
             "`guard_pairwise_readers.py`：空分母印「未测（0 局判定）」不印 0%、行数≠文件名 n 自己喊"
             "「部分样本」、字段不存在说「不印」而不是算出 0.00、没读到任何行 ⇒ RC=2；判据 7/7、"
             "变异 4/4 全被抓（变异后按字节还原源文件并断言 sha 一致），A4 拿 g59 日志引用过的六个数做"
             "回归对账（39/29/34%、56/65/60% 逐字未变）。🔴 顺手把「统一四台脚本分母口径」这件事**否掉了**："
             "新仪器 `exp_tie_convention.py` 在 11 份真实转储 143 局上量到平局 0、未判 0 ⇒ 四种分母取法"
             "给出同一个数，最大口径差 0.0pp，已引用的胜率一个都不必重算；白捡的真问题是 g52 文件名写 "
             "n36 而转储只有 35 行且原先无感。G1 260 passed / 5 deselected（未动被测物）。"
             "限制：`lc_winrate`/`probe_citation_effect` 对部分样本仍无感；「文件名 n=预登记 n」只在带 "
             "n 的命名下成立。证据 `docs/evidence/g105_pairwise_reader_guard.txt`。"
             "旧一轮 06:2x，")


def crlf(text: str) -> bytes:
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


def check_eol(path: pathlib.Path) -> bool:
    b = path.read_bytes()
    return b.count(b"\r\n") == b.count(b"\n")


def main() -> int:
    if not LOG.is_file() or not STATE.is_file():
        print(f"仪器不工作：LOG={LOG.is_file()}／STATE={STATE.is_file()}")
        return 2
    if not check_eol(LOG) or not check_eol(STATE):
        print("两份文档本来就有混合换行 ⇒ 先人工确认再落盘，脚本不动")
        return 2
    log = LOG.read_bytes().decode("utf-8")
    if "轮 123" in log:
        print("ITERATION_LOG 已有轮 123 ⇒ 不重复追加")
        return 2
    anchor = "现状：起跑仍未执行"
    if log.count(anchor) != 1:
        print(f"锚点「{anchor}」出现 {log.count(anchor)} 次 ⇒ 拒绝追加（怕落到同形的别处）")
        return 2
    tail_pos = log.rindex(anchor)
    LOG_BAK = log
    LOG.write_bytes(crlf(log[:tail_pos] + log[tail_pos:].rstrip("\r\n") + "\n"
                         + SECTION.lstrip("\n")))

    st = STATE.read_bytes().decode("utf-8")
    if st.count(CLOCK_OLD) != 1:
        print(f"时钟锚点出现 {st.count(CLOCK_OLD)} 次 ⇒ 文档已写过一轮，回滚日志追加")
        LOG.write_bytes(crlf(LOG_BAK))
        return 2
    STATE_BAK = st
    STATE.write_bytes(crlf(st.replace(CLOCK_OLD, CLOCK_NEW, 1)))

    ok = check_eol(LOG) and check_eol(STATE)
    if not ok:
        LOG.write_bytes(crlf(LOG_BAK))
        STATE.write_bytes(crlf(STATE_BAK))
        print("落盘后换行风格被破坏 ⇒ 两份都还原，退出非 0")
        return 1
    print(f"ITERATION_LOG：{len(LOG_BAK.splitlines())} → {len(LOG.read_bytes().decode('utf-8').splitlines())} 行")
    print(f"RUNTIME_STATE：时钟已换到轮 123（旧轮正文保留为「旧一轮 06:2x」）")
    print("判读：两份文档 CRLF 未破、锚点各命中一次 ⇒ 落盘成功。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

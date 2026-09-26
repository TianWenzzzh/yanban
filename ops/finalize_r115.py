"""轮 115 收尾落盘：g96b 证据文件 + ITERATION_LOG 的实测段（这份文档 blob 是 CRLF，按字节写回）。"""
import pathlib
import subprocess
import sys

BASE = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban")
SRC = pathlib.Path(r"C:/Users/Public/g96b2_gate_yield.txt")
DST = BASE / "docs" / "evidence" / "g96b_gate_yield_n48.txt"
LOG = BASE / "docs" / "ITERATION_LOG.md"

HEAD = """# g96b｜闸门产量 n=48（轮 115，部署 `329ff71` 之后，drift RC=0）

- 命令：`run_cloud_probe.py probe_gate_yield_v2.py 6` → 上限 6 轮 × 4 情景 × 2 轮 = **48 条回复**
  （探针自报这一行；第一次我误传 `48`，那等于 384 条 ≈ 6 小时，已在第 61 条上杀掉重跑）。
- 结论行「全部闸门都在减少违规」；本地管道这次没断，stdout 全量落盘，
  边车 `/tmp/probe_out_probe_gate_yield_v2.txt` 作二次对账。
- ⚠️ stderr：`arXiv HTTP 406` 与 `Semantic Scholar HTTP 429` 全程熔断 → 论文卡基本只剩 OpenAlex 供给，
  这很可能就是下面 `no_citation` 0/48 的机制（这台探针的情景里当轮常常**没有卡**，闸门按设计不开火）。

## 预登记判据的读法

| 判据 | 线 | 实测 | 判定 |
|---|---|---|---|
| R1 `too_long` 触发率 | ≤2% | 0/48 = 0% | 过 |
| R3 `no_substance` | 不升高 | 0% → 0% | 过 |
| R3 `fake_title` | 不升高 | 15% → **0%** | 过（反而清零） |
| R4 平均模型调用 | ≤2.40 | **2.00**（g90b 为 2.10） | 过 |
| R2 有卡回复长度中位 | 增幅 ≤15% | 778 → 825 = **+6.0%**（取自 g96a 两份夹具同口径） | 过 |
| M1 有卡零引用率 | ≤10% | 33%（2/6） → **7%**（2/30） | 达标，但 p=0.121 判不出显著 |

## 必须一起读的那条坏消息

`no_citation` 在这 48 条里**一次都没开火**（闸门前 0/48 → 闸门后 0/48）。
所以 R1/R3/R4 这几条"闸门没让事情变糟"的证据，**并没有真正测到这条闸门的代价**——
它是在一个它压根没出手的池子上量的。能证明它开火并修得回来的，目前只有单元测试；
线上一条都没有。下一轮要么让这台探针的情景带上卡，要么让 g96a 那台报出"重采样次数"。

## 逐道闸门原始读数

"""

ADD = """
### 实测段（g96a + g96b 回来后补写；判据一字未改）

**M1 达标，且没有一条判据是靠运气过的**：有论文卡的回复里零引用 **33%（2/6）→ 7%（2/30）**，
线是 ≤10%；窄口径密度 1.67 → 1.77 条/回复；R1 `too_long` 0/48；R3 `fake_title` 15%→0%、
`no_substance` 0%→0%；R4 平均 **2.00** 次调用（g90b 是 2.10）；R2 有卡回复中位 778→825 字 = +6.0%。
⇒ **闸门留下**（预登记写的是"任一超标即回退"，没有一条超标）。

**三条不粉饰的**：

1. **这个降幅判不出显著**。2/6 vs 2/30 的 Fisher 双侧 p=**0.121**。判据是按"率"写死的，
   所以达标就是达标；但**预登记本身有缺陷：拿 n=6 的基线去定一条 ≤10% 的率判据**，
   这种判据永远证伪不了。改法（下一轮的规矩）：**率判据必须两侧都预登记最小分母**，
   基线分母不足就先补基线，而不是先写判据。
2. **护栏测了个空**。`no_citation` 在 g96b 那 48 条里 **0 次开火**——那台探针的情景多数当轮没有论文卡
   （stderr 里 arXiv 406、Semantic Scholar 429 全程熔断，供给只剩 OpenAlex）。
   于是"R1/R3/R4 没变糟"是在一个闸门没出手的池子上量的，**没测到这条闸门的代价**。
   这是轮 113「改了但没咬到」的同一个形状，这次轮到我自己踩。
   能证明它会开火的证据目前只有 5 条单元测试，线上一条没有。已开任务：要么让那台探针带上卡，
   要么让 `probe_citation_gap` 报出"这条回复被重采样过几次"。
3. **顺手量到一条新地板**：同批 50 条里引用句接地率 **48/62 = 77%**（`no_evidence` 14 句、挂错编号 0），
   对比 g92 的 12/12 = 100%。Fisher 双侧 p=0.107，**同样判不出显著**，而且两轮各自重新检索、
   论文池本就不同 ⇒ 只能记成"这一维第一次有了大 n 的地板读数"，
   **既不能记成闸门的功劳，也不能记成闸门的过错**。逐句分类与产品 `grounding_report` 50/50 对账一致。

**仪器与操作的四笔账**（都已落成可复跑的形态）：

- 我把 `probe_gate_yield_v2.py` 的参数当"总条数"传了 `48`，实际是 **48 轮 × 4 情景 × 2 = 384 条**（≈6 小时）。
  探针**首行就自报了上限**，我没读就起长跑。第 61 条时 `docker top` 取宿主 PID 杀掉、重跑 N=6。
  规矩：**起长跑前先读仪器自报的规模行**，别信自己对参数的印象。
- 被杀那轮的 61 条没浪费：新增 `parse_gate_yield_lines.py`，从逐样本行还原汇总
  （R1/R2/R3 出得来，唯独模型调用次数只在收尾合计里 ⇒ 那份自己标注"判不了 R4"）。
  负测：拿 g96a 的输出喂它 → RC=2「一条都没还原出来」。还原读数（n=61）：`too_long` 0%、
  `fake_title` 13%→0%、`no_substance` 0%、`no_citation` 1%→0%——与 48 条那轮同向，只作一致性核对。
- `fetch_probe_output.py` 取 JSON 夹具时印 RC=4"末 3 行没有收尾行"：**它的收尾判据是按文本边车设计的**，
  看不懂单行 JSON；且 `/tmp/citegap.json` 会被 Git Bash 翻成 Windows 临时目录，必须带
  `MSYS_NO_PATHCONV=1`（工具选择如实拒写而不是瞎写，这点是对的）。两条各开一个任务。
- `probe_citation_gap.py` 的夹具原来**只在收尾那一刻落盘**（g90 那次整轮读数就是这么丢的）。
  本轮改成每条 `_save()`（`.tmp` + `os.replace`，任一刻都能 `json.load`），
  离线验过"第二次是整份重写而不是追加"。⚠️ 本轮这份 50 条的夹具是**改之前**跑的，仍是一次性落盘——
  只是这次管道没断，取回了完整的 50 条。

**收掉一笔欠账**：`too_long` 分支此前零覆盖，新增一条测试钉住"两轮都用完仍超长 ⇒ **照发、不截断**"。
写的时候先踩自己一脚：输入写成 `long_text[:900]`，900 字没超 1200 阈值，`repair` 一次都没重采样
（`calls==0`），测试当场把"夹具没进入被测分支"暴露出来——这正是测试该有的样子。

**G1**：**259 passed / 5 deselected / RC=0**（65.06s，仓内 `.venv` + `PYTHONUTF8=1`）
= 253 + 5 条闸门用例 + 1 条截断现状。**线上 build**：`329ff71`（drift 部署前 RC=3 只点名 `mentor.py`，部署后 RC=0）。
探针本轮新建 50 + 48 个项目（id 在两份证据文件里），按用户 2026-09-22 的决定不清理、只登记。
"""


def main() -> int:
    # 先落被杀那轮的 61 条（日志里引用了它的还原读数，必须可核对）
    aborted = pathlib.Path(r"C:/Users/Public/g96b_gate_yield.txt")
    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / "parse_gate_yield_lines.py"),
                        str(aborted)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and "还原出 61 条样本" in r.stdout, f"61 条那份还原失败 rc={r.returncode}"
    head0 = ("# g96b0｜被杀那轮的 61 条（轮 115，参数误传 48=384 条上限，第 61 条上停）\n\n"
             "由 `parse_gate_yield_lines.py` 从逐样本行还原，**不含模型调用次数**（判不了 R4）。\n"
             "只作与 g96b（n=48）的一致性核对，不替代预登记的那份读数。\n\n")
    (BASE / "docs" / "evidence" / "g96b0_gate_yield_aborted_n61.txt").write_bytes(
        (head0 + r.stdout).encode("utf-8"))

    body = SRC.read_bytes().replace(b"\r\n", b"\n")
    assert "全部闸门都在减少违规" in body.decode("utf-8"), "拿到的不是完整跑批，先别落盘"
    DST.write_bytes((HEAD + "\n（以下为本机 stdout 原文，含 stderr 的 provider 熔断行）\n\n").encode("utf-8") + body)
    got = DST.read_bytes()
    assert got.endswith(body) and got.count(b"\r") == 0
    print("g96b 证据：", len(got), "字节，CR=", got.count(b"\r"))

    raw = LOG.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n") > 0, "日志预期纯 CRLF"
    s = raw.decode("utf-8")
    assert ADD.strip().splitlines()[-1] not in s, "实测段已经写进去了，别写两遍"
    tail = s.splitlines()[-1]
    new = s if s.endswith("\n") else s + "\n"
    LOG.write_bytes((new.rstrip("\n") + "\n" + ADD).replace("\n", "\r\n").encode("utf-8"))
    back = LOG.read_bytes()
    t = back.decode("utf-8")
    assert t.count("实测段（g96a + g96b 回来后补写") == 1, "实测段没恰好写进一次"
    assert back.count(b"\r") == back.count(b"\n"), "追加造成了混行尾"
    print("日志：追加前末行 =", tail[:60], "| 行数", len(t.splitlines()),
          "| CR=LF=", back.count(b"\r"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

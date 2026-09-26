"""HANDOFF 顶部插入轮 115 交接节（这份文档是 CRLF；先归一再放大，避免行尾翻倍）。"""
import pathlib
import sys

P = pathlib.Path(r"E:/AIC智能体迁移包/code/team-repo/docs/HANDOFF.md")
ANCHOR = "## 2026-09-23（15:4x）· AI-S · 轮 114"

SECTION = """## 2026-09-23（20:2x）· AI-S · 轮 115：**第一条"引用闸门"上线并量完**，判据全过——但护栏是在闸门没出手的池子上量的

**改了什么**：`mentor.violations()` 新增 `no_citation`——给了论文卡、整条回复却一处来源都不挂 →
重采样一次。口径 `[n]`/`【n】`/`《论文》` 与 `llm`/`evidence` 同一套（换口径闸门和产品会各认一遍）。
开闸依据是机械基线：g92 夹具重放里"有卡却零引用"占有卡回复 2/6 = 33%，抽出来看的两条都是
"手里 8 篇却让学生自己去读文献"。`SYSTEM` 第 4 条本来就要求写角标，三成不听 ⇒ 缺的是 enforcement。

**读数**（判据跑前写死在 yanban `docs/ITERATION_LOG.md` 轮 115，一字未改）：
M1 有卡回复零引用 **33% → 7%（2/30）**，线 ≤10% ⇒ 达标；R1 `too_long` 0/48；
R2 有卡回复长度中位 +6.0%；R3 `fake_title` 15%→0%、`no_substance` 0%→0%；
R4 平均 **2.00** 次调用（g90b 是 2.10）⇒ **闸门留下**。

**接手的人必须先知道的三条限制**（都写进日志了，别当"已完成"读）：
1. **这个降幅判不出显著**：2/6 vs 2/30 Fisher 双侧 p=0.121。预登记的缺陷在我这边——
   拿 n=6 的基线定一条 ≤10% 的率判据，这种判据永远证伪不了。新规矩：**率判据两侧都要预登记最小分母**。
2. **护栏测了个空**：`no_citation` 在 g96b 那 48 条里 **0 次开火**（那台探针的情景多数当轮没卡：
   arXiv 406、S2 429 全程熔断，供给只剩 OpenAlex）。所以 R1/R3/R4 是在闸门没出手的池子上量的，
   **它的线上代价至今没测过**；能证明它开火的只有 5 条单元测试。→ 待办见任务 #18。
3. 同批量到引用句接地率 12/12=100% → **48/62=77%**（p=0.107 判不出，且两轮各自重新检索）：
   **只是这一维第一次有大 n 地板读数，不归功也不归过**。

**顺手做的**：① 仪器增量落盘（`probe_citation_gap` 每条 `_save()`，`.tmp`+`os.replace`）——
原来只在收尾 dump 一次，中途断线整份作废（g90 丢读数就是这么来的）；
② 新增 `输出/scripts/parse_gate_yield_lines.py`，被杀的长跑能从逐样本行还原汇总（还原不了模型调用次数，
它自己会声明"判不了 R4"）；③ 收掉第 15 号欠账：一条测试钉住「`too_long` 两轮用完仍超长 ⇒ 照发、**不截断**」。

**门与状态**：G1 **259 passed / RC=0**（必须用仓内 `.venv`，anaconda 那份缺 `acps_sdk`）；
线上 build = yanban `329ff71`（`check_cloud_drift.py` 部署前 RC=3 只点名 `mentor.py`，部署后 **RC=0**）；
yanban 提交链 `329ff71`→`6e9090d`→`f5fe118`→`54a87dc`→`8c98112`。
`yanban/data/yanban.db` 按用户决定**保持现状、每次镜像都不提交**。

**已知污染（只登记不清理）**：本轮探针新建 50 + 48 个项目，id 在
`yanban/docs/evidence/g96a_citegap_online.txt` 与 `g96b_gate_yield_n48.txt` 的「跑完可清理」行；
另有一次被杀的跑法新建约 30 个（`g96b0_gate_yield_aborted_n61.txt` 是它的还原读数，不含 id）。

**下一件事（按优先级）**：① 任务 #18 让这条闸门的代价可测；② 任务 #14 P2 的 A/B——
同一台 g93 尺在"有认知层 / 没有认知层"两个 build 上各跑一遍，判据照例跑前写死；
③ 任务 #17 `fetch_probe_output` 补 `--json` 判据（它现在对单行 JSON 印 RC=4 说"没跑完"）与 MSYS 路径防呆。

**两条环境提醒（本轮各踩一次）**：起长跑前**先读探针自报的规模行**——我把 `probe_gate_yield_v2.py` 的参数
当总条数传了 48，实际是 48 轮 × 4 情景 × 2 = 384 条（≈6 小时），第 61 条才杀掉；
从容器取文件要带 `MSYS_NO_PATHCONV=1`，否则 `/tmp/x.json` 被 Git Bash 翻成 Windows 临时目录。

"""


def main() -> int:
    raw = P.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n") > 0, "HANDOFF 预期纯 CRLF"
    s = raw.decode("utf-8").replace("\r\n", "\n")
    assert s.count(ANCHOR) == 1, f"锚点命中 {s.count(ANCHOR)} 次"
    assert "轮 115" not in s, "轮 115 的交接节已经在了，别写两遍"
    s = s.replace(ANCHOR, SECTION + ANCHOR, 1)
    P.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    back = P.read_bytes()
    assert back.count(b"\r") == back.count(b"\n"), "行尾翻倍"
    t = back.decode("utf-8")
    assert t.count("· 轮 115：") == 1 and t.index("· 轮 115：") < t.index(ANCHOR.replace("\n", ""))
    print("插入后 CR=LF=", back.count(b"\r"), "| 行数", len(t.splitlines()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

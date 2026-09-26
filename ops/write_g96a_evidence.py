"""把 g96a 的原始 stdout 落进 docs/evidence，并加上溯源头（本地管道断过就要靠这份对账）。"""
import hashlib
import pathlib
import subprocess

SRC = pathlib.Path(r"C:/Users/Public/g96_citegap.txt")
DST = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/evidence/g96a_citegap_online.txt")
FIX = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/evidence/g96_citegap_fixture.json")

HEAD = """# g96a｜线上 50 条回复的引用密度与支撑性（轮 115，闸门 no_citation 部署后）

- 部署：yanban `329ff71`（轮 115），`sync_cloud.py` RC=0、探活 200、项目数 496→496；
  `check_cloud_drift.py` 部署前 RC=3（只点名 `companion/conversation/mentor.py`）→ 部署后 **RC=0**。
- 仪器：`probe_citation_gap.py`（`run_cloud_probe.py` 透传真实退出码）reps=10 × 5 情景 = 50 条。
- 夹具：`g96_citegap_fixture.json`（从容器 `/tmp/citegap.json` 用 `fetch_probe_output.py` 取回，
  需 `MSYS_NO_PATHCONV=1`，否则 Git Bash 把 `/tmp/...` 翻成 Windows 临时目录 → 工具如实 RC=2 拒写）。
  sha256 前 12 = %s
- **本文件的退出码是推出来的，不是量到的**：探针只有在「逐句分类与产品对不上账」时才 `return 2`，
  而末尾 `✅ 逐句分类与产品合计份份对得上账` 这行印出来了 ⇒ RC=0。
  另：`fetch_probe_output.py` 对这份 JSON 印了 RC=4（"末 3 行没有收尾行"），那是它的判据按
  **文本边车**设计、看不懂单行 JSON，不代表没跑完——这条限制记进 ITERATION_LOG 轮 115。

## 闸门靶子（M1，口径与预登记同一台仪器：`[n]`/`【n】`/`《`）

| | 有论文卡的回复 | 其中零引用 | 率 |
|---|---|---|---|
| 基线 g92（轮 112 build） | 6 | 2 | 33%% |
| g96a（本轮 build） | 30 | 2 | **7%%** |

- 判据 M1「≤10%%」→ **达标**（分母 30 ≥ 6，满足预登记的最低分母）。
- ⚠️ 但**这个降幅在统计上判不出来**：2/6 vs 2/30 的 Fisher 双侧 p=0.121。
  达标是按预登记的**率**判的，不是按显著性判的；预登记本身的缺陷（拿 n=6 的基线定率判据）记进日志。
- 窄口径密度：有卡回复平均带角标句 1.67 → **1.77** 条/回复。
- 长度（R2）：有卡回复中位 778 → 825 字 = **+6.0%%**（判据 ≤15%%）；全部回复中位 726 → 631 字。
- 残余那 2 条零引用**都出自同一情景**（"我已经读了二十来篇多智能体协作的…"，476 字 / 586 字）：
  这条情景要的是"怎么组织综述"，模型两轮重采样后仍不肯落到具体论文上。n=2，只算线索。

## 另一维的新地板（不是本闸门的功劳也不是它的过错）

- 引用句接地率：g92 12/12 = 100%% → g96a **48/62 = 77%%**（`no_evidence` 14 句、`misnumbered` 0）。
- Fisher 双侧 p=0.107 ⇒ **同样判不出显著**；而且两轮的论文是各自重新检索的，池子内容本就不同，
  所以这条只能记成「该维首次有了大 n 地板读数」，**不能记成闸门把质量弄坏了**。
- 逐条分类与产品 `grounding_report` 50/50 对得上账 ⇒ 这把尺的口径与产品一致这一点是可用的。

## 已知污染

本探针新建 50 个项目，id 逐条印在下面「跑完可清理」行里（按用户 2026-09-22 的决定：不清理，只登记）。

---

"""


def main() -> int:
    body = SRC.read_bytes()
    assert body, "原始 stdout 是空的，别生成一份空头证据"
    digest = hashlib.sha256(FIX.read_bytes()).hexdigest()[:12]
    head = (HEAD % digest).encode("utf-8")
    text = head + body
    if DST.exists():
        old = DST.read_bytes()
        assert len(old) > len(text), f"本地那份更长（{len(old)} > {len(text)}），不覆盖"
    DST.write_bytes(text)
    got = DST.read_bytes()
    assert got.endswith(body), "正文没接上"
    crlf = subprocess.run(["git", "-C", str(DST.parents[2]), "ls-files", "--eol",
                           "--", str(DST.relative_to(DST.parents[2]))],
                          capture_output=True, text=True).stdout.strip()
    print("写入", len(got), "字节；CR 数", got.count(b"\r"), "；git ls-files --eol:", crlf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

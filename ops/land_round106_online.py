"""轮 106 部署后追加：把线上复现的读数落成证据并写进日志。

行尾一律字节级处理；探针输出原样搬运，不手抄数字（规矩 6）。
"""
import shutil
from pathlib import Path

REPO = Path(r"E:\AIC智能体迁移包\code\yanban")
TMP = Path(r"C:\Users\天问\AppData\Local\Temp")
LOG = REPO / "docs" / "ITERATION_LOG.md"
SRC = TMP / "g71_zero_cloud.txt"
DST = REPO / "docs" / "evidence" / "g71_zero_papers_cloud.txt"

raw = SRC.read_bytes()
DST.write_bytes(raw)
head = [ln for ln in raw.decode("utf-8").splitlines() if "实际入库" in ln or ln.startswith("④ crossref")]
print(f"证据写入 {DST.name}（{len(raw)} 字节）")
for h in head:
    print("  " + h)

ADD = """

### 部署后线上复现（00:57 部署 `8347603`，00:58 跑 `probe_zero_papers`，同探针同两句原话）

| 读数 | g69b（轮 105，改动前） | g71（本轮，改动后） |
|---|---|---|
| 产品两轮实际入库 | **0 篇** | **8 篇** |
| `intent.extra` 读回 | `{}` | `{query_variants, low_relevance, search_engine_returned: 8, search_stored: 0}` |
| 同进程直调 Crossref | 8 条 / 8 带摘要 | 8 条 / 8 带摘要（未变，供给一直是对的） |

`search_stored=0` 是**第二轮**的数：第一轮 8 篇已入库，第二轮引擎又给同样 8 篇、去重全命中——
这正是以前完全看不见的那一格，现在能分清「又查了一批新的」和「查了但没有新增」。
情景 3 的产品症状（用户被提示「先聊到出结果再写综述」）根因消除。

部署自检：健康 OK、`Crossref 摘要阶梯 命中 2`、`综述引用闸门 命中 2`、项目数 385 → 385。
证据：`g71_zero_papers_cloud.txt`。

**仍欠**：`g68` 那 54% 的**归因拆分**（摘要阶梯 vs 引用闸门）要靠这一版线上跑的
`probe_critique_depth`（它会打 `sections_cited`）——正在跑，读数出来后单独记，不提前下结论。
"""

data = LOG.read_bytes()
LOG.write_bytes(data + ADD.replace("\n", "\r\n").encode("utf-8") if b"\r\n" in data[-400:]
                else data + ADD.encode("utf-8"))
print(f"日志追加：{len(data)} → {LOG.stat().st_size} 字节")

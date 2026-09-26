"""轮 117 补记六：产品自己也有两把尺——`_cite_missing_sections` 的"0 句"与闸门的"有痕迹"不是一回事。

这段**自带证明**：脚本先重放产品里那两处判定，确认它们对同一份文本给出不一致的答案，才允许把结论写进日志；
重放不成立就抛异常、一个字都不落盘（免得又写一条"读代码读出来的"当实测）。
"""
import pathlib
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(ROOT))
PATH = ROOT / "docs" / "ITERATION_LOG.md"

SAMPLE = "这份研究提出了一套标定流程【1】，并在实车上验证了它的稳定性。"


def proof() -> tuple[bool, int]:
    """闸门认不认这条挂了来源？计数尺数到几句？两者不一致才成立。"""
    from companion.conversation import mentor
    from companion.literature import evidence
    papers = [{"title": "Calibration pipeline for autonomous driving",
               "abstract": "We propose a calibration pipeline and validate it on a real vehicle "
                           "with stable results across runs and sensors.",
               "year": 2024}]
    gate = bool(mentor._CITE_TRACE.search(SAMPLE))            # mentor.py:802 含 【\\d】
    cited = evidence.grounding_report(SAMPLE, papers)["cited_sentences"]   # evidence.py：只认 [n] 与《》
    return gate and cited == 0, cited


def main() -> int:
    disagree, cited = proof()
    assert disagree, "重放不成立：两把尺其实同口径 ⇒ 这条结论不该写进日志"
    SECTION = f"""### 轮 117 补记六：产品内部也有同样两把尺——`_cite_missing_sections` 会为一个【1】白烧一次调用

补记五那条口径差不是探针独有的，**产品自己就踩在同一处**。重放证明（这段是跑出来的，不是读出来的）：
拿一句只用 `【1】` 挂来源的话 `{SAMPLE}`：

- 闸门那把尺 `mentor.py:802` 的 `_CITE_TRACE = \\[\\d{{1,2}}\\]|【\\d{{1,2}}】|《` ⇒ **判它"已挂来源"**；
- 计数尺那把 `evidence.grounding_report`（逐句扫，句子须 ≥8 字且只认 `[n]` 与 `《`）⇒ **数到 {cited} 句**。

⇒ `report.py:136-138` 挑"一条依据都没挂的节"用的是**计数尺**的 0：
一节如果只用 `【n】` 挂来源，会被判"没挂"⇒ 花一次模型调用重写；
而 `report.py:150` 的采纳判据同样是计数尺（`cited_sentences >= 1`），
重写后若模型仍用 `【n】`，这次重写会被**整节丢掉** —— 一次调用白烧，还顺手退回旧版。
两个闸门对"挂了来源"的定义不一致，钱与产物都受影响，只是今天没有量到它咬到几节。

🔴 因此**不在这里顺手改**（轮 90 的老规矩：没量过就不动闸门）。改法有两个，成本不同：
① 只对齐判据：`_cite_missing_sections` 的 `todo` 与采纳判据都改用与闸门同一个 `_CITE_TRACE`
（不动 `grounding_report`，那会改 g92 的 77%、g68 的 7/13、g93 的中位 0.80 这些历史读数的含义）；
② 让 `grounding_report` 也认 `【n】` —— 语义更一致但**会重定义已发布指标**，要重跑基准才能写。
先量线上报告库里"痕迹有、计数为 0"的节占比（已登记为待办 #23），占比非零再选 ①。
"""
    old = PATH.read_bytes().decode("utf-8")
    assert "轮 117 补记六" not in old, "补记六已写过，别重复 append"
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"补记六已 append（重放证据：闸门=已挂、计数尺={cited} 句）｜CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

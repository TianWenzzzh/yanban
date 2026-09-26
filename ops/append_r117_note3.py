"""轮 117 补记三：键名缺陷是否扩散 —— 审了全部 grounding_report 消费者。纯 append。"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """### 轮 117 补记三：这个键名缺陷扩散了没有？—— 全部消费者审过，历史接地读数不受影响

结论：**没有扩散**。`probe_rubric_live` / `probe_abstract_pool` / `probe_citation_gap` /
`probe_read_reports` / `probe_counterev_position` / `probe_critique_depth` 读键用的是**下标**
（`g["cited_sentences"]`、`...["coverage"]`），产品改键名会当场 `KeyError` 而不是静默给 0 ⇒
**g92 的 77%、g68 的带角标节 7/13、g93 的接地中位 0.80 这些读数仍然成立**，不必重跑。

唯一"带默认值读分母"的位置是 `probe_critique_depth.py`，同一个键读两次：`rows` 里的
`gr.get("cited_sentences", 0)` 和打印行里的 `gr.get('cited_sentences', 0)`。键名是对的，所以今天
没受影响，但它属于同一类失效形状，两处都已改成 `gr["cited_sentences"]`（打印行尤其要紧：
`rows` 那处在"引用论文"节被 `if not auto` 跳过，只有打印行会走到）。
同一段里的 `gr.get("coverage")` **故意保留** —— 产品在 `cited=0` 时本来就返回 `None`，
那是"这个量没有"而不是"我读不到"，两者不能混。

于是立一条可以查的规矩：**从产品字典里读"分母/计数"不许带默认值**（带默认值＝把 KeyError 降级成 0）；
默认值只允许用在"该字段本身可以是 None"的量上。写进记忆的那句"失败要印返回体形状"，
这一轮补的是它的另一半：**别让失败变成 0**。
"""


def main() -> int:
    old = PATH.read_bytes().decode("utf-8")
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"补记三已 append → {PATH.name}：CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

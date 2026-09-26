"""轮 56（R5-lite）：给每条回复算一份不经评委的评分卡，并接进对话返回的元数据。

为什么要：胜率读数 n=18 时噪声 ±15pp，单靠它没法归因。评分卡是六个可以在代码里判真伪的维度，
逐轮都能稳定测——轮 52 那套"先规划再写"如果真起作用，应该先在这里看得见，再看胜率。
维度全部对应已写进提示词/计划的硬要求，所以它同时是"提示词有没有被遵守"的实测遵守率。
"""
import pathlib
import py_compile
import sys

PM = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
PD = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\dialogue_manager.py")
mentor = PM.read_text(encoding="utf-8")

OLD = '''def clean(text: str) -> str:'''
NEW = '''RUBRIC_KEYS = ("acceptance", "constraint", "timeline", "decision", "evidence", "one_question")


def reply_rubric(text: str, *, user_text: str = "", intent: Any = None,
                 papers: list[dict] | None = None) -> dict[str, bool]:
    """六个可以代码判真伪的维度。写进提示词的约束只有落到这里才算被遵守。"""
    t = text or ""
    digits = re.findall(r"\\d+(?:[.,]\\d+)?%?|\\d+[kK]\\b", t)
    rec = " ".join(_paper_record(p) for p in (papers or []))
    asked = [a for a in re.split(r"[。！？!?\\n]", t) if a.strip().endswith("？") or a.strip().endswith("?")]
    return {
        "acceptance": bool(re.search(r"直到|以内|不少于|至少|能看到|算得出|跑得出|可复现|通过|达到", t))
                    and len(digits) >= 2,
        "constraint": bool(_tokens(t) & (_tokens(user_text) | _tokens(intent_snapshot(intent)))),
        "timeline": bool(re.search(r"第[一二三123]?[—\\-~至]?[\\d一二三四五六七八九十]+\\s*(个月|周)|"
                                   r"\\d+\\s*(个月|周)[之]?[内后]", t)),
        "decision": bool(len(asked) <= 1 and re.search(r"如果|若|当.{0,12}时|优先|而不是|除非|选.{0,10}因为", t)),
        "evidence": bool(re.search(r"\\[\\d{1,2}\\]|《[^》]{10,}》", t))
                    and any(d.rstrip("%") in rec for d in digits if len(d) > 2),
        "one_question": question_count(t) <= 1,
    }


def clean(text: str) -> str:'''
if mentor.count(OLD) != 1:
    raise SystemExit(f"mentor 锚点命中 {mentor.count(OLD)} 次")
PM.write_text(mentor.replace(OLD, NEW, 1), encoding="utf-8")
py_compile.compile(str(PM), doraise=True)

dm = PD.read_text(encoding="utf-8")
print("mentor 已接入；dialogue_manager 需要人工确认插入点，先只做提示：")

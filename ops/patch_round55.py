"""轮 55（R4）：引用句的数字必须能在被引那篇的记录里找到，否则删句。

依据：《Detecting and Correcting Reference Hallucinations》实测商用系统 3–13% 的引用是编造的，
其中最常见的不是假标题（早被 strip_unverified 管住）而是**真标题配假数字**——
"这篇用 12k 条数据做到 99% 准确率"，而摘要里根本没这两个数。
竞赛诚信红线也要求论文元数据与结论只能来自检索 Provider。

取舍：这里用"删句"而不是"改写"，因为我们没有真值可以替换；
调研里"校验后回炉重写"更适合有依据可补的场合，那种改写由 repair 的闸门负责。
"""
import pathlib
import py_compile
import re
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

OLD = '''def strip_dangling_citations(text: str, papers: list[dict]) -> str:'''
NEW = '''def _paper_record(p: dict) -> str:
    """一篇论文可以拿来当依据的全部文字面。"""
    return " ".join(str(p.get(k) or "") for k in
                    ("title", "venue", "year", "tldr", "abstract", "doi")).lower()


SENT_SPLIT = re.compile(r"(?<=[。！？!?])|\\n")


def ungrounded_number_sentences(text: str, papers: list[dict]) -> list[str]:
    """带角标的那句里，出现"这篇的记录里查无此数"的数字 → 整句列出待删。

    不算数的三类：角标本身 [3]、四位年份（1900—2099）、以及记录里已经出现的数字。
    """
    bad: list[str] = []
    for sent in SENT_SPLIT.split(text or ""):
        s = sent.strip()
        if not s or not re.search(r"\\[\\d{1,2}\\]", s):
            continue
        idxs = [int(m) - 1 for m in re.findall(r"\\[(\\d{1,2})\\]", s)]
        rec = " ".join(_paper_record(papers[i]) for i in idxs if 0 <= i < len(papers))
        if not rec:
            continue
        for num in re.findall(r"\\d+(?:\\.\\d+)?", re.sub(r"\\[\\d{1,2}\\]", " ", s)):
            if 1900 <= int(float(num)) <= 2099 and len(num) == 4:
                continue          # 年份本来就在记录与引用里
            if num in rec or num.rstrip(".0") in rec or f"{num} " in rec:
                continue
            bad.append(sent)
            break
    return list(dict.fromkeys(bad))


def strip_ungrounded_numbers(text: str, papers: list[dict]) -> str:
    """删掉这些句子——宁可少一句，也不能把编造的统计量留在带引用的话里。"""
    out = text or ""
    for sent in ungrounded_number_sentences(out, papers):
        out = out.replace(sent, "")
    return out.strip() if out != text else out


def strip_dangling_citations(text: str, papers: list[dict]) -> str:'''

assert src.count(OLD) == 1, src.count(OLD)
src = src.replace(OLD, NEW, 1)

OLD_TAIL = '''    text = strip_empty_numbering(strip_dangling_citations(strip_unverified(text, papers), papers))
    return text if history else rewrite_false_memory(text)   # 改写兜底：重采样也挡不住时至少不假称记得'''
NEW_TAIL = '''    text = strip_empty_numbering(strip_dangling_citations(
        strip_ungrounded_numbers(strip_unverified(text, papers), papers), papers))
    return text if history else rewrite_false_memory(text)   # 改写兜底：重采样也挡不住时至少不假称记得'''
assert src.count(OLD_TAIL) == 1, src.count(OLD_TAIL)
src = src.replace(OLD_TAIL, NEW_TAIL, 1)

P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("2 处锚点命中，编译通过")

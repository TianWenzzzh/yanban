"""修 probe 样例暴露的两类误伤：句首列表编号被当成"这篇的统计量"，以及"被引 10 次"没进依据面。"""
import pathlib
import py_compile

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\conversation\mentor.py")
src = P.read_text(encoding="utf-8")

OLD_REC = '''    return " ".join(str(p.get(k) or "") for k in
                    ("title", "venue", "year", "tldr", "abstract", "doi")).lower()'''
NEW_REC = '''    # citation_count / 推荐理由也必须算进依据面：样例实测到"（2005年，被引10次）"被当成
    # 编造统计量删句——那些数正是 Provider 给的真数据，删掉它们比留着更糟。
    return " ".join(str(p.get(k) or "") for k in
                    ("title", "venue", "year", "tldr", "abstract", "doi", "citation_count",
                     "recommendation_reason", "reasons")).lower()'''

OLD_SCAN = '''        for num in re.findall(r"\\d+(?:\\.\\d+)?", re.sub(r"\\[\\d{1,2}\\]", " ", s)):'''
NEW_SCAN = '''        # 去掉句首的列表编号与 markdown 项目符号：它们是排版，不是"这篇的统计量"
        body = re.sub(r"^\\s*(?:[-*]\\s*)?\\d+[.、)]?", "", s)
        body = re.sub(r"\\[(\\d{1,2})\\]", " ", body).replace("[", " ").replace("]", " ")
        for num in re.findall(r"\\d+(?:\\.\\d+)?", body):'''

for name, old in (("依据面", OLD_REC), ("扫描", OLD_SCAN)):
    if src.count(old) != 1:
        raise SystemExit(f"锚点「{name}」命中 {src.count(old)} 次")
src = src.replace(OLD_REC, NEW_REC, 1).replace(OLD_SCAN, NEW_SCAN, 1)
P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("2 处命中，编译通过")

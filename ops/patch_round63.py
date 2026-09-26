"""轮 63（P3）：论文卡列表补「被引下限 + 排序」两个筛选维度（对标 Elicit / Scite 的标配）。"""
import pathlib
import sys

F = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\webui\src\pages\Companion.tsx")
s = F.read_text(encoding="utf-8")

REPL = [
    ("""  const [yearFrom, setYearFrom] = useState(0);
  const [oaOnly, setOaOnly] = useState(false);""",
     """  const [yearFrom, setYearFrom] = useState(0);
  const [oaOnly, setOaOnly] = useState(false);
  const [citMin, setCitMin] = useState(0);
  const [sortBy, setSortBy] = useState<"relevance" | "citations" | "year">("relevance");"""),
    ("""    .filter(({ p }) => (!yearFrom || (p.year || 0) >= yearFrom) && (!oaOnly || p.open_access));""",
     """    .filter(({ p }) => (!yearFrom || (p.year || 0) >= yearFrom)
                && (!oaOnly || p.open_access)
                && (p.citation_count ?? 0) >= citMin)
    .sort((a, b) => (sortBy === "citations"
                  ? (b.p.citation_count ?? 0) - (a.p.citation_count ?? 0)
                  : sortBy === "year" ? (b.p.year ?? 0) - (a.p.year ?? 0)
                  : a.i - b.i));"""),
    ("""                    <input type="checkbox" checked={oaOnly} onChange={e => setOaOnly(e.target.checked)} />只要 OA""",
     """                    <input type="checkbox" checked={oaOnly} onChange={e => setOaOnly(e.target.checked)} />只要 OA
                  <select value={citMin} onChange={e => setCitMin(Number(e.target.value))}
                    className="h-7 rounded-lg border border-gray-200 px-1.5 text-[12px] text-gray-600">
                    <option value={0}>被引不限</option>
                    <option value={10}>被引 ≥10</option>
                    <option value={50}>被引 ≥50</option>
                    <option value={200}>被引 ≥200</option>
                  </select>
                  <select value={sortBy} onChange={e => setSortBy(e.target.value as typeof sortBy)}
                    className="h-7 rounded-lg border border-gray-200 px-1.5 text-[12px] text-gray-600">
                    <option value="relevance">按相关度</option>
                    <option value="citations">按被引</option>
                    <option value="year">按年份</option>
                  </select>"""),
]
for old, new in REPL:
    if s.count(old) != 1:
        print(f"锚点命中 {s.count(old)} 次：{old[:44]!r}", file=sys.stderr)
        sys.exit(1)
    s = s.replace(old, new, 1)
F.write_text(s, encoding="utf-8")
print("3 处命中")
